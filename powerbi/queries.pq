// Power Query (M). Create one blank query per block and paste it into the Advanced Editor.
// Server and database match docker-compose.yml.

// Query: Leads
let
    Source = PostgreSQL.Database("localhost:5433", "leadflow"),
    Leads = Source{[Schema = "leadflow", Item = "v_leads"]}[Data],
    Typed = Table.TransformColumnTypes(Leads, {
        {"received_date", type date}, {"routing_seconds", type number},
        {"score", type number}, {"aum_usd", Currency.Type}, {"is_converted", type logical}})
in
    Typed

// Query: Errors
let
    Source = PostgreSQL.Database("localhost:5433", "leadflow"),
    Errors = Source{[Schema = "leadflow", Item = "error_log"]}[Data]
in
    Errors
