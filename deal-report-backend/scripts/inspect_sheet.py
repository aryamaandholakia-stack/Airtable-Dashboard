"""Step 2: list every tab and the first 5 rows so we can map each §6 table to
a tab + cell range. Output is consumed by humans, not parsed.

Usage:
    GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON='{...}' python scripts/inspect_sheet.py
"""

from __future__ import annotations

import os
import sys

from deal_report.sheets_client import SheetsClient


def main() -> int:
    if not os.environ.get("GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON"):
        print("GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON env var is required", file=sys.stderr)
        return 2
    sc = SheetsClient()
    tabs = sc.list_tabs()
    print(f"Found {len(tabs)} tabs:\n")
    for tab in tabs:
        print(f"=== {tab} ===")
        try:
            head = sc.get_tab_head(tab, rows=5)
        except Exception as e:  # noqa: BLE001
            print(f"  (could not read head: {e})")
            continue
        for r, row in enumerate(head, start=1):
            print(f"  row{r}: {row}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
