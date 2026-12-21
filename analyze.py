"""St. John's Metrobus service check.

Personal project. How much bus service does St. John's get on a
weekday compared with the weekend, which routes run most often,
and which stops see the most buses?

Data is the Metrobus GTFS schedule file (public schedule data from
Metrobus Transit, St. John's, Newfoundland and Labrador). One row
in trips.txt is one scheduled bus trip. One row in stop_times.txt
is one stop on one trip. The zip is not kept in this repo; download
it from https://metrobus.com/gtfs.asp and put it in data/ as
google_transit.zip.

Steps: read the GTFS tables, load routes, trips, stops and
stop_times into SQLite, then run the queries in sql/ for trips by
service day, trips by route, busiest stops, and trip starts by
hour. The trip total is checked two ways (Python count against
the SQL sum), and every trip must have stop times. Summary tables
go to output/ as CSV, plus an Excel workbook with live formulas.
"""
import csv
import json
import io
import sqlite3
import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font

ROOT = Path(__file__).parent
DATA = ROOT / "data"
OUTPUT = ROOT / "output"
SQL_DIR = ROOT / "sql"
FEED = DATA / "google_transit.zip"

# GTFS calendar.txt says which days each service_id runs. The day
# label is worked out from those flags, not typed in by hand.
DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday",
             "friday", "saturday", "sunday"]


def read_table(zf, name):
    with zf.open(name) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        return list(csv.DictReader(text))


def service_label(row):
    days = [d for d in DAY_NAMES if row[d] == "1"]
    if days == DAY_NAMES[:5]:
        return "Weekday (Mon-Fri)"
    if days == ["saturday"]:
        return "Saturday"
    if days == ["sunday"]:
        return "Sunday"
    return ", ".join(d.title() for d in days)


def load_feed(feed_path=FEED):
    with zipfile.ZipFile(feed_path) as zf:
        feed = {name: read_table(zf, name + ".txt") for name in
                ["feed_info", "calendar", "routes", "trips",
                 "stops", "stop_times"]}
    labels = {r["service_id"]: service_label(r) for r in feed["calendar"]}
    for trip in feed["trips"]:
        trip["service_day"] = labels[trip["service_id"]]
    return feed


def build_db(feed, db_path):
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript("""
        CREATE TABLE routes (route_id TEXT, route_name TEXT);
        CREATE TABLE trips (trip_id TEXT, route_id TEXT,
                            service_day TEXT, direction_id TEXT);
        CREATE TABLE stops (stop_id TEXT, stop_name TEXT);
        CREATE TABLE stop_times (trip_id TEXT, stop_id TEXT,
                                 stop_sequence INTEGER,
                                 departure_time TEXT);
    """)
    con.executemany(
        "INSERT INTO routes VALUES (?, ?)",
        [(r["route_id"], r["route_short_name"] + " " + r["route_long_name"])
         for r in feed["routes"]])
    con.executemany(
        "INSERT INTO trips VALUES (?, ?, ?, ?)",
        [(t["trip_id"], t["route_id"], t["service_day"], t["direction_id"])
         for t in feed["trips"]])
    con.executemany(
        "INSERT INTO stops VALUES (?, ?)",
        [(s["stop_id"], s["stop_name"]) for s in feed["stops"]])
    con.executemany(
        "INSERT INTO stop_times VALUES (?, ?, ?, ?)",
        [(s["trip_id"], s["stop_id"], int(s["stop_sequence"]),
          s["departure_time"]) for s in feed["stop_times"]])
    con.commit()
    return con


def run_query(con, name):
    sql = (SQL_DIR / name).read_text(encoding="utf-8")
    cur = con.execute(sql)
    header = [d[0] for d in cur.description]
    return header, cur.fetchall()


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def check_feed(feed, con):
    """Counts must agree before any finding is trusted."""
    trips = len(feed["trips"])
    sql_total = con.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
    if sql_total != trips:
        raise ValueError(f"SQL trip total {sql_total} != {trips}")
    by_day = con.execute(
        "SELECT SUM(trips) FROM (SELECT COUNT(*) AS trips FROM trips "
        "GROUP BY service_day)").fetchone()[0]
    if by_day != trips:
        raise ValueError(f"trips by day {by_day} != {trips}")
    no_stops = con.execute(
        "SELECT COUNT(*) FROM trips t WHERE NOT EXISTS "
        "(SELECT 1 FROM stop_times s WHERE s.trip_id = t.trip_id)"
    ).fetchone()[0]
    if no_stops:
        raise ValueError(f"{no_stops} trips have no stop times")
    bad_stops = con.execute(
        "SELECT COUNT(*) FROM stop_times s WHERE NOT EXISTS "
        "(SELECT 1 FROM stops WHERE stops.stop_id = s.stop_id)"
    ).fetchone()[0]
    if bad_stops:
        raise ValueError(f"{bad_stops} stop times point at unknown stops")
    return trips


def build_workbook(tables, notes, path):
    wb = Workbook()
    dash = wb.active
    dash.title = "Dashboard"
    sheets = {}
    for title, (header, rows) in tables.items():
        ws = wb.create_sheet(title)
        ws.append(header)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append(list(row))
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            width = max(len(str(c.value)) for c in col) + 2
            ws.column_dimensions[col[0].column_letter].width = min(width, 48)
        sheets[title] = (ws, len(rows))

    # Live formulas: these read the data sheets, so they update if
    # a data sheet changes. Trips by day is in 'By day'!B2:B4.
    day_ws, day_rows = sheets["By day"]
    route_ws, route_rows = sheets["By route"]
    dash["A1"] = "St. John's Metrobus service check"
    dash["A1"].font = Font(bold=True, size=14)
    dash["A3"] = "Trips in the feed (all service days)"
    dash["B3"] = f"=SUM('By day'!B2:B{day_rows + 1})"
    dash["A4"] = "Weekday trips"
    dash["B4"] = "=INDEX('By day'!B2:B4,MATCH(\"Weekday (Mon-Fri)\",'By day'!A2:A4,0))"
    dash["A5"] = "Sunday trips as a share of weekday"
    dash["B5"] = "=INDEX('By day'!B2:B4,MATCH(\"Sunday\",'By day'!A2:A4,0))/B4"
    dash["B5"].number_format = "0.0%"
    dash["A6"] = "Most weekday trips on one route"
    dash["B6"] = f"=MAX('By route'!B2:B{route_rows + 1})"
    dash["A7"] = "That route"
    dash["B7"] = (f"=INDEX('By route'!A2:A{route_rows + 1},"
                  f"MATCH(B6,'By route'!B2:B{route_rows + 1},0))")
    dash.column_dimensions["A"].width = 42
    dash.column_dimensions["B"].width = 40

    chart = BarChart()
    chart.title = "Weekday trips by route"
    data = Reference(route_ws, min_col=2, min_row=1, max_row=route_rows + 1)
    cats = Reference(route_ws, min_col=1, min_row=2, max_row=route_rows + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.height = 9
    chart.width = 20
    dash.add_chart(chart, "A9")

    ws = wb.create_sheet("Notes")
    ws.column_dimensions["A"].width = 110
    for line in notes:
        ws.append([line])
    wb.save(path)


def main(feed_path=FEED, output_dir=OUTPUT):
    output_dir.mkdir(parents=True, exist_ok=True)
    feed = load_feed(feed_path)
    info = feed["feed_info"][0]
    con = build_db(feed, output_dir / "metrobus.db")
    total = check_feed(feed, con)

    tables = {}
    for title, sql_name, csv_name in [
            ("By day", "trips_by_day.sql", "trips_by_day.csv"),
            ("By route", "trips_by_route.sql", "trips_by_route.csv"),
            ("Busiest stops", "busiest_stops.sql", "busiest_stops.csv"),
            ("Starts by hour", "starts_by_hour.sql", "starts_by_hour.csv"),
            ("First and last", "first_last_trips.sql", "first_last_trips.csv"),
            ("Sunday gaps", "sunday_gaps.sql", "sunday_gaps.csv")]:
        header, rows = run_query(con, sql_name)
        tables[title] = (header, rows)
        write_csv(output_dir / csv_name, header, rows)

    notes = [
        "Source: Metrobus Transit GTFS schedule file, St. John's, "
        "Newfoundland and Labrador (https://metrobus.com/gtfs.asp).",
        f"Schedule in this feed: {info['feed_start_date']} to "
        f"{info['feed_end_date']} (feed version {info['feed_version']}). "
        "Download the current file before using these numbers.",
        "One trip is one scheduled bus run on one route. Trips are "
        "counted per service day: weekday, Saturday, Sunday.",
        "Scheduled service only. This file has no delays, cancellations, "
        "or passenger counts, so it cannot say how full or late buses are.",
        "Holiday exception dates in calendar_dates.txt are not counted; "
        "a holiday can run a different service day.",
        "Dashboard numbers are Excel formulas reading the data sheets.",
    ]
    build_workbook(tables, notes, output_dir / "metrobus_dashboard.xlsx")
    summary = {
        "feed_start": info["feed_start_date"], "feed_end": info["feed_end_date"],
        "routes": len(feed["routes"]), "stops": len(feed["stops"]),
        "trips": total, "stop_times": len(feed["stop_times"]),
        "trips_by_day": dict(tables["By day"][1]),
        "routes_with_no_sunday_service": len(tables["Sunday gaps"][1]),
        "first_last_trips": [list(r) for r in tables["First and last"][1]],
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2))

    by_day = dict(tables["By day"][1])
    print(f"Feed {info['feed_start_date']} to {info['feed_end_date']}: "
          f"{len(feed['routes'])} routes, {len(feed['stops'])} stops, "
          f"{total} trips, {len(feed['stop_times'])} stop times")
    for day, trips in tables["By day"][1]:
        print(f"  {day}: {trips} trips")
    top = tables["By route"][1][0]
    print(f"  Most weekday trips: {top[0]} with {top[1]}")
    stop = tables["Busiest stops"][1][0]
    print(f"  Busiest weekday stop: {stop[0]} with {stop[1]} bus visits")
    if "Sunday" in by_day and "Weekday (Mon-Fri)" in by_day:
        share = by_day["Sunday"] / by_day["Weekday (Mon-Fri)"]
        print(f"  Sunday service is {share:.1%} of weekday service")
    print(f"Wrote CSVs, metrobus.db and metrobus_dashboard.xlsx to {output_dir}")
    return tables


if __name__ == "__main__":
    main()
