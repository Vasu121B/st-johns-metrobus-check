# St. John's Metrobus check

Personal project. I ride Metrobus, so I checked its schedule: weekday against weekend, and where?

Sunday has 367 trips. A weekday has 861, so Sunday is 42.6% of
weekday service. Saturday sits in between at 580.

|  | Weekday | Saturday | Sunday |
|---|---|---|---|
| Trips | 861 | 580 | 367 |
| First trip starts | 6:10 a.m. | 6:25 a.m. | 8:20 a.m. |
| Last trip starts | 12:10 a.m. | midnight | 8:40 p.m. |

Data is the [Metrobus GTFS schedule](https://metrobus.com/gtfs.asp)
for St. John's, NL, Oct 26, 2026 to Jan 3, 2027: 23 routes, 923
stops, 1,808 trips, 65,257 stop times. Public data, not
employer data. One trip is one scheduled bus run.

`analyze.py` loads the GTFS tables into SQLite, service day from the
calendar flags. Queries in `sql/` count trips by day/route, busiest
stops, starts by hour, first/last trips, Sunday gaps. Python and
SQL totals are checked against each other first.
Output: CSVs, `summary.json`, Excel workbook, live formulas.

Route 1 Village-Institutes runs most weekdays (107 trips). Busiest
weekday stops: Village Shopping Centre (507 visits), Avalon Mall
(439), MUN Centre (414). Jobs near those three are easiest by bus.
Seven weekday routes never run Sunday, so early/late Sunday shifts
are hard without a car.

Limit: scheduled service only, no delays or passenger counts. Holiday exceptions not counted.

Run it (GTFS zip goes in `data/` as `google_transit.zip` first):

```
pip install -r requirements.txt
python3 analyze.py
python3 -m pytest tests/
```
