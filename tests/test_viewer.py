"""Checks for the Delhi 1877 station evidence viewer payload and export."""

from __future__ import annotations

import csv
import io
import unittest

from pipeline.delhi_1877 import ARCHIVE_OCR_JUNE, OBSERVATION
from pipeline.viewer import archive_ocr_june_check, evidence_payload, export_csv, reviewed_rows


class ViewerPayloadTests(unittest.TestCase):
    def test_opens_on_delhi_june_demo_values(self) -> None:
        payload = evidence_payload()
        self.assertEqual(payload["default_station"], "Delhi")
        self.assertEqual(payload["default_month"], "June")
        self.assertEqual(payload["demo"]["archive_ocr"], "8.70")
        self.assertEqual(payload["demo"]["observation"], "3.70")
        self.assertEqual(payload["demo"]["average"], "2.92")
        self.assertEqual(payload["demo"]["departure"], "+0.78")
        self.assertEqual(payload["demo"]["printed_check"]["status"], "accepted")
        self.assertEqual(payload["demo"]["printed_check"]["reading"], "3.70")
        self.assertFalse(payload["patram_ran_in_this_repo"])

    def test_archive_ocr_june_is_flagged(self) -> None:
        result = archive_ocr_june_check()
        self.assertEqual(ARCHIVE_OCR_JUNE, "8.70")
        self.assertEqual(result.status, "flagged")
        self.assertIsNone(result.reading)
        self.assertEqual(result.observation, "8.70")

    def test_september_and_november_are_not_invented(self) -> None:
        rows = {row["month"]: row for row in reviewed_rows()}
        for month in ("September", "November"):
            row = rows[month]
            self.assertEqual(row["observation"], "...")
            self.assertEqual(row["status"], "abstained")
            self.assertIsNone(row["reading"])
            self.assertEqual(OBSERVATION[month], "...")


class ViewerExportTests(unittest.TestCase):
    def test_csv_keeps_missing_months_unread(self) -> None:
        text = export_csv()
        rows = list(csv.DictReader(io.StringIO(text)))
        by_month = {row["month"]: row for row in rows}
        self.assertEqual(by_month["June"]["reading"], "3.70")
        self.assertEqual(by_month["June"]["status"], "accepted")
        for month in ("September", "November"):
            self.assertEqual(by_month[month]["observation"], "...")
            self.assertEqual(by_month[month]["reading"], "")
            self.assertEqual(by_month[month]["check_sum"], "")
            self.assertEqual(by_month[month]["status"], "abstained")


if __name__ == "__main__":
    unittest.main()
