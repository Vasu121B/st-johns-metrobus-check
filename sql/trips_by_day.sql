-- Question: how many trips run on each service day?
SELECT service_day, COUNT(*) AS trips
FROM trips
GROUP BY service_day
ORDER BY trips DESC;
