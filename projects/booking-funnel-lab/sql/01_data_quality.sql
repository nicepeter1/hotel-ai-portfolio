-- Data quality checks run on the RAW file (before DISTINCT).
-- a) exact duplicate events by market/platform and first day seen
SELECT market, platform, event, count(*) - count(DISTINCT (session_id, ts, event)) AS duplicate_events,
       min(date) FILTER (WHERE dup) AS first_seen
FROM (SELECT *, count(*) OVER (PARTITION BY session_id, ts, event) > 1 AS dup
      FROM read_csv_auto('data/events.csv.gz', header=true))
GROUP BY ALL HAVING duplicate_events > 0 ORDER BY duplicate_events DESC;
-- b) non-browser traffic: sessions by user agent and referrer
SELECT user_agent, referrer, count(DISTINCT session_id) AS sessions, min(date) AS first_day, max(date) AS last_day,
       avg(CASE WHEN event='landing' THEN 1 ELSE 0 END) AS share_landing_only
FROM read_csv_auto('data/events.csv.gz', header=true)
WHERE user_agent NOT LIKE '%/std' GROUP BY ALL;
