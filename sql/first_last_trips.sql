-- Question: when does service start and end on each service day?
WITH first_stop AS (
    SELECT trip_id, MIN(stop_sequence) AS seq
    FROM stop_times GROUP BY trip_id
)
SELECT t.service_day,
       MIN(st.departure_time) AS first_trip_starts,
       MAX(st.departure_time) AS last_trip_starts,
       COUNT(*) AS trips
FROM stop_times st
JOIN first_stop f ON f.trip_id = st.trip_id AND f.seq = st.stop_sequence
JOIN trips t ON t.trip_id = st.trip_id
GROUP BY t.service_day
ORDER BY trips DESC;
