-- Baseline session funnel (clean). Share of sessions reaching each step.
SELECT {dim} AS segment, count(*) AS sessions,
  avg((step>=2)::INT) AS search, avg((step>=3)::INT) AS rooms_view, avg((step>=4)::INT) AS rate_select,
  avg((step>=5)::INT) AS guest_details, avg((step>=6)::INT) AS payment, avg((step>=7)::INT) AS booked,
  sum(revenue) AS revenue
FROM sessions GROUP BY ALL ORDER BY sessions DESC;
