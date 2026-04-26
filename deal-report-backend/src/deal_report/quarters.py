"""Quarter math in Asia/Dubai. All boundaries are computed here so no other
module gets it wrong."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

DUBAI = ZoneInfo("Asia/Dubai")


@dataclass(frozen=True)
class Quarter:
    year: int
    q: int  # 1..4

    def __post_init__(self) -> None:
        if self.q not in (1, 2, 3, 4):
            raise ValueError(f"invalid quarter: {self.q}")

    @property
    def label(self) -> str:
        return f"{self.year}-Q{self.q}"

    def start(self) -> datetime:
        month = (self.q - 1) * 3 + 1
        return datetime(self.year, month, 1, 0, 0, 0, 0, tzinfo=DUBAI)

    def end(self) -> datetime:
        # last microsecond of the last day of the quarter
        end_month = self.q * 3
        if end_month == 12:
            next_q = Quarter(self.year + 1, 1)
        else:
            next_q = Quarter(self.year, self.q + 1)
        from datetime import timedelta

        return next_q.start() - timedelta(microseconds=1)

    def contains(self, dt: datetime) -> bool:
        return self.start() <= dt.astimezone(DUBAI) <= self.end()

    def previous(self) -> Quarter:
        if self.q == 1:
            return Quarter(self.year - 1, 4)
        return Quarter(self.year, self.q - 1)

    def year_ago(self) -> Quarter:
        return Quarter(self.year - 1, self.q)

    @classmethod
    def from_label(cls, s: str) -> Quarter:
        year, q = s.split("-Q")
        return cls(int(year), int(q))

    @classmethod
    def from_dubai_dt(cls, dt: datetime) -> Quarter:
        local = dt.astimezone(DUBAI)
        return cls(local.year, (local.month - 1) // 3 + 1)


def parse_iso(ts: str | datetime | None) -> datetime | None:
    """Accept Airtable's ISO 8601 timestamps (always UTC) or a datetime."""
    if ts is None:
        return None
    if isinstance(ts, datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=UTC)
    s = ts.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def quarters_between(first: Quarter, last: Quarter) -> list[Quarter]:
    out: list[Quarter] = []
    cur = first
    while (cur.year, cur.q) <= (last.year, last.q):
        out.append(cur)
        cur = Quarter(cur.year, cur.q + 1) if cur.q < 4 else Quarter(cur.year + 1, 1)
    return out


def years_between(first_year: int, last_year: int) -> list[int]:
    return list(range(first_year, last_year + 1))
