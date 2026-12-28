"""Hand-checked Delhi 1877 rainfall readings.

These values were read from the printed tables by a person. They are not
Patram output, and this repository has not run Patram.

Sources:
- observation: archive page n402
- average: archive page n112
- departure: archive page n121
"""

from __future__ import annotations

STATION = "Delhi"
YEAR = 1877

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

# Printed observation row. "..." means the cell is missing or unreadable.
OBSERVATION = {
    "station": STATION,
    "page": "n402",
    "January": "2.30",
    "February": "2.10",
    "March": "0.20",
    "April": "0.20",
    "May": "0.30",
    "June": "3.70",
    "July": "1.30",
    "August": "0.10",
    "September": "...",
    "October": "5.30",
    "November": "...",
    "December": "2.40",
    "Total": "17.90",
}

AVERAGE = {
    "station": STATION,
    "page": "n112",
    "years": "24-26",
    "January": "0.92",
    "February": "0.60",
    "March": "0.71",
    "April": "0.38",
    "May": "0.78",
    "June": "2.92",
    "July": "8.55",
    "August": "6.72",
    "September": "4.88",
    "October": "0.54",
    "November": "0.09",
    "December": "0.33",
    "Year": "27.42",
}

DEPARTURE = {
    "station": STATION,
    "page": "n121",
    "January": "+1.38",
    "February": "+1.50",
    "March": "-0.51",
    "April": "-0.18",
    "May": "-0.48",
    "June": "+0.78",
    "July": "-7.25",
    "August": "-6.62",
    "September": "-4.88",
    "October": "+4.76",
    "November": "-0.09",
    "December": "+2.07",
    "Year": "-9.52",
}

# Archive OCR for Delhi June on n402. The scan shows 3.70.
ARCHIVE_OCR_JUNE = "8.70"
