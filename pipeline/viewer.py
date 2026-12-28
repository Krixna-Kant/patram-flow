"""Station evidence viewer for hand-checked Delhi 1877 rainfall.

Serves a simple page that shows the three source values, the original
scan crops, and the cross-table checker result. Readings come from
``pipeline.delhi_1877`` and ``pipeline.verify``. This repository has not
run Patram.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pipeline.delhi_1877 import (
    ARCHIVE_OCR_JUNE,
    AVERAGE,
    DEPARTURE,
    MONTHS,
    OBSERVATION,
    STATION,
    YEAR,
)
from pipeline.verify import MonthCheck, summarize, verify_delhi_1877

ROOT = Path(__file__).resolve().parent.parent
VIEWER_DIR = ROOT / "viewer"
DATA_PATH = VIEWER_DIR / "data.json"

ARCHIVE_ITEM = "https://archive.org/details/reportonmeteorol1877indiuoft"
PAGE_LINKS = {
    "n402": {
        "role": "observation",
        "table": "Table XII — inches of rainfall in each month of 1877",
        "page": "n402",
        "crop": "scans/n402-delhi.jpg",
        "viewer": f"{ARCHIVE_ITEM}/page/n402",
        "image": "https://archive.org/download/reportonmeteorol1877indiuoft/page/n402.jpg",
    },
    "n112": {
        "role": "average",
        "table": "Table XV — average monthly and annual rainfall",
        "page": "n112",
        "crop": "scans/n112-delhi.jpg",
        "viewer": f"{ARCHIVE_ITEM}/page/n112",
        "image": "https://archive.org/download/reportonmeteorol1877indiuoft/page/n112.jpg",
    },
    "n121": {
        "role": "departure",
        "table": "Table XVI — comparison of 1877 rainfall with the Table XV average",
        "page": "n121",
        "crop": "scans/n121-delhi.jpg",
        "viewer": f"{ARCHIVE_ITEM}/page/n121",
        "image": "https://archive.org/download/reportonmeteorol1877indiuoft/page/n121.jpg",
    },
}

EXPORT_FIELDS = (
    "station",
    "year",
    "month",
    "observation",
    "average",
    "departure",
    "status",
    "reading",
    "check_sum",
    "reason",
    "observation_page",
    "average_page",
    "departure_page",
)


def _check_dict(row: MonthCheck) -> dict[str, Any]:
    payload = row.as_dict()
    payload["year"] = YEAR
    payload["observation_page"] = OBSERVATION["page"]
    payload["average_page"] = AVERAGE["page"]
    payload["departure_page"] = DEPARTURE["page"]
    return payload


def reviewed_rows(results: list[MonthCheck] | None = None) -> list[dict[str, Any]]:
    rows = []
    for row in results or verify_delhi_1877():
        item = _check_dict(row)
        # Keep the printed observation, including "...". Never invent a reading.
        if row.status != "accepted":
            item["reading"] = None
        rows.append(item)
    return rows


def archive_ocr_june_check() -> MonthCheck:
    swapped = dict(OBSERVATION)
    swapped["June"] = ARCHIVE_OCR_JUNE
    return next(row for row in verify_delhi_1877(swapped) if row.month == "June")


def evidence_payload() -> dict[str, Any]:
    results = verify_delhi_1877()
    june = next(row for row in results if row.month == "June")
    ocr_june = archive_ocr_june_check()
    return {
        "title": "Station evidence viewer",
        "station": STATION,
        "year": YEAR,
        "default_station": STATION,
        "default_month": "June",
        "stations": [STATION],
        "months": list(MONTHS),
        "patram_ran_in_this_repo": False,
        "note": (
            "Values are hand-checked printed readings from the 1877 report. "
            "This repository has not run Patram. Missing observation cells "
            "printed as ... are left unread."
        ),
        "demo": {
            "station": STATION,
            "month": "June",
            "year": YEAR,
            "archive_ocr": ARCHIVE_OCR_JUNE,
            "observation": OBSERVATION["June"],
            "average": AVERAGE["June"],
            "departure": DEPARTURE["June"],
            "printed_check": _check_dict(june),
            "archive_ocr_check": _check_dict(ocr_june),
        },
        "sources": PAGE_LINKS,
        "tables": {
            "observation": OBSERVATION,
            "average": AVERAGE,
            "departure": DEPARTURE,
        },
        "checks": [_check_dict(row) for row in results],
        "summary": summarize(results),
        "reviewed": reviewed_rows(results),
    }


def export_csv(rows: list[dict[str, Any]] | None = None) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=EXPORT_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for row in rows or reviewed_rows():
        out = {field: row.get(field) for field in EXPORT_FIELDS}
        if out["reading"] is None:
            out["reading"] = ""
        if out["check_sum"] is None:
            out["check_sum"] = ""
        writer.writerow(out)
    return buffer.getvalue()


def export_json(payload: dict[str, Any] | None = None) -> str:
    data = payload or evidence_payload()
    document = {
        "station": data["station"],
        "year": data["year"],
        "patram_ran_in_this_repo": False,
        "note": data["note"],
        "summary": data["summary"],
        "readings": data["reviewed"],
    }
    return json.dumps(document, indent=2) + "\n"


def write_static_data(path: Path = DATA_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence_payload(), indent=2) + "\n", encoding="utf-8")
    return path


class ViewerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(VIEWER_DIR), **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path in {"/data.json", "/api/evidence"}:
            body = json.dumps(evidence_payload(), indent=2).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
            return
        if parsed.path in {"/export.csv", "/api/export.csv"}:
            body = export_csv().encode("utf-8")
            self._send(
                200,
                "text/csv; charset=utf-8",
                body,
                extra={"Content-Disposition": 'attachment; filename="delhi-1877-reviewed.csv"'},
            )
            return
        if parsed.path in {"/export.json", "/api/export.json"}:
            body = export_json().encode("utf-8")
            self._send(
                200,
                "application/json; charset=utf-8",
                body,
                extra={"Content-Disposition": 'attachment; filename="delhi-1877-reviewed.json"'},
            )
            return
        if parsed.path in {"/", "/index.html"}:
            self.path = "/index.html"
        super().do_GET()

    def _send(
        self,
        status: int,
        content_type: str,
        body: bytes,
        extra: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    write_static_data()
    server = ThreadingHTTPServer((host, port), ViewerHandler)
    print(f"Station evidence viewer: http://{host}:{port}/")
    print("Opens on Delhi, June 1877. Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Serve the Delhi 1877 station evidence viewer."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--write",
        action="store_true",
        help="write viewer/data.json and exit",
    )
    parser.add_argument(
        "--export",
        metavar="PATH",
        help="write reviewed Delhi readings as CSV and exit",
    )
    args = parser.parse_args(argv)

    if args.write:
        path = write_static_data()
        print(path)
        return 0
    if args.export:
        Path(args.export).write_text(export_csv(), encoding="utf-8")
        print(args.export)
        return 0

    serve(args.host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
