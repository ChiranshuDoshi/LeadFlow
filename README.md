# LeadFlow

An automated lead lifecycle for a wealth-technology sales scenario. A form
submission is enriched, scored, routed to an advisor-facing rep, synced to the
CRM and announced in Slack, and every step is stored for reporting.

```
Form ─▶ n8n ─▶ Clay* ─▶ scoring model ─▶ routing ─▶ HubSpot* ─▶ Slack*
          │                  │               │
          └── error log ─────┴─ PostgreSQL ──┴──▶ Power BI
```

\* **Mocked.** Clay, HubSpot and Slack are local stand-ins (`mocks/app.py`), so
the project runs with no paid accounts or API keys. All leads, reps and
conversion outcomes are synthetic.

## Run it

Needs Docker and Python 3.12+.

```bash
cp .env.example .env
make up        # Postgres, API, mocks, n8n; imports and publishes the workflows
make e2e       # end-to-end checks, including retries and the error path
make simulate  # 300 synthetic leads
```
