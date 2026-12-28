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

![Dashboard preview](docs/dashboard_preview.svg)

## Run it

Needs Docker and Python 3.12+.

```bash
cp .env.example .env
make up        # Postgres, API, mocks, n8n; imports and publishes the workflows
make e2e       # end-to-end checks, including retries and the error path
make simulate  # 300 synthetic leads
make dashboard # redraw docs/dashboard_preview.svg
```

Send one lead by hand:

```bash
curl -X POST http://localhost:5678/webhook/lead -H 'Content-Type: application/json' \
  -d '{"submission_id":"demo-1","email":"dana@harborpoint.example","first_name":"Dana",
       "last_name":"Reyes","company":"Harbor Point Wealth","source":"demo_request","region":"northeast"}'
```

Unit tests run without Docker:

```bash
pip install -r requirements-dev.txt && make test
```

## Layout

| Path | Contents |
| --- | --- |
| `leadflow/` | FastAPI service: persistence, scoring model, routing rules |
| `n8n/workflows/` | Lead intake, lifecycle updates, error handler |
| `db/init/` | Schema, reps, reporting views |
| `mocks/` | Clay, HubSpot and Slack stand-ins |
| `powerbi/` | Power Query, DAX measures, theme, build steps |
| `scripts/` | Workflow generator, setup, simulation, end-to-end checks |

## Docs

- [Architecture and automation logic](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Data dictionary](docs/data_dictionary.md)
