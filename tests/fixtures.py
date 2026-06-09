"""
Shared test fixtures for PLC Logger test suite.
Creates realistic sample CSV files in UTF-16 encoding matching the logger format.
"""
import os
import io
import tempfile

# CSV rows format: time,event_code,event_text[,data[,flags]]
# Timestamps: yy/mm/dd HH:MM:SS  (e.g. 26/05/15 08:00:01)

SAMPLE_ROWS = [
    # 08:00 — startup, 10 produced, 1 scrap, 1 error
    "26/05/15 08:00:01,B1,Operation mode change,1,",
    "26/05/15 08:01:00,E1,Quantity counter Up,,",
    "26/05/15 08:02:00,E0,Production counter Up,,",
    "26/05/15 08:03:00,E1,Quantity counter Up,,",
    "26/05/15 08:04:00,E0,Production counter Up,,",
    "26/05/15 08:05:00,E1,Quantity counter Up,,",
    "26/05/15 08:05:30,E03,Increment arbitrary counter,Sensor overload axis 3,1",
    "26/05/15 08:06:00,E0,Production counter Up,,",
    "26/05/15 08:07:00,E1,Quantity counter Up,,",
    "26/05/15 08:07:30,E2,NG counter Up,,",
    "26/05/15 08:08:00,E0,Production counter Up,,",
    "26/05/15 08:09:00,E1,Quantity counter Up,,",
    "26/05/15 08:10:00,E0,Production counter Up,,",
    # 09:00 — 5 produced, 0 scrap, 2 errors
    "26/05/15 09:01:00,E1,Quantity counter Up,,",
    "26/05/15 09:02:00,E0,Production counter Up,,",
    "26/05/15 09:02:30,E03,Increment arbitrary counter,Air pressure low,1",
    "26/05/15 09:03:00,E1,Quantity counter Up,,",
    "26/05/15 09:04:00,E0,Production counter Up,,",
    "26/05/15 09:04:30,E03,Increment arbitrary counter,Sensor overload axis 3,1",
    "26/05/15 09:05:00,E1,Quantity counter Up,,",
    "26/05/15 09:06:00,E0,Production counter Up,,",
    "26/05/15 09:07:00,E1,Quantity counter Up,,",
    "26/05/15 09:08:00,E0,Production counter Up,,",
    "26/05/15 09:09:00,E1,Quantity counter Up,,",
    "26/05/15 09:10:00,E0,Production counter Up,,",
    # Malformed line (should be skipped)
    "CORRUPT DATA LINE NO COMMAS",
]

# Known expected values from SAMPLE_ROWS
EXPECTED = {
    "total_produced": 10,     # 5 E0 in 08:00, 5 E0 in 09:00
    "total_input":    10,     # 5 E1 in 08:00, 5 E1 in 09:00
    "total_scrap":    1,      # 1 E2
    "yield_rate":     90.0,   # (10-1)/10 * 100
    "top_error_1_desc": "Sensor overload axis 3",
    "top_error_1_count": 2,
    "top_error_2_desc": "Air pressure low",
    "top_error_2_count": 1,
    "timeline_hours": ["08:00", "09:00"],
    "hour_08_produced": 5,
    "hour_09_produced": 5,
    "hour_08_errors":   1,
    "hour_09_errors":   2,
}


def make_csv_file(rows=None, encoding='utf-16') -> str:
    """
    Creates a temporary CSV file in the given encoding and returns its path.
    Caller is responsible for deleting it (or use in a context manager via tempfile).
    """
    if rows is None:
        rows = SAMPLE_ROWS
    content = "\n".join(rows) + "\n"
    tmp = tempfile.NamedTemporaryFile(
        mode='w', suffix='.csv', encoding=encoding,
        delete=False, newline='\n'
    )
    tmp.write(content)
    tmp.close()
    return tmp.name


def make_empty_csv_file(encoding='utf-16') -> str:
    """Creates an empty temporary CSV file."""
    return make_csv_file(rows=[], encoding=encoding)
