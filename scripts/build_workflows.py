"""Generate the n8n workflow JSON. Edit this file, then run:

    python3 scripts/build_workflows.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "n8n" / "workflows"
INTAKE_ID = "leadflowIntake01"
ERROR_ID = "leadflowErrors01"
LIFECYCLE_ID = "leadflowStage001"
API = "http://api:8000"
RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000}


def node(name, kind, version, params, x, y=0, **extra):
    return {
        "id": name.lower().replace(" ", "-"),
        "name": name,
        "type": f"n8n-nodes-base.{kind}",
        "typeVersion": version,
        "position": [x, y],
        "parameters": params,
        **extra,
    }


def webhook(name, path, x=0):
    return node(
        name, "webhook", 2,
        {"httpMethod": "POST", "path": path, "responseMode": "responseNode", "options": {}},
        x, webhookId=f"leadflow-{path}",
    )


def post(name, url, body, x, y=0, headers=None, retry=True, keep_status=False, text=False):
    params = {
        "method": "POST",
        "url": url,
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": body,
        "options": {"timeout": 10000},
    }
    if headers:
        params["sendHeaders"] = True
        params["headerParameters"] = {
            "parameters": [{"name": k, "value": v} for k, v in headers.items()]
        }
    if keep_status:
        # Return 4xx responses as data so the workflow can answer the caller.
        params["options"]["response"] = {"response": {"fullResponse": True, "neverError": True}}
    if text:
        params["options"]["response"] = {"response": {"responseFormat": "text"}}
    return node(name, "httpRequest", 4.2, params, x, y, **(RETRY if retry else {}))


def respond(name, code, body, x, y=0):
    return node(
        name, "respondToWebhook", 1.1,
        {"respondWith": "json", "responseBody": body, "options": {"responseCode": code}},
        x, y,
    )


def if_node(name, left, operator, x, y=0, right=""):
    return node(
        name, "if", 2.2,
        {
            "conditions": {
                "options": {"version": 2, "typeValidation": "loose", "caseSensitive": True},
                "combinator": "and",
                "conditions": [
                    {"id": name, "leftValue": left, "rightValue": right, "operator": operator}
                ],
            },
            "options": {},
        },
        x, y,
    )


def connect(*edges):
    """Each edge is (from, to) or (from, to, output_index)."""
    out = {}
    for src, dst, *rest in edges:
        index = rest[0] if rest else 0
        main = out.setdefault(src, {"main": []})["main"]
        while len(main) <= index:
            main.append([])
        main[index].append({"node": dst, "type": "main", "index": 0})
    return out


def workflow(wid, name, nodes, connections, settings=None):
    return {
        "id": wid,
        "name": name,
        "active": False,
        "nodes": nodes,
        "connections": connections,
        "settings": {"executionOrder": "v1", **(settings or {})},
    }


def intake():
    lead_id = "$('Register lead').item.json.body.lead_id"
    form = "$('Form submission').item.json.body"
    lead_url = f"={API}/leads/{{{{ {lead_id} }}}}"
    contact = (
        "={{ JSON.stringify({ inputs: [{ idProperty: 'email', "
        f"id: {form}.email.trim().toLowerCase(), properties: {{ "
        f"email: {form}.email.trim().toLowerCase(), firstname: {form}.first_name, "
        f"lastname: {form}.last_name, company: {form}.company, "
        "hubspot_owner_id: $('Route to rep').item.json.rep.hubspot_owner_id, "
        "lead_score: $('Score lead').item.json.score, "
        "lead_score_band: $('Score lead').item.json.band, "
        "assets_under_management: $('Clay enrichment').item.json.aum_usd, "
        "numberofemployees: $('Clay enrichment').item.json.firm_size } }] }) }}"
    )
    slack = (
        "={{ JSON.stringify({ text: "
        "':inbox_tray: *' + $('Score lead').item.json.band.toUpperCase() + ' lead* for @' "
        "+ $('Route to rep').item.json.rep.slack_handle + ': ' "
        f"+ {form}.first_name + ' ' + {form}.last_name + ' (' + {form}.company + ')' "
        "+ ' | score ' + $('Score lead').item.json.score "
        "+ ' | segment ' + $('Route to rep').item.json.segment "
        "+ ' | HubSpot contact ' + $('HubSpot upsert').item.json.results[0].id }) }}"
    )
    nodes = [
        webhook("Form submission", "lead"),
        post("Register lead", f"{API}/leads",
             "={{ JSON.stringify($json.body) }}", 220, keep_status=True),
        if_node("Valid submission", "={{ $json.statusCode }}",
                {"type": "number", "operation": "equals"}, 440, right=200),
        respond("Reject invalid", 422, "={{ JSON.stringify($json.body) }}", 660, 220),
        if_node("Already processed", "={{ $json.body.already_processed }}",
                {"type": "boolean", "operation": "true", "singleValue": True}, 660),
        respond("Acknowledge duplicate", 200,
                "={{ JSON.stringify({ status: 'duplicate', lead_id: $json.body.lead_id }) }}",
                880, -220),
        post("Clay enrichment", "={{ $env.CLAY_URL }}",
             f"={{{{ JSON.stringify({{ email: {form}.email.trim().toLowerCase(), company: {form}.company }}) }}}}",
             880, headers={"Authorization": "=Bearer {{ $env.CLAY_API_KEY }}"}),
        post("Save enrichment", lead_url + "/enrichment", "={{ JSON.stringify($json) }}", 1100),
        post("Score lead", lead_url + "/score", "={}", 1320),
        post("Route to rep", lead_url + "/route", "={}", 1540),
        post("HubSpot upsert",
             "={{ $env.HUBSPOT_BASE_URL }}/crm/v3/objects/contacts/batch/upsert", contact, 1760,
             headers={"Authorization": "=Bearer {{ $env.HUBSPOT_TOKEN }}"}),
        post("Save CRM id", lead_url + "/crm",
             "={{ JSON.stringify({ hubspot_contact_id: $json.results[0].id }) }}", 1980),
        post("Slack handoff", "={{ $env.SLACK_WEBHOOK_URL }}", slack, 2200, text=True),
        post("Record handoff", lead_url + "/handoff", "={}", 2420),
        respond("Acknowledge", 200,
                "={{ JSON.stringify({ status: 'handed_off', lead_id: $json.lead_id, "
                "rep: $('Route to rep').item.json.rep.email, "
                "band: $('Score lead').item.json.band }) }}", 2640),
    ]
    chain = ["Clay enrichment", "Save enrichment", "Score lead", "Route to rep", "HubSpot upsert",
             "Save CRM id", "Slack handoff", "Record handoff", "Acknowledge"]
    edges = [
        ("Form submission", "Register lead"),
        ("Register lead", "Valid submission"),
        ("Valid submission", "Already processed", 0),
        ("Valid submission", "Reject invalid", 1),
        ("Already processed", "Acknowledge duplicate", 0),
        ("Already processed", "Clay enrichment", 1),
        *zip(chain, chain[1:]),
    ]
    return workflow(INTAKE_ID, "LeadFlow - Lead intake", nodes, connect(*edges),
                    {"errorWorkflow": ERROR_ID})


def error_handler():
    insert = node(
        "Write error log", "postgres", 2.5,
        {
            "operation": "executeQuery",
            "query": "INSERT INTO leadflow.error_log "
                     "(workflow_name, execution_id, node_name, error_message) "
                     "VALUES ($1, $2, $3, $4)",
            "options": {
                "queryReplacement": "={{ [ $json.workflow.name, String($json.execution.id), "
                                    "$json.execution.lastNodeExecuted, "
                                    "$json.execution.error.message ] }}"
            },
        },
        220,
        credentials={"postgres": {"id": "leadflowPostgres1",
                                  "name": "LeadFlow Postgres (local dev)"}},
        **RETRY,
    )
    alert = post(
        "Slack alert", "={{ $env.SLACK_WEBHOOK_URL }}",
        "={{ JSON.stringify({ text: ':rotating_light: ' + $('On workflow error').item.json.workflow.name "
        "+ ' failed at ' + $('On workflow error').item.json.execution.lastNodeExecuted "
        "+ ' (execution ' + $('On workflow error').item.json.execution.id + ')' }) }}",
        440, text=True,
    )
    nodes = [node("On workflow error", "errorTrigger", 1, {}, 0), insert, alert]
    return workflow(ERROR_ID, "LeadFlow - Error handler", nodes,
                    connect(("On workflow error", "Write error log"),
                            ("Write error log", "Slack alert")))


def lifecycle():
    nodes = [
        webhook("CRM stage change", "hubspot-stage"),
        post("Record stage", f"{API}/lifecycle", "={{ JSON.stringify($json.body) }}", 220),
        respond("Acknowledge", 200, "={{ JSON.stringify($json) }}", 440),
    ]
    return workflow(LIFECYCLE_ID, "LeadFlow - Lifecycle updates", nodes,
                    connect(("CRM stage change", "Record stage"), ("Record stage", "Acknowledge")),
                    {"errorWorkflow": ERROR_ID})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, build in [("lead_intake.json", intake), ("error_handler.json", error_handler),
                            ("lifecycle_updates.json", lifecycle)]:
        (OUT / filename).write_text(json.dumps(build(), indent=2) + "\n")
        print("wrote", filename)
