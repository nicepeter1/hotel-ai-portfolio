-- Clean session-level view: one row per session with the furthest funnel step reached.
-- Rules (found in 01_data_quality.sql): drop exact duplicate events; drop non-browser user agents.
CREATE OR REPLACE TABLE ev AS
SELECT DISTINCT * FROM read_csv_auto('data/events.csv.gz', header=true);

CREATE OR REPLACE TABLE bots AS
SELECT session_id FROM ev WHERE user_agent NOT LIKE '%/std' GROUP BY 1;

CREATE OR REPLACE TABLE sessions AS
SELECT session_id, min(date) AS date, any_value(market) AS market, any_value(platform) AS platform,
       any_value(channel) AS channel, any_value(referrer) AS referrer, any_value(hotel) AS hotel,
       max(page_lang) AS page_lang, any_value(user_lang) AS user_lang, any_value(variant) AS variant,
       max(chat_enabled) AS chat_enabled,
       max(CASE WHEN event='ai_chat_open' THEN 1 ELSE 0 END) AS chat_opened,
       max(CASE event WHEN 'landing' THEN 1 WHEN 'search' THEN 2 WHEN 'rooms_view' THEN 3 WHEN 'rate_select' THEN 4
                      WHEN 'guest_details' THEN 5 WHEN 'payment' THEN 6 WHEN 'booking_confirmed' THEN 7 ELSE 0 END) AS step,
       sum(TRY_CAST(booking_value_usd AS DOUBLE)) AS revenue
FROM ev WHERE session_id NOT IN (SELECT session_id FROM bots)
GROUP BY session_id;
