"""Google Sheets wrapper around gspread.

This module is intentionally thin: only the operations the diff engine and
push flow actually need. Sheet-tab-to-table mapping lives in
`tables/sheet_layout.py`.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

from .config import Settings, get_settings

log = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]


class SheetsClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._client: gspread.Client | None = None
        self._spreadsheet: gspread.Spreadsheet | None = None

    def _ensure(self) -> gspread.Spreadsheet:
        if self._spreadsheet is not None:
            return self._spreadsheet
        info = json.loads(self.settings.google_sheets_service_account_json)
        creds = Credentials.from_service_account_info(info, scopes=SCOPES)
        self._client = gspread.authorize(creds)
        self._spreadsheet = self._client.open_by_key(self.settings.google_sheet_id)
        return self._spreadsheet

    def list_tabs(self) -> list[str]:
        return [w.title for w in self._ensure().worksheets()]

    def get_tab_head(self, tab: str, rows: int = 5) -> list[list[Any]]:
        ws = self._ensure().worksheet(tab)
        return ws.get(f"A1:Z{rows}")

    def read_range(self, tab: str, a1_range: str) -> list[list[Any]]:
        ws = self._ensure().worksheet(tab)
        return ws.get(a1_range, value_render_option="UNFORMATTED_VALUE")

    def write_range(self, tab: str, a1_range: str, values: list[list[Any]]) -> None:
        ws = self._ensure().worksheet(tab)
        ws.update(a1_range, values, value_input_option="USER_ENTERED")

    def batch_write(self, writes: list[tuple[str, str, list[list[Any]]]]) -> list[dict]:
        """Apply multiple writes. Returns a list of {tab, range, ok, error?}."""
        results: list[dict] = []
        for tab, rng, values in writes:
            try:
                self.write_range(tab, rng, values)
                results.append({"tab": tab, "range": rng, "ok": True})
            except Exception as e:  # noqa: BLE001
                log.exception("sheet write failed: %s!%s", tab, rng)
                results.append({"tab": tab, "range": rng, "ok": False, "error": str(e)})
        return results
