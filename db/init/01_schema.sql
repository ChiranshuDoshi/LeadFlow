CREATE SCHEMA IF NOT EXISTS leadflow;

CREATE TABLE leadflow.reps (
    rep_id            serial PRIMARY KEY,
    name              text NOT NULL,
    email             text NOT NULL UNIQUE,
    hubspot_owner_id  text NOT NULL,
    slack_handle      text NOT NULL,
    segment           text NOT NULL CHECK (segment IN ('enterprise', 'growth', 'emerging')),
    region            text NOT NULL CHECK (region IN ('northeast', 'southeast', 'central', 'west')),
    daily_capacity    int  NOT NULL DEFAULT 25,
    active            boolean NOT NULL DEFAULT true,
    last_assigned_at  timestamptz
);

CREATE TABLE leadflow.leads (
    lead_id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    submission_id       text NOT NULL UNIQUE,
    email               text NOT NULL,
    first_name          text NOT NULL,
    last_name           text NOT NULL,
    company             text NOT NULL,
    source              text NOT NULL,
    region              text NOT NULL,
    received_at         timestamptz NOT NULL DEFAULT clock_timestamp(),
    enrichment_matched  boolean,
    firm_size           int,
    aum_usd             numeric(18, 2),
    firm_type           text,
    score               numeric(5, 4),
    score_band          text,
    model_version       text,
    segment             text,
    rep_id              int REFERENCES leadflow.reps (rep_id),
    routed_at           timestamptz,
    hubspot_contact_id  text,
    handed_off_at       timestamptz,
    converted_at        timestamptz,
    status              text NOT NULL DEFAULT 'received',
    updated_at          timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX leads_email_idx ON leadflow.leads (email);
CREATE INDEX leads_rep_routed_idx ON leadflow.leads (rep_id, routed_at);

CREATE TABLE leadflow.lead_events (
    event_id     bigserial PRIMARY KEY,
    lead_id      uuid NOT NULL REFERENCES leadflow.leads (lead_id) ON DELETE CASCADE,
    event_type   text NOT NULL,
    occurred_at  timestamptz NOT NULL DEFAULT clock_timestamp(),
    payload      jsonb NOT NULL DEFAULT '{}'
);

CREATE INDEX lead_events_lead_idx ON leadflow.lead_events (lead_id, occurred_at);

CREATE TABLE leadflow.error_log (
    error_id       bigserial PRIMARY KEY,
    occurred_at    timestamptz NOT NULL DEFAULT now(),
    workflow_name  text NOT NULL,
    execution_id   text,
    node_name      text,
    error_message  text NOT NULL,
    resolved       boolean NOT NULL DEFAULT false
);
