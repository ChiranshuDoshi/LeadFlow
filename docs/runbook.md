# Runbook

## Start, stop, reset

| Task | Command |
| --- | --- |
| Start and publish workflows | `make up` |
| Stop, keep data | `make down` |
| Stop and delete all data | `make reset` |

n8n editor: <http://localhost:5678> (create a local owner account on first visit).
API docs: <http://localhost:8000/docs>. Mock state: <http://localhost:9000/_inspect>.

## A run failed

1. Find it:
   ```sql
   SELECT occurred_at, workflow_name, node_name, error_message, execution_id
     FROM leadflow.error_log WHERE NOT resolved ORDER BY occurred_at DESC;
   ```
2. Open the execution in n8n for the input and the response.
3. Fix the cause (table below).
4. Replay by sending the same form body to `/webhook/lead` again, with the same
   `submission_id`. Completed leads are ignored, so this is safe.
5. `UPDATE leadflow.error_log SET resolved = true WHERE error_id = ...;`

Leads that stopped part way:

```sql
SELECT submission_id, email, status, received_at FROM leadflow.leads
 WHERE handed_off_at IS NULL AND received_at < now() - interval '5 minutes';
```

| Failing node | Usual cause | Check |
| --- | --- | --- |
| Register lead, Score lead, Route to rep | API down or database unreachable | `docker compose logs api` |
| Clay enrichment | Bad key, provider outage | `CLAY_URL`, `CLAY_API_KEY` |
| HubSpot upsert | Expired token, missing property, rate limit | `HUBSPOT_TOKEN` |
| Slack handoff | Webhook revoked | `SLACK_WEBHOOK_URL` |

## Change the reps

```sql
UPDATE leadflow.reps SET active = false WHERE email = 'riley@leadflow.example';
```

At least one rep must stay active, or routing fails.

## Change a workflow

Edit `scripts/build_workflows.py`, then:

```bash
python3 scripts/build_workflows.py && ./scripts/setup_n8n.sh
```

## Test the failure handling

Submit a lead whose email starts with `flaky` (one retry, then success) or
`outage` (fails at HubSpot and lands in the error log).

## Going from mocks to real services

This has only been run against the mocks. Expect to adjust:

- **HubSpot:** set `HUBSPOT_BASE_URL=https://api.hubapi.com` and a private app
  token. Create contact properties `lead_score`, `lead_score_band` and
  `assets_under_management`, and use real owner ids in `leadflow.reps`.
- **Slack:** set `SLACK_WEBHOOK_URL` to an incoming webhook. Mentions need member
  ids (`<@U123>`) rather than the handles used here.
- **Clay:** Clay returns results by calling a webhook, so the single enrichment
  request must become a request plus a wait-for-callback step.
- **Security:** authenticate the n8n webhooks and replace the development
  database password.
