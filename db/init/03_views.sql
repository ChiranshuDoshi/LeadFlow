-- Reporting views. Power BI reads these rather than the base tables.

CREATE VIEW leadflow.v_leads AS
SELECT l.lead_id,
       l.source,
       l.region,
       l.segment,
       l.firm_type,
       l.aum_usd,
       l.firm_size,
       l.score,
       l.score_band,
       l.status,
       r.name AS rep_name,
       l.received_at,
       l.received_at::date AS received_date,
       l.routed_at,
       l.handed_off_at,
       l.converted_at,
       l.enrichment_matched,
       extract(epoch FROM l.routed_at - l.received_at) AS routing_seconds,
       (l.converted_at IS NOT NULL) AS is_converted
  FROM leadflow.leads l
  LEFT JOIN leadflow.reps r USING (rep_id);

CREATE VIEW leadflow.v_routing_speed AS
SELECT received_date,
       count(routing_seconds) AS routed_leads,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY routing_seconds)::numeric, 3) AS median_seconds,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY routing_seconds)::numeric, 3) AS p95_seconds
  FROM leadflow.v_leads
 GROUP BY received_date;

CREATE VIEW leadflow.v_enrichment_match AS
SELECT source,
       count(*) FILTER (WHERE enrichment_matched IS NOT NULL) AS enriched_leads,
       count(*) FILTER (WHERE enrichment_matched) AS matched_leads,
       round(count(*) FILTER (WHERE enrichment_matched)::numeric
             / nullif(count(*) FILTER (WHERE enrichment_matched IS NOT NULL), 0), 4) AS match_rate
  FROM leadflow.v_leads
 GROUP BY source;

CREATE VIEW leadflow.v_conversion_by_source AS
SELECT source,
       count(*) AS leads,
       count(*) FILTER (WHERE is_converted) AS converted,
       round(count(*) FILTER (WHERE is_converted)::numeric / count(*), 4) AS conversion_rate,
       round(avg(score), 4) AS avg_score
  FROM leadflow.v_leads
 GROUP BY source;
