"""Tests on a small test feed, so they run without the real zip."""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import analyze

TABLES = {
    "feed_info.txt": (
        "feed_publisher_name,feed_publisher_url,feed_lang,"
        "feed_start_date,feed_end_date,feed_version\n"
        "Metrobus,https://www.metrobus.com,en,20261026,20270103,test\n"),
    "calendar.txt": (
        "service_id,monday,tuesday,wednesday,thursday,friday,"
        "saturday,sunday,start_date,end_date\n"
        "5,1,1,1,1,1,0,0,20261026,20270103\n"
        "2,0,0,0,0,0,0,1,20261026,20270103\n"),
    "routes.txt": (
        "route_id,agency_id,route_short_name,route_long_name,route_desc,"
        "route_type,route_url,route_color,route_text_color\n"
        "1,MB,1,Village-Institutes,,3,,,\n"
        "9,MB,9,Torbay Rd-Institutes,,3,,,\n"),
    "trips.txt": (
        "route_id,service_id,trip_id,trip_headsign,trip_short_name,"
        "direction_id,block_id,shape_id,wheelchair_accessible,bikes_allowed\n"
        "1,5,t1,MUN,,0,,,,\n"
        "1,5,t2,MUN,,0,,,,\n"
        "1,2,t3,MUN,,0,,,,\n"
        "9,5,t4,MUN,,0,,,,\n"),
    "stops.txt": (
        "stop_id,stop_code,stop_name,stop_desc,stop_lat,stop_lon,zone_id,"
        "stop_url,location_type,parent_station,stop_timezone,"
        "wheelchair_boarding\n"
        "100,100,Village Shopping Centre,,47.5,-52.7,,,,,,0\n"
        "200,200,MUN Centre,,47.57,-52.73,,,,,,0\n"),
    "stop_times.txt": (
        "trip_id,arrival_time,departure_time,stop_id,stop_sequence,"
        "stop_headsign,pickup_type,drop_off_type,shape_dist_traveled,"
        "timepoint\n"
        "t1,07:00:00,07:00:00,100,1,,0,0,,0\n"
        "t1,07:20:00,07:20:00,200,2,,0,0,,0\n"
        "t2,08:00:00,08:00:00,100,1,,0,0,,0\n"
        "t2,08:20:00,08:20:00,200,2,,0,0,,0\n"
        "t3,09:00:00,09:00:00,100,1,,0,0,,0\n"
        "t4,07:30:00,07:30:00,200,1,,0,0,,0\n"),
}


def make_feed(tmp_path):
    path = tmp_path / "google_transit.zip"
    with zipfile.ZipFile(path, "w") as zf:
        for name, text in TABLES.items():
            zf.writestr(name, text)
    return path


def test_service_labels_come_from_calendar_flags():
    assert analyze.service_label(
        dict(zip(analyze.DAY_NAMES, "1111100"))) == "Weekday (Mon-Fri)"
    assert analyze.service_label(
        dict(zip(analyze.DAY_NAMES, "0000001"))) == "Sunday"


def test_counts_and_checks(tmp_path):
    feed = analyze.load_feed(make_feed(tmp_path))
    con = analyze.build_db(feed, tmp_path / "test.db")
    assert analyze.check_feed(feed, con) == 4
    _, by_day = analyze.run_query(con, "trips_by_day.sql")
    assert dict(by_day) == {"Weekday (Mon-Fri)": 3, "Sunday": 1}


def test_route_with_no_sunday_shows_zero(tmp_path):
    feed = analyze.load_feed(make_feed(tmp_path))
    con = analyze.build_db(feed, tmp_path / "test.db")
    _, rows = analyze.run_query(con, "trips_by_route.sql")
    assert rows[0] == ("1 Village-Institutes", 2, 0, 1)
    assert rows[1] == ("9 Torbay Rd-Institutes", 1, 0, 0)


def test_busiest_stop_and_starts_by_hour(tmp_path):
    feed = analyze.load_feed(make_feed(tmp_path))
    con = analyze.build_db(feed, tmp_path / "test.db")
    _, stops = analyze.run_query(con, "busiest_stops.sql")
    assert stops[0] == ("MUN Centre", 3)
    _, hours = analyze.run_query(con, "starts_by_hour.sql")
    assert hours == [(7, 2, None), (8, 1, -1)]


def test_workbook_has_live_formulas(tmp_path):
    tables = analyze.main(make_feed(tmp_path), tmp_path / "out")
    assert dict(tables["By day"][1])["Sunday"] == 1
    from openpyxl import load_workbook
    wb = load_workbook(tmp_path / "out" / "metrobus_dashboard.xlsx")
    dash = wb["Dashboard"]
    assert dash["B3"].value.startswith("=SUM(")
    assert "MATCH" in dash["B7"].value
    assert "Notes" in wb.sheetnames

def test_first_last_and_sunday_gaps(tmp_path):
    feed = analyze.load_feed(make_feed(tmp_path))
    con = analyze.build_db(feed, tmp_path / "t.db")
    _, fl = analyze.run_query(con, "first_last_trips.sql")
    assert ("Weekday (Mon-Fri)", "07:00:00", "08:00:00", 3) in fl
    _, gaps = analyze.run_query(con, "sunday_gaps.sql")
    assert gaps == [("9 Torbay Rd-Institutes", 1)]
