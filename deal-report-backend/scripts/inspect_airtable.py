"""Step 1: fetch 5 sample deal records and print the raw values needed to
confirm (a) the Status Process History parse format and (b) which Airtable
field actually holds Pre-Seed/Seed/Pre-Series A/Series A.

Usage:
    AIRTABLE_TOKEN=pat_xxx python scripts/inspect_airtable.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pprint import pprint

from deal_report.airtable_client import AirtableClient

FIELDS_TO_PRINT = [
    "Status Process History",
    "Status Process History Text",
    "Deal Stage",
    "Deal Stage Last Updated At",
    "Quarter Seen",
    "Created At",
    "Vintage",
    "Target Raise Type",
    "Funding Type",
    "Last Funding Type (from Company UUID)",
]


async def main() -> int:
    if not os.environ.get("AIRTABLE_TOKEN"):
        print("AIRTABLE_TOKEN env var is required", file=sys.stderr)
        return 2
    async with AirtableClient() as client:
        records = await client.fetch_sample(5)
    for i, rec in enumerate(records, start=1):
        print(f"\n----- Record {i}  id={rec.get('id')} -----")
        fields = rec.get("fields", {})
        for name in FIELDS_TO_PRINT:
            value = fields.get(name)
            print(f"\n  {name}:")
            if isinstance(value, (dict, list)):
                print("    " + json.dumps(value, indent=2, default=str).replace("\n", "\n    "))
            else:
                print(f"    {value!r}")
        # Also print all field names so we can see what else exists
        print("\n  ALL FIELD NAMES:")
        pprint(sorted(fields.keys()), indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
