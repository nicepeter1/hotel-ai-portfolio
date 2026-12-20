-- AI chat concierge. Naive view (opened vs not) against the randomised feature flag (enabled vs not).
SELECT 'naive: opened chat' AS view, chat_opened::VARCHAR AS grp, count(*) FILTER (WHERE step>=4) AS at_rate,
       avg((step>=5)::INT) FILTER (WHERE step>=4) AS rate_to_details, avg((step>=7)::INT) AS booked
FROM sessions WHERE platform LIKE 'web%' AND date >= DATE '2026-11-09' GROUP BY ALL
UNION ALL
SELECT 'flag: chat enabled', chat_enabled::VARCHAR, count(*) FILTER (WHERE step>=4),
       avg((step>=5)::INT) FILTER (WHERE step>=4), avg((step>=7)::INT)
FROM sessions WHERE platform LIKE 'web%' AND date >= DATE '2026-11-09' GROUP BY ALL ORDER BY 1, 2;
