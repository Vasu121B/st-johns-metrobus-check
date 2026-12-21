-- Question: which weekday routes do not run on Sunday at all?
SELECT r.route_name,
       SUM(t.service_day = 'Weekday (Mon-Fri)') AS weekday_trips
FROM routes r
JOIN trips t ON t.route_id = r.route_id
GROUP BY r.route_name
HAVING SUM(t.service_day = 'Sunday') = 0
   AND weekday_trips > 0
ORDER BY weekday_trips DESC;
