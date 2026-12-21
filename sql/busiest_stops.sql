-- Question: which stops see the most buses on a weekday?
SELECT s.stop_name, COUNT(*) AS weekday_bus_visits
FROM stop_times st
JOIN trips t ON t.trip_id = st.trip_id
JOIN stops s ON s.stop_id = st.stop_id
WHERE t.service_day = 'Weekday (Mon-Fri)'
GROUP BY s.stop_name
ORDER BY weekday_bus_visits DESC
LIMIT 15;
