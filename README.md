# BECO Deal Sourcing Quarterly Report

A web dashboard that pulls deal data from Airtable, computes every metric in
the BECO Deal Sourcing Quarterly Report, displays them in a browser, and on
demand pushes the computed values to the team Google Sheet — replacing the
manual data-entry process.

```
+------------------+        +-------------------+        +--------------------+
|  React Frontend  | <----> |  FastAPI Backend  | <----> |  Airtable (deals)  |
|  Netlify         |        |  Fly.io           |        +--------------------+
|                  |        |  Redis cache      |        +--------------------+
+------------------+        +-------------------+ <----> |  Google Sheet      |
        ^                              ^                 +--------------------+
        |                              |
        |     Google OAuth (becocapital.com only)
        +------------------------------+
```

Two roles, gated by Google email:
* `viewer` — read the dashboard, refresh data, export CSV.
* `writer` — everything viewer does, plus the **Push to Sheet** button.

## Repo layout

```
deal-report-backend/      Python FastAPI app, deployed on Fly.io
deal-report-frontend/     Vite + React + TS + Tailwind, deployed on Netlify
.github/workflows/        CI: pytest, vitest, type-check, build, Fly deploy
```

## The two counting methodologies

Every quarterly metric falls into one of two methodologies. Confusing them is
the bug we're fixing.

* **Methodology A — "Deals seen in quarter Q"**
  Filter on `Quarter Seen == Q` (fall back to `Created At` quarter when
  blank). Used for: Total Deals Analysed, headline Number of Noteworthy,
  Reasons for Passing, Investment Stage / Source / Geography breakdowns.

* **Methodology B — "Status changes in quarter Q"**
  Count transitions INTO a target funnel stage during Q, regardless of when
  the deal was first seen. A deal seen in 2024-Q4 that progressed to Second
  Meeting in 2026-Q1 counts toward 2026-Q1's Second Meeting. Used for: First
  Meeting, Second Meeting, Partner Meeting, IC rows in the Funnel Snapshot.

Implementation lives in `src/deal_report/metrics.py`. The
`tests/test_metrics.py::test_methodology_b_counts_transitions_in_target_quarter_regardless_of_seen`
test locks the distinction in.

## The Vintage filter

The Deals table has a Vintage single-select with values `Fund I`, `Fund II`,
`Fund III`, `Fund IV`, `Growth`. The report excludes:

* All `Growth` deals
* All deals with no Vintage assigned
* Anything else not in `{Fund I, Fund II, Fund III, Fund IV}`

This filter is applied **once**, in `src/deal_report/filters.py`, immediately
after the Airtable fetch and before any metric module sees the data.
`tests/test_filters.py::test_no_growth_in_filtered_set_invariant` and
`tests/test_orchestrator_integration.py::test_orchestrator_excludes_growth_from_every_cell`
guarantee no Growth deal can sneak into a downstream cell.

The dashboard header shows two stats: total fetched and total included; click
the exclusion count to see which companies were dropped and why so the data
hygiene issue can be fixed in Airtable.

## Quarter boundaries

All quarter math uses `Asia/Dubai`. Airtable timestamps (always UTC) are
converted before bucketing. See `src/deal_report/quarters.py`.

## Quarterly process runbook

1. Open https://deal-report.becocapital.com (or the Netlify default URL).
2. Sign in with your `@becocapital.com` Google account.
3. Pick the quarter from the dropdown.
4. Wait for the report to load (≤5 min cache; click Refresh data to bypass).
5. Spot-check the numbers in the dashboard against expectations.
6. (Writer) click **Push to Sheet…**.
7. Review the diff modal: red = changed, green = new. Confirm `BECO Target`
   column shows `preserved` count > 0 and is not in the change list.
8. Click **Confirm push**. Watch for any failures in the toast / modal.
9. Open the Google Sheet, spot-check one or two cells you expect to have changed.
10. Push history is captured under the **Diagnostics** tab.

## Developer setup

### Backend

```bash
cd deal-report-backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env  # then fill in real values
pytest                # 43 tests should pass
uvicorn deal_report.main:app --reload
```

### Frontend

```bash
cd deal-report-frontend
npm install
npm run dev    # http://localhost:5173
npm test       # vitest
npm run build  # production bundle
```

### Inspect scripts (steps 1 + 2 of the rollout plan)

These are run once, locally, with credentials in your shell. They print raw
values so we can confirm Airtable's Status Process History format and map
each report table to a tab + cell range in the Sheet.

```bash
# Step 1: 5 sample deal records, raw fields
AIRTABLE_TOKEN=pat_xxx python scripts/inspect_airtable.py

# Step 2: every Sheet tab + first 5 rows
GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON='{...}' python scripts/inspect_sheet.py
```

After step 2, edit `src/deal_report/tables/sheet_layout.py` to fill in the
`SheetTarget(tab=..., data_anchor_a1=...)` for each report table.

## Deployment

### Backend (Fly)

```bash
cd deal-report-backend
fly launch              # first time
fly secrets set AIRTABLE_TOKEN=...                      \
                GOOGLE_OAUTH_CLIENT_ID=...              \
                GOOGLE_OAUTH_CLIENT_SECRET=...          \
                GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON=...  \
                SESSION_SECRET=...                      \
                REDIS_URL=...                           \
                WRITER_EMAILS=alice@becocapital.com,bob@becocapital.com \
                FRONTEND_ORIGIN=https://deal-report.becocapital.com
fly deploy
```

### Frontend (Netlify)

* Connect the repo, select `deal-report-frontend/` as the base directory.
* Build command: `npm run build`. Publish dir: `dist`.
* Set env var: `VITE_API_BASE_URL=https://deal-report-api.becocapital.com`
* Configure deploy previews on PRs.

## How to add a new writer

1. Edit the `WRITER_EMAILS` Fly secret:
   ```bash
   fly secrets set WRITER_EMAILS=existing@becocapital.com,new@becocapital.com
   ```
2. The role is recomputed on every request, so the new writer takes effect on
   their next page load — no re-login needed.

## How to add a new report table

1. Add a module under `src/deal_report/tables/your_table.py` exposing
   `build_quarterly(...)` and/or `build_yearly(...)` that returns a
   `TableData(key=..., title=..., headers=[...], rows=[...])`.
2. Wire it into `src/deal_report/orchestrator.py::build_report`.
3. Add a `SheetTarget` entry in `src/deal_report/tables/sheet_layout.py`.
4. Add a tab component or include it in an existing tab in
   `deal-report-frontend/src/components/tabs/`.
5. Add a test in `tests/test_orchestrator_integration.py` or a dedicated
   table test if the logic is non-trivial.

## Troubleshooting

### Sheet write fails

* Check the service account has `Editor` access on the Sheet (not Viewer).
* Check the `GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON` secret is the full JSON, not
  a path.
* Read the `write_failures` array in the push response — it lists per-tab
  errors. Common cause: a tab was renamed in the Sheet and the layout map is
  stale; update `sheet_layout.py`.

### OAuth fails

* Verify `GOOGLE_OAUTH_CLIENT_ID` / `GOOGLE_OAUTH_CLIENT_SECRET`.
* Confirm the OAuth app's **Authorized redirect URI** includes
  `https://deal-report-api.becocapital.com/auth/callback`.
* Confirm the OAuth consent screen is configured for `becocapital.com` and
  the user signing in is on that domain.
* If you see `403 only @becocapital.com accounts allowed`, that's working
  as designed.

### Airtable rate limit

The client retries with exponential backoff up to 5 attempts. The 5 min
Redis cache should keep total Airtable calls to ~1/page-load. If you see
sustained rate-limit errors, check whether multiple processes are hammering
the same base.

### The dashboard shows a Growth deal in the count

It can't — the Vintage filter chokepoint plus the test
`test_no_growth_in_filtered_set_invariant` blocks any code path that would
allow it. If you see a number you don't expect, click the exclusion count
in the data freshness panel — most "wrong" numbers are missing-Vintage
deals being dropped at the door.
