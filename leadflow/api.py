"""HTTP service that n8n calls for persistence, scoring and routing."""
from uuid import UUID

from fastapi import FastAPI, HTTPException

from . import db, routing, schemas
from .scoring.model import load_model, score_lead

app = FastAPI(title="LeadFlow API")


def _get_lead(conn, lead_id: UUID) -> dict:
    lead = conn.execute(
        "SELECT * FROM leadflow.leads WHERE lead_id = %s FOR UPDATE", (lead_id,)
    ).fetchone()
    if not lead:
        raise HTTPException(404, "lead not found")
    return lead


@app.get("/health")
def health() -> dict:
    with db.connect() as conn:
        conn.execute("SELECT 1")
    return {"ok": True, "model": load_model()["version"]}


@app.post("/leads")
def register_lead(body: schemas.Submission) -> dict:
    """Idempotent on submission_id, so a failed run can simply be replayed."""
    with db.connect() as conn:
        row = conn.execute(
            """
            INSERT INTO leadflow.leads
                (submission_id, email, first_name, last_name, company, source, region)
            VALUES (%(submission_id)s, %(email)s, %(first_name)s, %(last_name)s,
                    %(company)s, %(source)s, %(region)s)
            ON CONFLICT (submission_id) DO NOTHING
            RETURNING lead_id, status
            """,
            body.model_dump(),
        ).fetchone()
        duplicate = row is None
        if duplicate:
            row = conn.execute(
                "SELECT lead_id, status, handed_off_at FROM leadflow.leads WHERE submission_id = %s",
                (body.submission_id,),
            ).fetchone()
        else:
            db.log_event(conn, row["lead_id"], "received", {"source": body.source})
    return {
        "lead_id": str(row["lead_id"]),
        "duplicate": duplicate,
        "already_processed": row.get("handed_off_at") is not None,
    }


@app.post("/leads/{lead_id}/enrichment")
def save_enrichment(lead_id: UUID, body: schemas.Enrichment) -> dict:
    with db.connect() as conn:
        _get_lead(conn, lead_id)
        conn.execute(
            """
            UPDATE leadflow.leads
               SET enrichment_matched = %s, firm_size = %s, aum_usd = %s, firm_type = %s,
                   status = 'enriched', updated_at = now()
             WHERE lead_id = %s
            """,
            (body.matched, body.firm_size, body.aum_usd, body.firm_type, lead_id),
        )
        db.log_event(conn, lead_id, "enriched", body.model_dump())
    return {"lead_id": str(lead_id), "matched": body.matched}


@app.post("/leads/{lead_id}/score")
def score(lead_id: UUID) -> dict:
    with db.connect() as conn:
        lead = _get_lead(conn, lead_id)
        if lead["aum_usd"] is not None:
            lead["aum_usd"] = float(lead["aum_usd"])
        result = score_lead(lead)
        conn.execute(
            """
            UPDATE leadflow.leads
               SET score = %s, score_band = %s, model_version = %s,
                   status = 'scored', updated_at = now()
             WHERE lead_id = %s
            """,
            (result["score"], result["band"], result["model_version"], lead_id),
        )
        db.log_event(conn, lead_id, "scored", result)
    return {"lead_id": str(lead_id), **result}


@app.post("/leads/{lead_id}/route")
def route(lead_id: UUID) -> dict:
    """Assign a rep once. Replays return the original assignment."""
    with db.connect() as conn:
        # Serialise assignments so two leads cannot take the same round-robin turn.
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('leadflow.route'))")
        lead = _get_lead(conn, lead_id)
        if lead["rep_id"] is None:
            reps = conn.execute(
                """
                SELECT r.*, count(l.lead_id) AS assigned_today
                  FROM leadflow.reps r
                  LEFT JOIN leadflow.leads l
                    ON l.rep_id = r.rep_id AND l.routed_at >= date_trunc('day', now())
                 GROUP BY r.rep_id
                """
            ).fetchall()
            aum = float(lead["aum_usd"]) if lead["aum_usd"] is not None else None
            lead_segment = routing.segment(aum)
            rep, reason = routing.choose_rep(reps, lead["region"], lead_segment)
            conn.execute(
                "UPDATE leadflow.reps SET last_assigned_at = clock_timestamp() WHERE rep_id = %s",
                (rep["rep_id"],),
            )
            conn.execute(
                """
                UPDATE leadflow.leads
                   SET rep_id = %s, segment = %s, routed_at = clock_timestamp(),
                       status = 'routed', updated_at = now()
                 WHERE lead_id = %s
                """,
                (rep["rep_id"], lead_segment, lead_id),
            )
            db.log_event(conn, lead_id, "routed", {"rep_id": rep["rep_id"], "reason": reason})
            rep_id = rep["rep_id"]
        else:
            rep_id, lead_segment, reason = lead["rep_id"], lead["segment"], "already_routed"
        rep = conn.execute("SELECT * FROM leadflow.reps WHERE rep_id = %s", (rep_id,)).fetchone()
    return {
        "lead_id": str(lead_id),
        "segment": lead_segment,
        "reason": reason,
        "rep": {
            "name": rep["name"],
            "email": rep["email"],
            "hubspot_owner_id": rep["hubspot_owner_id"],
            "slack_handle": rep["slack_handle"],
        },
    }


@app.post("/leads/{lead_id}/crm")
def save_crm_record(lead_id: UUID, body: schemas.CrmRecord) -> dict:
    with db.connect() as conn:
        _get_lead(conn, lead_id)
        conn.execute(
            "UPDATE leadflow.leads SET hubspot_contact_id = %s, updated_at = now() WHERE lead_id = %s",
            (body.hubspot_contact_id, lead_id),
        )
        db.log_event(conn, lead_id, "crm_synced", body.model_dump())
    return {"lead_id": str(lead_id)}


@app.post("/leads/{lead_id}/handoff")
def record_handoff(lead_id: UUID, body: schemas.Handoff) -> dict:
    with db.connect() as conn:
        _get_lead(conn, lead_id)
        conn.execute(
            """
            UPDATE leadflow.leads
               SET handed_off_at = now(), status = 'handed_off', updated_at = now()
             WHERE lead_id = %s
            """,
            (lead_id,),
        )
        db.log_event(conn, lead_id, "handed_off", body.model_dump())
    return {"lead_id": str(lead_id), "status": "handed_off"}


@app.post("/lifecycle")
def lifecycle(body: schemas.LifecycleChange) -> dict:
    """A CRM stage change for the most recent lead with this email."""
    with db.connect() as conn:
        lead = conn.execute(
            "SELECT lead_id FROM leadflow.leads WHERE email = %s ORDER BY received_at DESC LIMIT 1",
            (body.email,),
        ).fetchone()
        if not lead:
            raise HTTPException(404, "no lead with that email")
        conn.execute(
            """
            UPDATE leadflow.leads
               SET status = %(stage)s, updated_at = now(),
                   converted_at = CASE WHEN %(stage)s = 'converted'
                                       THEN coalesce(converted_at, now()) ELSE converted_at END
             WHERE lead_id = %(lead_id)s
            """,
            {"stage": body.stage, "lead_id": lead["lead_id"]},
        )
        db.log_event(conn, lead["lead_id"], f"stage_{body.stage}")
    return {"lead_id": str(lead["lead_id"]), "status": body.stage}
