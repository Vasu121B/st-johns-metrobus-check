# How much bus service does St. John's get on a Sunday?

I ride Metrobus to get around St. John's, and Sunday always felt thin. So I loaded the public schedule and counted.

![Trips by service day](images/trips_by_day.svg)

A weekday has 861 scheduled trips. Saturday has 580 and Sunday only 367, which is 42.6% of a weekday. Sunday service also starts late (8:20 a.m.) and the last trip starts at 8:40 p.m. Seven routes that run on weekdays do not run at all on Sunday.

The busiest weekday stops were Village Shopping Centre (507 bus visits), Avalon Mall (439), and MUN Centre (414). That matches where the jobs and classes are, and it is useful to know when you do not have a car. Route 1 (Village–Institutes) ran the most weekday trips, 107.

## Data and method

Source: [Metrobus GTFS schedule](https://metrobus.com/gtfs.asp), Oct 26, 2026 to Jan 3, 2027. It has 23 routes, 923 stops, 1,808 trips, and 65,257 stop times. This is public schedule data, not employer data, and one trip means one scheduled bus run.

`analyze.py` loads the GTFS tables into SQLite and works out the service day from the calendar flags. The queries in `sql/` count trips by day and route, find the busiest stops, and pull first/last trips and Sunday gaps. Before writing results, the script checks that the Python trip count matches the SQL total, every trip has stop times, and every stop time points at a real stop. Outputs are CSVs, `summary.json`, and an Excel workbook with live formulas.

One limit to keep in mind: this is the schedule only. It says nothing about delays, cancellations, or how many people ride, and I did not count holiday exception dates.

## Run it

Put the GTFS zip in `data/` as `google_transit.zip`, then:

```
pip install -r requirements.txt
python3 analyze.py
python3 -m pytest tests/
```
