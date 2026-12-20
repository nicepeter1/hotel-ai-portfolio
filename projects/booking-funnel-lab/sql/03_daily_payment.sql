-- Daily payment -> booking_confirmed rate per market x platform (for anomaly detection).
SELECT date, market, platform, count(*) FILTER (WHERE step>=6) AS at_payment, count(*) FILTER (WHERE step>=7) AS booked
FROM sessions GROUP BY ALL ORDER BY date;
