"""Held-out evaluation checks. Delhi stays out of the score."""

from __future__ import annotations

import unittest
from pathlib import Path

from eval.run import (
    build_report,
    load_cases,
    monthly_cases,
    normalize_archive_ocr,
    normalize_patram,
)


ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "eval" / "cases.jsonl"


class HeldOutCasesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cases = load_cases(CASES)
        self.months = monthly_cases(self.cases)

    def test_delhi_is_not_in_the_held_out_set(self) -> None:
        stations = {case["station"] for case in self.cases}
        self.assertEqual(stations, {"Gurgaon", "Karnal"})
        self.assertNotIn("Delhi", stations)

    def test_monthly_cases_cover_both_stations(self) -> None:
        self.assertEqual(len(self.months), 24)
        by_station = {}
        for case in self.months:
            by_station.setdefault(case["station"], []).append(case["month"])
        self.assertEqual(len(by_station["Gurgaon"]), 12)
        self.assertEqual(len(by_station["Karnal"]), 12)

    def test_patram_readings_match_printed_labels(self) -> None:
        for case in self.cases:
            patram = case["patram"]
            self.assertEqual(patram["observation"], case["printed"]["observation"])
            self.assertEqual(patram["average"], case["printed"]["average"])
            self.assertEqual(patram["departure"], case["printed"]["departure"])

    def test_gurgaon_november_observation_is_missing(self) -> None:
        case = next(
            row
            for row in self.months
            if row["station"] == "Gurgaon" and row["month"] == "November"
        )
        self.assertEqual(case["printed"]["observation"], "...")


class HeldOutScoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.report = build_report(load_cases(CASES))

    def test_printed_checker_has_no_wrong_accepts(self) -> None:
        score = self.report["checker_on_printed"]
        self.assertEqual(score["wrong_accepted"], 0)
        self.assertEqual(score["accepted"], 23)
        self.assertEqual(score["abstained"], 1)
        gurgaon_nov = next(
            row
            for row in score["rows"]
            if row["station"] == "Gurgaon" and row["month"] == "November"
        )
        self.assertEqual(gurgaon_nov["status"], "abstained")
        self.assertIsNone(gurgaon_nov["reading"])

    def test_archive_ocr_records_real_observation_errors(self) -> None:
        wrong = {
            (row["station"], row["month"]): row
            for row in self.report["archive_ocr_reader"]["rows"]
            if row["wrong_accept"]
        }
        self.assertEqual(wrong[("Gurgaon", "December")]["gold"], "3.50")
        self.assertEqual(wrong[("Gurgaon", "December")]["reading"], "8.50")
        self.assertEqual(wrong[("Karnal", "December")]["gold"], "3.10")
        self.assertEqual(wrong[("Karnal", "December")]["reading"], "8.10")

    def test_held_out_patram_alone_and_with_checker(self) -> None:
        self.assertFalse(self.report["patram_needed"])
        self.assertEqual(self.report["patram_unread_stations"], [])
        reader = self.report["patram_reader"]
        checker = self.report["checker_on_patram"]
        self.assertEqual(reader["n"], 24)
        self.assertEqual(reader["missing"], 0)
        self.assertEqual(reader["wrong_accepted"], 0)
        self.assertEqual(reader["accepted"], 23)
        self.assertEqual(reader["abstained"], 1)
        self.assertEqual(checker["wrong_accepted"], 0)
        self.assertEqual(checker["accepted"], 23)
        self.assertEqual(checker["abstained"], 1)
        gurgaon_reader = self.report["patram_reader_gurgaon"]
        karnal_reader = self.report["patram_reader_karnal"]
        self.assertEqual(gurgaon_reader["accepted"], 11)
        self.assertEqual(gurgaon_reader["abstained"], 1)
        self.assertEqual(karnal_reader["accepted"], 12)
        self.assertEqual(karnal_reader["wrong_accepted"], 0)
        self.assertEqual(self.report["checker_on_patram_gurgaon"]["accepted"], 11)
        self.assertEqual(self.report["checker_on_patram_karnal"]["accepted"], 12)

    def test_month_swap_is_scored_separately(self) -> None:
        swap = self.report["month_swap"]
        real = self.report["checker_on_printed"]
        self.assertEqual(swap["n"], 24)
        self.assertEqual(swap["naive_wrong_accepted"], 21)
        self.assertEqual(swap["checker_wrong_accepted"], 0)
        self.assertEqual(real["wrong_accepted"], 0)
        same = {(row["station"], row["month"]) for row in swap["same_value_accepts"]}
        self.assertEqual(same, {("Gurgaon", "April"), ("Karnal", "August")})


class ArchiveOcrNormalizeTests(unittest.TestCase):
    def test_hyphen_decimal_becomes_printed_point(self) -> None:
        self.assertEqual(normalize_archive_ocr("1-80"), "1.80")
        self.assertEqual(normalize_archive_ocr("+1-02"), "+1.02")
        self.assertEqual(normalize_archive_ocr("-  8-35"), "-8.35")

    def test_missing_decimal_is_not_invented(self) -> None:
        self.assertEqual(normalize_archive_ocr("010"), "010")
        self.assertEqual(normalize_archive_ocr("110"), "110")

    def test_patram_colons_become_decimals(self) -> None:
        self.assertEqual(normalize_patram("1:80"), "1.80")
        self.assertEqual(normalize_patram("+1:02"), "+1.02")
        self.assertEqual(normalize_patram("-8:35"), "-8.35")
        self.assertEqual(normalize_patram("..."), "...")


if __name__ == "__main__":
    unittest.main()
