# Power BI report

Power BI Desktop runs on Windows only, so this folder holds the report's parts
rather than a `.pbix` file. `docs/dashboard_preview.svg` previews the main page
from the same database views.

## Build it (about 15 minutes)

1. Start the stack and load data (see the main README).
2. In Power BI Desktop, add the two queries in `queries.pq`.
3. Add the measures in `measures.dax`.
4. View > Themes > Browse, choose `theme.json`.
5. Lay out the pages below.

| Page | Visual | Fields |
| --- | --- | --- |
| Overview | Cards | Lead Count, Median Routing Seconds, Enrichment Match Rate, Conversion Rate |
| Overview | Clustered bar | Axis `source`, value Conversion Rate |
| Overview | Clustered bar | Axis `source`, value Enrichment Match Rate |
| Routing | Line | Axis `received_date`, values Median and P95 Routing Seconds |
| Routing | Matrix | Rows `rep_name`, columns `score_band`, value Lead Count |
| Errors | Table | `occurred_at`, `workflow_name`, `node_name`, `error_message` |

If the rep is on another machine than the database, replace `localhost:5433`
with the database host.
