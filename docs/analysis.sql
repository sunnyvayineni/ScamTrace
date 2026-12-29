-- Questions a data analyst would ask, answered in PostgreSQL.
-- docker compose exec -T db psql -U scamtrace scamtrace < docs/analysis.sql

-- 1. Is a scam type growing? This week against last week.
WITH weekly AS (
  SELECT category,
         count(*) FILTER (WHERE created_at >= now() - interval '7 days') AS this_week,
         count(*) FILTER (WHERE created_at <  now() - interval '7 days') AS last_week
  FROM reports WHERE created_at >= now() - interval '14 days' GROUP BY category)
SELECT category, this_week, last_week,
       round(100.0 * (this_week - last_week) / nullif(last_week, 0), 1) AS change_percent
FROM weekly ORDER BY this_week DESC;

-- 2. Seven-day moving average, so one busy day does not mislead.
WITH days AS (SELECT generate_series(current_date - 29, current_date, interval '1 day')::date AS day),
     daily AS (SELECT d.day, count(r.id) AS reports FROM days d LEFT JOIN reports r ON r.created_at::date = d.day GROUP BY d.day)
SELECT day, reports, round(avg(reports) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS average_7_days
FROM daily ORDER BY day;

-- 3. The top scam in each state.
SELECT state, category, reports FROM (
  SELECT state, category, count(*) AS reports, row_number() OVER (PARTITION BY state ORDER BY count(*) DESC, category) AS place
  FROM reports WHERE state IS NOT NULL GROUP BY state, category) ranked
WHERE place = 1 ORDER BY reports DESC;

-- 4. How quickly does a campaign become public after its first report?
SELECT category, count(*) AS campaigns,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM published_at - first_seen) / 3600)::numeric(10, 1) AS median_hours
FROM campaigns WHERE published_at IS NOT NULL GROUP BY category ORDER BY campaigns DESC;

-- 5. What share of all reports comes from the biggest campaigns? (Pareto)
SELECT category, report_count, round(100.0 * sum(report_count) OVER (ORDER BY report_count DESC, id) / sum(report_count) OVER (), 1) AS running_percent
FROM campaigns ORDER BY report_count DESC LIMIT 10;
