"""Small checks for the Delhi 1877 cross-table verifier."""

from __future__ import annotations

import unittest

from pipeline.delhi_1877 import (
    ARCHIVE_OCR_JUNE,
    AVERAGE,
    DEPARTURE,
    OBSERVATION,
)
from pipeline.verify import verify_delhi_1877, verify_month


class DelhiJuneVerifierTests(unittest.TestCase):
    def test_delhi_june_accepted_as_3_70(self) -> None:
        result = verify_month(
            station="Delhi",
            month="June",
            observation=OBSERVATION["June"],
            average=AVERAGE["June"],
            departure=DEPARTURE["June"],
        )
        self.assertEqual(result.status, "accepted")
        self.assertEqual(result.reading, "3.70")
        self.assertEqual(result.observation, "3.70")

        table_result = next(
            row for row in verify_delhi_1877() if row.month == "June"
        )
        self.assertEqual(table_result.status, "accepted")
        self.assertEqual(table_result.reading, "3.70")

    def test_swapped_archive_june_8_70_rejected(self) -> None:
        swapped = dict(OBSERVATION)
        swapped["June"] = ARCHIVE_OCR_JUNE
        result = next(
            row for row in verify_delhi_1877(swapped) if row.month == "June"
        )
        self.assertEqual(ARCHIVE_OCR_JUNE, "8.70")
        self.assertEqual(result.status, "flagged")
        self.assertIsNone(result.reading)
        self.assertEqual(result.observation, "8.70")
        self.assertNotEqual(result.reading, result.check_sum)


class DelhiAbstainTests(unittest.TestCase):
    def test_unreadable_observation_is_not_filled(self) -> None:
        results = {row.month: row for row in verify_delhi_1877()}
        for month in ("September", "November"):
            row = results[month]
            self.assertEqual(row.status, "abstained")
            self.assertIsNone(row.reading)
            self.assertEqual(row.observation, "...")


if __name__ == "__main__":
    unittest.main()
