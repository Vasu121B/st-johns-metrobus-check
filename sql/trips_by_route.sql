-- Question: which routes run most often, weekday against weekend?
-- A route with no Sunday trips shows 0, so weekend gaps are visible.
SELECT r.route_name,
       COALESCE(SUM(t.service_day = 'Weekday (Mon-Fri)'), 0) AS weekday_trips,
       COALESCE(SUM(t.service_day = 'Saturday'), 0) AS saturday_trips,
       COALESCE(SUM(t.service_day = 'Sunday'), 0) AS sunday_trips
FROM routes r
LEFT JOIN trips t ON t.route_id = r.route_id
GROUP BY r.route_name
ORDER BY weekday_trips DESC;
