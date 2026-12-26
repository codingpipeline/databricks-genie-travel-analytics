# Ravitej Travel: ask your booking data questions in plain English

A demo lakehouse on Databricks for an imaginary company that sells flights and hotel stays.
All data, names and numbers are made up.

![Architecture](workflow_images/02_architecture.png)

Videos: [Genie answering questions](workflow_images/ravitej_genie_demo.mp4) (a replay of real answers) ·
[architecture walkthrough](workflow_images/ravitej_architecture.mp4)

## Credit

I learned from the Codebasics AtliQ Air walkthrough on Databricks Genie. The architecture diagram and its video
are adapted from theirs, and I rebuilt the project for a travel booking use case.

## The problem

A travel company collects bookings, payments, cancellations, partner lists, reviews and support tickets as
separate files. Some rows are wrong: duplicates, unknown customers, negative amounts, payments that do not
match. A revenue manager who asks "which hotels had the most cancellations last weekend?" usually waits for
an analyst, and then has to trust that bad rows were left out.

## What this project does

1. **Lands** 10 raw files and keeps them exactly as they arrived (Bronze).
2. **Checks** every booking row. Good rows go to Silver. Bad rows go to a quarantine table with a reason.
3. **Protects** personal data: emails and phone numbers are masked in the Silver layer. Bronze keeps them as they arrived.
4. **Defines** revenue and cancellation figures once, in a metric view, so every answer uses the same meaning.
5. **Answers** plain-English questions through a Genie Agent, which shows the SQL behind each answer.
6. **Tests** the agent with 10 benchmark questions that have known SQL answers.

![Data flow](workflow_images/01_overview.png)

## Data quality checks

| Reason code | A booking is rejected when |
|---|---|
| `duplicate_booking` | the booking ID is missing or already seen |
| `unknown_customer` | the customer is not in the customer list |
| `bad_dates` | a hotel check-out is not after check-in |
| `bad_amount` | the amount is not above zero |
| `bad_currency` | the currency is not INR, USD or EUR |
| `payment_mismatch` | the payments do not add up to the booking amount |

Nothing is dropped silently: Silver rows plus quarantined rows always equal Bronze rows.

![Data quality checks and quarantine](workflow_images/03_data_quality.png)

The review-and-replay loop on the right of this diagram is a design and is not built yet.

## Questions you can ask

- Which Goa hotels had the most cancellations last weekend?
- How much of their refund money is paid and how much is still pending?
- What are the top 5 flight routes by confirmed revenue?
- How many booking rows were quarantined for each reason?

![How a question becomes an answer](workflow_images/04_ask_genie.png)

## What I learned from testing the agent

- It first counted every booking as "confirmed". The metric view had no confirmed-bookings measure; adding one
  fixed the number.
- It called pending refunds "processed". An instruction that separates refunds due from refunds paid fixed that.

So a Genie Agent is only as good as the definitions and rules you give it, and benchmarks are worth writing.

## Built with

Databricks Unity Catalog, Lakeflow Spark Declarative Pipelines (SQL), a serverless SQL warehouse, metric views,
Genie and Python.

## Folder guide

| Path | Contents |
|---|---|
| `ravitej_project/generate_data.py` | Creates the 10 source files, with bad rows planted on purpose |
| `ravitej_project/pipeline/` | Bronze and Silver pipeline code |
| `ravitej_project/sql/` | Catalog setup, metric view and checks |
| `ravitej_project/genie/` | Agent definition, benchmarks and the saved demo answers |
| `ravitej_project/notebooks/` | Walkthrough notebook |
| `workflow_images/` | Diagrams, videos and the scripts that draw them |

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
