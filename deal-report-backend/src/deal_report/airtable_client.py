"""Airtable REST client. Paginated fetch with retry, normalises records into Deal."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .config import Settings, get_settings
from .models import Deal
from .quarters import parse_iso

log = logging.getLogger(__name__)

AIRTABLE_API = "https://api.airtable.com/v0"
PAGE_SIZE = 100  # Airtable max


class AirtableError(RuntimeError):
    pass


def _first_str(record_fields: dict[str, Any], *names: str) -> str | None:
    for n in names:
        if n in record_fields and record_fields[n] not in (None, ""):
            v = record_fields[n]
            if isinstance(v, list):
                return str(v[0]) if v else None
            return str(v)
    return None


def _first_float(record_fields: dict[str, Any], *names: str) -> float | None:
    for n in names:
        if n in record_fields and record_fields[n] not in (None, ""):
            v = record_fields[n]
            if isinstance(v, list):
                v = v[0] if v else None
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                continue
    return None


def _list_str(record_fields: dict[str, Any], name: str) -> list[str]:
    v = record_fields.get(name)
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x is not None]
    return [str(v)]


def normalise_record(rec: dict[str, Any]) -> Deal:
    fields = rec.get("fields", {})
    return Deal(
        id=rec.get("id", ""),
        name=_first_str(fields, "Company Name", "Name", "Deal Name") or "",
        vintage=_first_str(fields, "Vintage"),
        quarter_seen_raw=_first_str(fields, "Quarter Seen"),
        created_at=parse_iso(_first_str(fields, "Created At", "Created")),
        deal_stage=_first_str(fields, "Deal Stage"),
        deal_stage_last_updated_at=parse_iso(_first_str(fields, "Deal Stage Last Updated At")),
        status_history_raw=(
            _first_str(fields, "Status Process History Text", "Status Process History")
        ),
        noteworthy=bool(fields.get("Noteworthy Pipeline", False)),
        noteworthy_updated_at=parse_iso(_first_str(fields, "Noteworthy Pipeline Updated Date")),
        reasons_for_passing=_list_str(fields, "Reasons for Passing"),
        pass_date=parse_iso(_first_str(fields, "Pass Date")),
        source_of_discovery_raw=_first_str(fields, "Source of Discovery"),
        location_raw=_first_str(fields, "Location"),
        target_raise_type=_first_str(fields, "Target Raise Type"),
        funding_type=_first_str(fields, "Funding Type"),
        last_funding_type=_first_str(fields, "Last Funding Type (from Company UUID)"),
        target_valuation=_first_float(fields, "Target Valuation"),
        current_valuation=_first_float(fields, "Current Valuation"),
        revenue=_first_float(fields, "Revenue"),
    )


class AirtableClient:
    def __init__(self, settings: Settings | None = None, http: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._http = http
        self._owns_http = http is None

    async def __aenter__(self) -> AirtableClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        if self._owns_http and self._http is not None:
            await self._http.aclose()
            self._http = None

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, AirtableError)),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        reraise=True,
    )
    async def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        assert self._http is not None
        r = await self._http.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {self.settings.airtable_token}"},
        )
        if r.status_code == 429:
            # Backoff handled by tenacity; raise to trigger retry
            raise AirtableError("rate-limited")
        r.raise_for_status()
        return r.json()

    async def fetch_all_deals(self) -> list[Deal]:
        url = f"{AIRTABLE_API}/{self.settings.airtable_base_id}/{self.settings.deals_table_id}"
        offset: str | None = None
        deals: list[Deal] = []
        while True:
            params: dict[str, Any] = {"pageSize": PAGE_SIZE}
            if offset:
                params["offset"] = offset
            data = await self._get(url, params)
            for rec in data.get("records", []):
                deals.append(normalise_record(rec))
            offset = data.get("offset")
            if not offset:
                break
            # Airtable rate limit: 5 req/s/base. Sleep a hair to be polite.
            await asyncio.sleep(0.2)
        return deals

    async def fetch_sample(self, n: int = 5) -> list[dict[str, Any]]:
        """Raw records — used by the inspect script for step 1."""
        url = f"{AIRTABLE_API}/{self.settings.airtable_base_id}/{self.settings.deals_table_id}"
        data = await self._get(url, {"pageSize": n})
        return data.get("records", [])
