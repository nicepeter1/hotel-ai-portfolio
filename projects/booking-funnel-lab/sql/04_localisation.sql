-- Does the room page language matter? rooms_view -> rate_select by market and page language.
SELECT market, page_lang, CASE WHEN page_lang = user_lang THEN 'own language' ELSE 'English only' END AS page,
       count(*) FILTER (WHERE step>=3) AS rooms_views, avg((step>=4)::INT) FILTER (WHERE step>=3) AS to_rate_select
FROM sessions WHERE market IN ('KR','JP') AND step>=3 GROUP BY ALL ORDER BY market, page;
