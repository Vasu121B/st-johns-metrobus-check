# How much bus service does St. John's get on a Sunday?

I ride Metrobus, and Sunday always felt thin. So I counted the public schedule.

![Trips by service day](images/trips_by_day.svg)

A weekday has 861 scheduled trips. Saturday has 580 and Sunday only 367, 42.6% of a weekday. Sunday also starts late, 8:20 a.m., and the last trip starts at 8:40 p.m. Seven weekday routes do not run on Sunday at all.

Busiest weekday stops: Village Shopping Centre (507 visits), Avalon Mall (439), MUN Centre (414). Route 1 ran the most weekday trips, 107. Useful when picking where to work without a car.

## Data and method

Source: [Metrobus GTFS schedule](https://metrobus.com/gtfs.asp), Oct 26, 2026 to Jan 3, 2027: 23 routes, 923 stops, 1,808 trips, 65,257 stop times. Public schedule data, not employer data. One trip is one scheduled bus run.

`analyze.py` loads the GTFS tables into SQLite, gets the service day from the calendar flags, and runs `sql/`: trips by day and route, busiest stops, first/last trips, Sunday gaps. Checks: Python count against SQL total, every trip has stop times, every stop time points at a real stop. Outputs CSVs, `summary.json`, and an Excel workbook with live formulas.

Limit: schedule only, no delays or passenger counts, holiday exceptions not counted.

## Run it

Put the GTFS zip in `data/` as `google_transit.zip`, then:

```
pip install -r requirements.txt
python3 analyze.py
python3 -m pytest tests/
```
