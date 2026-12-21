-- Question: when do weekday trips start? First stop of each trip,
-- grouped by hour, with the change from the hour before.
WITH first_stop AS (
    SELECT trip_id, MIN(stop_sequence) AS seq
    FROM stop_times
    GROUP BY trip_id
),
starts AS (
    SELECT CAST(substr(st.departure_time, 1, 2) AS INTEGER) AS hour,
           COUNT(*) AS trips_starting
    FROM stop_times st
    JOIN first_stop f ON f.trip_id = st.trip_id AND f.seq = st.stop_sequence
    JOIN trips t ON t.trip_id = st.trip_id
    WHERE t.service_day = 'Weekday (Mon-Fri)'
    GROUP BY hour
)
SELECT hour, trips_starting,
       trips_starting - LAG(trips_starting) OVER (ORDER BY hour)
           AS change_from_hour_before
FROM starts
ORDER BY hour;
