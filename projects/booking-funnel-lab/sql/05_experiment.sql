-- A/B test: total price shown up front (B) vs nightly rate (A).
-- Excludes the JP Android payment bug window from the booking outcome? No - randomisation protects it; reported as is.
SELECT variant, count(*) AS sessions, count(*) FILTER (WHERE step>=3) AS rooms_views,
       count(*) FILTER (WHERE step>=4) AS rate_selects, count(*) FILTER (WHERE step>=7) AS bookings, sum(revenue) AS revenue
FROM sessions WHERE variant IN ('A','B') GROUP BY ALL ORDER BY variant;
