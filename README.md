# Ravitej: flight and hotel bookings on Databricks

A demo lakehouse for an imaginary online travel company. All data, names and numbers are made up.

![Architecture](workflow_images/02_architecture.png)

## What is built

| Layer | Objects |
|---|---|
| Landing | 10 files in the volume `ravitej_travel.landing.files` |
| Bronze | 10 streaming tables, every column kept as it arrived |
| Silver | Typed tables, plus `quarantine_bookings` for rows that fail a check |
| Governance | Column masks on email and phone, a row filter on customer country |
| Metrics | Metric view `ravitej_travel.metrics.booking_metrics` |
| AI | Genie Agent "Ravitej Travel Analyst" with instructions, examples and 10 benchmarks |

## Measured results (26 December 2026)

- Bronze 20,151 booking rows = Silver 19,531 + Quarantine 620.
- Quarantine reasons: payment_mismatch 151, duplicate_booking 120, bad_amount 100, bad_currency 100,
  unknown_customer 100, bad_dates 49.
- Genie benchmarks: 9 of 10 marked correct. The tenth ("confirmed and cancelled bookings") returns the right
  numbers as two columns, while the benchmark SQL returns two rows.

## Run it

You need the Databricks CLI (1.0 or later), a workspace with Unity Catalog and serverless compute, and Python 3.10+.
Set `DATABRICKS_PROFILE` if your profile is not `DEFAULT`. The first SQL warehouse found is used unless
`RAVITEJ_WAREHOUSE_ID` is set. In Git Bash also set `MSYS_NO_PATHCONV=1`.

```bash
cd ravitej_project
python generate_data.py                 # about 6 MB into ./data
python run_sql.py sql/setup.sql         # catalog, schemas, volume, mask functions
databricks fs cp -r data dbfs:/Volumes/ravitej_travel/landing/files --overwrite

W=/Workspace/Users/<you>/ravitej_project/pipeline
databricks workspace mkdirs $W
databricks workspace import-dir pipeline $W --overwrite
databricks pipelines create --json '{"name":"ravitej_travel_medallion","catalog":"ravitej_travel",
  "schema":"silver","serverless":true,"channel":"PREVIEW",
  "libraries":[{"glob":{"include":"/Workspace/Users/<you>/ravitej_project/pipeline/**"}}]}'
databricks pipelines start-update <pipeline_id>   # wait until COMPLETED

python run_sql.py sql/metric_view.sql
python genie/build_agent.py --eval
```

`notebooks/walkthrough.sql` is a Databricks notebook that shows the results. `sql/checks.sql` holds the same checks.

## Diagrams

`workflow_images/` holds four diagrams and a 12-second video.

```bash
python workflow_images/make_diagrams.py         # needs Edge or Chrome
python workflow_images/animate_architecture.py  # also needs ffmpeg
python ravitej_project/genie/ask.py             # saves fresh Genie answers
python workflow_images/genie_replay_video.py    # turns them into a 4:5 video (a replay, not a screen recording)
```

## Limits

- The review-and-replay loop in the data quality diagram is a design; it is not built.
- Currency conversion uses fixed demo rates (USD 85, EUR 92).
- The groups `ravitej_pii_readers` and `ravitej_india_only` are not created by these scripts, so everyone sees
  masked contact details and all countries.

## Remove it

Delete the Genie Agent and the pipeline in the workspace, then run `DROP CATALOG ravitej_travel CASCADE`.
