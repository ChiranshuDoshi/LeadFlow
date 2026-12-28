# Architecture and automation logic

## Components

| Component | Role |
| --- | --- |
| n8n | Orchestration: order of steps, retries, error handling |
| LeadFlow API | All lead writes, scoring and rep assignment |
| PostgreSQL | Lead state, event history, error log, reporting views |
| Mocks | Clay enrichment, HubSpot CRM, Slack webhook |
| Power BI | Reads the reporting views |

Business rules live in Python so they can be unit tested. n8n only decides what
happens next.

## Lead intake workflow

1. **Register lead.** Validates the form and stores it. Invalid input is answered
   with 422 and nothing else runs.
2. **Already processed?** A `submission_id` that already reached handoff is
   acknowledged and ignored. One that failed part way is processed again.
3. **Clay enrichment.** Firm size, assets under management, firm type. "No match"
   is a normal result, not an error.
4. **Score.** Logistic regression returns a probability and a band:
   hot (>= 0.55), warm (>= 0.30), cold.
5. **Route.** See below.
6. **HubSpot upsert.** Keyed on email, so replays update rather than duplicate.
7. **Slack handoff**, then record it and answer the form.

Every HTTP step tries three times, two seconds apart. A step that still fails
stops the run and triggers the error handler, which writes `error_log` and
alerts Slack.

## Routing rules

Segment comes from assets under management:

| AUM | Segment |
| --- | --- |
| $1B and above | enterprise |
| $100M to $1B | growth |
| below $100M, or unknown | emerging |

The rep is chosen from the first non-empty pool: same segment and region, same
segment anywhere, anyone. Within a pool the longest-waiting rep wins. Reps at
daily capacity are skipped unless everyone is full. A lead keeps its first
assignment, and an advisory lock stops two leads taking the same turn.

## Lifecycle updates

A second webhook receives CRM stage changes (`contacted`, `qualified`,
`converted`, `lost`) and updates the lead, which feeds conversion reporting.

## Scoring model

Features: log of AUM and firm size, an enrichment-matched flag, lead source and
firm type. It is trained at image build time on synthetic data whose conversion
odds are assumptions written in `leadflow/scoring/synthetic.py`. Its accuracy
shows that the pipeline works, not how real leads would convert. Retrain on real
outcomes before relying on the scores.

## Known limits

- Two simultaneous submissions with the same `submission_id` could both post to
  Slack. The lead, its assignment and the CRM contact stay single.
- Webhooks have no authentication; ports are bound to localhost only.
