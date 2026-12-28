# Data dictionary

All objects are in the `leadflow` schema. Times are `timestamptz`.

## leads

One row per form submission.

| Column | Type | Meaning |
| --- | --- | --- |
| lead_id | uuid | Primary key |
| submission_id | text | Form's id for the submission; unique |
| email, first_name, last_name, company | text | From the form; email lower-cased |
| source | text | demo_request, webinar, referral, content_download, paid_search |
| region | text | northeast, southeast, central, west |
| received_at | timestamptz | When the API stored the submission |
| enrichment_matched | boolean | Whether enrichment found the firm; null before enrichment |
| firm_size | int | Employees |
| aum_usd | numeric | Assets under management, US dollars |
| firm_type | text | ria, broker_dealer, family_office, bank_trust, other |
| score | numeric | Modelled conversion probability, 0 to 1 |
| score_band | text | hot, warm, cold |
| model_version | text | Model that produced the score |
| segment | text | enterprise, growth, emerging |
| rep_id | int | Assigned rep |
| routed_at | timestamptz | When the rep was assigned |
| hubspot_contact_id | text | CRM contact |
| handed_off_at | timestamptz | When the Slack handoff was recorded |
| converted_at | timestamptz | First time the stage became converted |
| status | text | received, enriched, scored, routed, handed_off, contacted, qualified, converted, lost |
| updated_at | timestamptz | Last change |

## reps

| Column | Type | Meaning |
| --- | --- | --- |
| rep_id | int | Primary key |
| name, email, slack_handle | text | Identity |
| hubspot_owner_id | text | Owner set on the CRM contact |
| segment, region | text | What the rep covers |
| daily_capacity | int | Leads per day before being skipped |
| active | boolean | Inactive reps get nothing |
| last_assigned_at | timestamptz | Drives round robin |

## lead_events

Append-only history.

| Column | Type | Meaning |
| --- | --- | --- |
| event_id | bigint | Primary key |
| lead_id | uuid | Lead |
| event_type | text | received, enriched, scored, routed, crm_synced, handed_off, stage_* |
| occurred_at | timestamptz | When |
| payload | jsonb | Details of the step |

## error_log

| Column | Type | Meaning |
| --- | --- | --- |
| error_id | bigint | Primary key |
| occurred_at | timestamptz | When |
| workflow_name, node_name | text | Where it failed |
| execution_id | text | n8n execution |
| error_message | text | Message from n8n |
| resolved | boolean | Set by the operator |

## Views

| View | Grain | Measures |
| --- | --- | --- |
| v_leads | lead | routing_seconds (routed_at minus received_at), is_converted, rep_name |
| v_routing_speed | day | routed_leads, median_seconds, p95_seconds |
| v_enrichment_match | source | enriched_leads, matched_leads, match_rate |
| v_conversion_by_source | source | leads, converted, conversion_rate, avg_score |

Routing speed covers machine processing only, not how quickly a rep responds.
