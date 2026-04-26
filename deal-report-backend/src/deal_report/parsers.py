"""Status Process History parser.

The Airtable Status Process History (and its Text twin) is a stage-transition
audit log. The exact delimiter format must be confirmed via the inspect
script (`scripts/inspect_airtable.py`). Until then, this parser tolerates
several plausible formats and surfaces unknown formats as parse failures.

Recognised shapes (case-insensitive on the arrow):

  1. "Backlog -> First Meeting (2026-01-14T10:30:00Z)"
  2. "2026-01-14 10:30 | Backlog -> First Meeting"
  3. "[2026-01-14T10:30Z] Backlog → First Meeting"
  4. JSON array: [{"from":"Backlog","to":"First Meeting","at":"2026-01-14T10:30:00Z"}, ...]

Each transition is split on newline OR semicolon. Whitespace is normalised.

If a deal's history is blank/unparseable but the deal currently sits in a
funnel stage, the orchestrator falls back to using `Deal Stage Last Updated At`
as the single transition timestamp; that fallback lives in `metrics.py`, not here.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import NamedTuple

from .quarters import parse_iso

_ARROW = re.compile(r"\s*(?:->|→|=>)\s*")
_TS_PATTERNS = [
    # ISO 8601 with optional Z or offset, with or without seconds/microseconds
    re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?"),
    # Date only (rare)
    re.compile(r"\d{4}-\d{2}-\d{2}"),
]


class ParsedTransition(NamedTuple):
    from_stage: str | None
    to_stage: str
    timestamp: datetime


class ParseResult(NamedTuple):
    transitions: list[ParsedTransition]
    failures: list[str]  # raw fragments that couldn't be parsed


def _extract_timestamp(fragment: str) -> tuple[datetime | None, str]:
    """Pull the first timestamp out of a fragment. Return (dt, fragment_without_ts)."""
    for pat in _TS_PATTERNS:
        m = pat.search(fragment)
        if not m:
            continue
        raw = m.group(0)
        dt = parse_iso(raw)
        if dt is None:
            continue
        # Tolerate "YYYY-MM-DD HH:MM" (no T)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        cleaned = (fragment[: m.start()] + fragment[m.end() :]).strip(" |[](){}")
        return dt, cleaned
    return None, fragment


def _parse_arrow_fragment(fragment: str) -> ParsedTransition | None:
    """Try to parse a single 'A -> B' fragment with a timestamp anywhere in it."""
    ts, rest = _extract_timestamp(fragment)
    if ts is None:
        return None
    parts = _ARROW.split(rest)
    if len(parts) != 2:
        return None
    from_stage = parts[0].strip(" :|[](){}-") or None
    to_stage = parts[1].strip(" :|[](){}-")
    if not to_stage:
        return None
    return ParsedTransition(from_stage, to_stage, ts)


def _parse_json_blob(raw: str) -> list[ParsedTransition] | None:
    raw = raw.strip()
    if not (raw.startswith("[") or raw.startswith("{")):
        return None
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return None
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return None
    out: list[ParsedTransition] = []
    for item in data:
        if not isinstance(item, dict):
            return None
        ts = parse_iso(item.get("at") or item.get("timestamp") or item.get("ts"))
        to_stage = item.get("to") or item.get("to_stage") or item.get("stage")
        from_stage = item.get("from") or item.get("from_stage")
        if ts is None or not to_stage:
            return None
        out.append(ParsedTransition(from_stage or None, str(to_stage).strip(), ts))
    return out


def parse_status_history(raw: str | None) -> ParseResult:
    if raw is None or not raw.strip():
        return ParseResult([], [])

    # Try JSON shape first (it's unambiguous)
    json_attempt = _parse_json_blob(raw)
    if json_attempt is not None:
        json_attempt.sort(key=lambda t: t.timestamp)
        return ParseResult(json_attempt, [])

    # Otherwise split on newlines / semicolons / pipes-between-records.
    # We choose the delimiter that produces the most parseable rows.
    candidates: list[str] = [raw]
    for delim in ("\n", ";", " | "):
        if delim in raw:
            candidates.append(delim)
    best_transitions: list[ParsedTransition] = []
    best_failures: list[str] = [raw]

    # Try the no-split case (pipe-as-cosmetic-divider on a single record) when
    # there's no obvious record separator. Plus any delimiter we find.
    # The variant that yields the most parsed transitions wins.
    delimiter_options: list[list[str]] = []
    if "\n" not in raw and ";" not in raw:
        delimiter_options.append([raw])
    for delim in ["\n", ";", " | ", "; "]:
        if delim in raw:
            delimiter_options.append([f for f in raw.split(delim) if f.strip()])
    if not delimiter_options:
        delimiter_options.append([raw])

    for fragments in delimiter_options:
        transitions: list[ParsedTransition] = []
        failures: list[str] = []
        for frag in fragments:
            parsed = _parse_arrow_fragment(frag)
            if parsed is None:
                failures.append(frag.strip())
            else:
                transitions.append(parsed)
        if len(transitions) > len(best_transitions):
            best_transitions = transitions
            best_failures = failures

    best_transitions.sort(key=lambda t: t.timestamp)
    return ParseResult(best_transitions, best_failures)
