#!/usr/bin/env python3
"""Held-out rainfall evaluation for Gurgaon and Karnal, 1877.

Delhi is the demo station and is excluded from every score.

Compares:
- archive.org OCR, if a case records it
- a recorded Patram reading, if one is present
- the cross-table checker

Wrong accepted values, coverage, and review counts are reported for the
real held-out months. A deliberate month swap is scored separately.

Recorded Patram readings are scored when present. Empty Patram columns
mean the Kaggle reads are still needed. Do not fill them with invented
model output. Colons in Patram tokens are normalized to decimals.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.delhi_1877 import MONTHS
from pipeline.verify import (
    is_unreadable,
    parse_printed_number,
    printed_precision,
    printed_text,
    verify_month,
)

CASES_PATH = Path(__file__).resolve().parent / "cases.jsonl"
DEMO_STATIONS = {"delhi"}
HELD_OUT_STATIONS = ("Gurgaon", "Karnal")
OCR_DECIMAL = re.compile(r"^([+-]?)(\d+)-(\d+)$")
OCR_SPACED_SIGN = re.compile(r"^([+-])\s+")
COLON_DECIMAL = re.compile(r"^([+-]?)(\d+):(\d+)$")


def load_cases(path: Path = CASES_PATH) -> list[dict[str, Any]]:
    cases = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        case = json.loads(line)
        station = str(case.get("station") or "")
        if station.casefold() in DEMO_STATIONS:
            raise ValueError(
                f"{path}:{line_no}: Delhi is the demo station and must stay out of the held-out set"
            )
        cases.append(case)
    return cases


def monthly_cases(cases: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [dict(case) for case in cases if case.get("kind", "month") == "month"]


def year_cases(cases: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [dict(case) for case in cases if case.get("kind") == "year"]


def normalize_archive_ocr(value: Any) -> str | None:
    """Turn archive djvu tokens into printed-style readings when the only change is the decimal mark.

    The archive text uses hyphens for decimal points (`1-80`, `+1-02`, `-  8-35`).
    Missing decimals (`010`, `110`) and merged cells are left unchanged.
    """
    text = printed_text(value)
    if text is None:
        return None
    compact = OCR_SPACED_SIGN.sub(r"\1", text)
    compact = compact.replace("−", "-")
    match = OCR_DECIMAL.match(compact.replace(" ", ""))
    if match:
        sign, whole, frac = match.groups()
        return f"{sign}{whole}.{frac}"
    return text


def normalize_patram(value: Any) -> str | None:
    """Keep recorded Patram readings, turning colons into decimal points."""
    text = printed_text(value)
    if text is None:
        return None
    compact = text.replace("−", "-").replace(" ", "")
    match = COLON_DECIMAL.match(compact)
    if match:
        sign, whole, frac = match.groups()
        return f"{sign}{whole}.{frac}"
    return text


def source_tables(case: Mapping[str, Any], source: str) -> dict[str, str | None]:
    block = case.get(source) or {}
    values = {
        "observation": printed_text(block.get("observation")),
        "average": printed_text(block.get("average")),
        "departure": printed_text(block.get("departure")),
    }
    if source == "archive_ocr":
        return {key: normalize_archive_ocr(val) for key, val in values.items()}
    if source == "patram":
        return {key: normalize_patram(val) for key, val in values.items()}
    return values


def patram_present(case: Mapping[str, Any]) -> bool:
    block = case.get("patram") or {}
    return any(printed_text(block.get(field)) for field in ("observation", "average", "departure"))


def readings_match(predicted: Any, gold: Any) -> bool:
    if is_unreadable(gold):
        return is_unreadable(predicted)
    pred_num = parse_printed_number(predicted)
    gold_num = parse_printed_number(gold)
    places = printed_precision(gold)
    if pred_num is None or gold_num is None or places is None:
        return printed_text(predicted) == printed_text(gold)
    quantum = Decimal("1").scaleb(-places)
    return pred_num.quantize(quantum) == gold_num.quantize(quantum)


def score_reader(cases: list[Mapping[str, Any]], source: str) -> dict[str, Any]:
    """A reader accepts any parseable observation and never cross-checks."""
    rows = []
    missing = 0
    for case in cases:
        gold = (case.get("printed") or {}).get("observation")
        if source == "patram" and not patram_present(case):
            missing += 1
            rows.append(
                {
                    "id": case["id"],
                    "station": case["station"],
                    "month": case["month"],
                    "gold": gold,
                    "reading": None,
                    "status": "missing",
                    "wrong_accept": False,
                }
            )
            continue
        tables = source_tables(case, source)
        reading = tables["observation"]
        if parse_printed_number(reading) is None:
            status = "abstained"
            accepted = None
        else:
            status = "accepted"
            accepted = reading
        wrong = status == "accepted" and not readings_match(accepted, gold)
        rows.append(
            {
                "id": case["id"],
                "station": case["station"],
                "month": case["month"],
                "gold": gold,
                "reading": accepted,
                "status": status,
                "wrong_accept": wrong,
            }
        )
    return summarize_rows(rows, missing=missing, source=source, role="reader")


def score_checker(cases: list[Mapping[str, Any]], source: str) -> dict[str, Any]:
    rows = []
    missing = 0
    for case in cases:
        gold = (case.get("printed") or {}).get("observation")
        if source == "patram" and not patram_present(case):
            missing += 1
            rows.append(
                {
                    "id": case["id"],
                    "station": case["station"],
                    "month": case["month"],
                    "gold": gold,
                    "reading": None,
                    "status": "missing",
                    "wrong_accept": False,
                    "reason": "Patram reading not recorded",
                }
            )
            continue
        tables = source_tables(case, source)
        result = verify_month(
            station=str(case["station"]),
            month=str(case["month"]),
            observation=tables["observation"],
            average=tables["average"],
            departure=tables["departure"],
        )
        wrong = result.status == "accepted" and not readings_match(result.reading, gold)
        rows.append(
            {
                "id": case["id"],
                "station": case["station"],
                "month": case["month"],
                "gold": gold,
                "reading": result.reading,
                "status": result.status,
                "wrong_accept": wrong,
                "reason": result.reason,
                "observation": result.observation,
                "average": result.average,
                "departure": result.departure,
                "check_sum": result.check_sum,
            }
        )
    return summarize_rows(rows, missing=missing, source=source, role="checker")


def summarize_rows(
    rows: list[dict[str, Any]],
    *,
    missing: int,
    source: str,
    role: str,
) -> dict[str, Any]:
    n = len(rows)
    counts = Counter(row["status"] for row in rows)
    accepted = counts.get("accepted", 0)
    flagged = counts.get("flagged", 0)
    abstained = counts.get("abstained", 0)
    wrong = sum(1 for row in rows if row["wrong_accept"])
    reviewed = flagged + abstained
    scored = n - missing
    coverage = (accepted / scored) if scored else None
    return {
        "source": source,
        "role": role,
        "n": n,
        "missing": missing,
        "accepted": accepted,
        "flagged": flagged,
        "abstained": abstained,
        "review": reviewed,
        "wrong_accepted": wrong,
        "coverage": coverage,
        "rows": rows,
    }


def next_month(month: str) -> str:
    index = MONTHS.index(month)
    return MONTHS[(index + 1) % len(MONTHS)]


def score_month_swap(cases: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Score a deliberate swap: each month is given the next month's printed observation.

    Average and departure stay on the labelled month. This is not mixed into
    the real-error score.
    """
    by_station_month = {(case["station"], case["month"]): case for case in cases}
    rows = []
    for case in cases:
        swapped_month = next_month(str(case["month"]))
        donor = by_station_month[(case["station"], swapped_month)]
        swapped_obs = (donor.get("printed") or {}).get("observation")
        gold = (case.get("printed") or {}).get("observation")
        printed = case.get("printed") or {}
        naive_wrong = parse_printed_number(swapped_obs) is not None and not readings_match(
            swapped_obs, gold
        )
        result = verify_month(
            station=str(case["station"]),
            month=str(case["month"]),
            observation=swapped_obs,
            average=printed.get("average"),
            departure=printed.get("departure"),
        )
        checker_wrong = result.status == "accepted" and not readings_match(result.reading, gold)
        rows.append(
            {
                "id": case["id"],
                "station": case["station"],
                "month": case["month"],
                "swapped_from": swapped_month,
                "gold": gold,
                "swapped_observation": swapped_obs,
                "naive_wrong_accept": naive_wrong,
                "checker_status": result.status,
                "checker_reading": result.reading,
                "checker_wrong_accept": checker_wrong,
                "reason": result.reason,
            }
        )
    n = len(rows)
    return {
        "n": n,
        "naive_wrong_accepted": sum(1 for row in rows if row["naive_wrong_accept"]),
        "checker_accepted": sum(1 for row in rows if row["checker_status"] == "accepted"),
        "checker_flagged": sum(1 for row in rows if row["checker_status"] == "flagged"),
        "checker_abstained": sum(1 for row in rows if row["checker_status"] == "abstained"),
        "checker_wrong_accepted": sum(1 for row in rows if row["checker_wrong_accept"]),
        "checker_review": sum(
            1 for row in rows if row["checker_status"] in {"flagged", "abstained"}
        ),
        "same_value_accepts": [
            {
                "station": row["station"],
                "month": row["month"],
                "swapped_from": row["swapped_from"],
                "observation": row["swapped_observation"],
            }
            for row in rows
            if row["checker_status"] == "accepted"
            and readings_match(row["swapped_observation"], row["gold"])
        ],
        "rows": rows,
    }


def format_coverage(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.3f}"


def format_system(score: Mapping[str, Any], title: str) -> list[str]:
    if score["missing"] == score["n"] and score["n"]:
        return [
            f"{title}: no recorded readings ({score['missing']}/{score['n']} empty). "
            "Kaggle Patram reads are still needed."
        ]
    return [
        (
            f"{title}: wrong_accepted={score['wrong_accepted']} "
            f"coverage={format_coverage(score['coverage'])} "
            f"accepted={score['accepted']} review={score['review']} "
            f"(flagged={score['flagged']} abstained={score['abstained']}) "
            f"n={score['n']}"
            + (f" missing={score['missing']}" if score["missing"] else "")
        )
    ]


def build_report(cases: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    loaded = cases if cases is not None else load_cases()
    months = monthly_cases(loaded)
    years = year_cases(loaded)
    stations = sorted({case["station"] for case in months})
    patram_cases = sum(1 for case in months if patram_present(case))
    unread = sorted(
        {
            case["station"]
            for case in months
            if not patram_present(case)
        }
    )
    gurgaon_months = [case for case in months if case["station"] == "Gurgaon"]
    karnal_months = [case for case in months if case["station"] == "Karnal"]
    report = {
        "demo_excluded": ["Delhi"],
        "stations": stations,
        "held_out_months": len(months),
        "patram_recorded_months": patram_cases,
        "patram_needed": bool(unread),
        "patram_unread_stations": unread,
        "note": (
            "Delhi is the demo and is excluded from the score. "
            "Printed values were hand-labelled from archive pages n402, n112, and n121. "
            "Gurgaon and Karnal Patram readings are recorded Kaggle reads checked against the scans."
        ),
        "archive_ocr_reader": score_reader(months, "archive_ocr"),
        "patram_reader": score_reader(months, "patram"),
        "patram_reader_gurgaon": score_reader(gurgaon_months, "patram"),
        "patram_reader_karnal": score_reader(karnal_months, "patram"),
        "checker_on_printed": score_checker(months, "printed"),
        "checker_on_archive_ocr": score_checker(months, "archive_ocr"),
        "checker_on_patram": score_checker(months, "patram"),
        "checker_on_patram_gurgaon": score_checker(gurgaon_months, "patram"),
        "checker_on_patram_karnal": score_checker(karnal_months, "patram"),
        "month_swap": score_month_swap(months),
        "year_checker_on_printed": score_checker(years, "printed") if years else None,
        "year_checker_on_patram": score_checker(years, "patram") if years else None,
    }
    return report


def format_report(report: Mapping[str, Any]) -> str:
    lines = [
        "Held-out rainfall evaluation (1877)",
        f"Stations: {', '.join(report['stations'])}",
        "Delhi excluded: demo only",
        f"Held-out months: {report['held_out_months']}",
        "",
        "Real errors",
    ]
    lines.extend(format_system(report["archive_ocr_reader"], "Archive OCR reader"))
    lines.extend(format_system(report["patram_reader"], "Patram alone"))
    lines.extend(format_system(report["patram_reader_gurgaon"], "Gurgaon Patram alone"))
    lines.extend(format_system(report["patram_reader_karnal"], "Karnal Patram alone"))
    lines.extend(format_system(report["checker_on_printed"], "Checker on printed labels"))
    lines.extend(format_system(report["checker_on_archive_ocr"], "Checker on archive OCR"))
    lines.extend(format_system(report["checker_on_patram"], "Patram with checker"))
    lines.extend(format_system(report["checker_on_patram_gurgaon"], "Gurgaon Patram with checker"))
    lines.extend(format_system(report["checker_on_patram_karnal"], "Karnal Patram with checker"))
    swap = report["month_swap"]
    lines.extend(
        [
            "",
            "Month swap (scored separately)",
            (
                f"Swaps: {swap['n']}; naive wrong accepted={swap['naive_wrong_accepted']}; "
                f"checker wrong accepted={swap['checker_wrong_accepted']} "
                f"accepted={swap['checker_accepted']} flagged={swap['checker_flagged']} "
                f"abstained={swap['checker_abstained']} review={swap['checker_review']}"
            ),
        ]
    )
    if swap["same_value_accepts"]:
        lines.append(
            "Checker accepted swaps whose neighbouring month printed the same observation:"
        )
        for row in swap["same_value_accepts"]:
            lines.append(
                f"  {row['station']} {row['month']} from {row['swapped_from']}: {row['observation']}"
            )
    if report["patram_needed"]:
        unread = ", ".join(report["patram_unread_stations"]) or "held-out stations"
        lines.extend(
            [
                "",
                f"Patram: Kaggle reads are still needed for {unread}. "
                "Those Patram columns are empty.",
            ]
        )
    wrong_ocr = [
        row
        for row in report["archive_ocr_reader"]["rows"]
        if row["wrong_accept"]
    ]
    if wrong_ocr:
        lines.append("")
        lines.append("Archive OCR wrong accepted observations")
        for row in wrong_ocr:
            lines.append(
                f"  {row['station']} {row['month']}: OCR {row['reading']} vs printed {row['gold']}"
            )
    checker_wrong = [
        row
        for row in report["checker_on_archive_ocr"]["rows"]
        if row["wrong_accept"]
    ]
    lines.append("")
    if checker_wrong:
        lines.append("Checker wrong accepted values on archive OCR")
        for row in checker_wrong:
            lines.append(
                f"  {row['station']} {row['month']}: accepted {row['reading']} vs printed {row['gold']}"
            )
    else:
        lines.append("Checker wrong accepted values on archive OCR: 0")
    swap_wrong = [row for row in swap["rows"] if row["checker_wrong_accept"]]
    if swap_wrong:
        lines.append("")
        lines.append("Month-swap checker wrong accepts")
        for row in swap_wrong:
            lines.append(
                f"  {row['station']} {row['month']}: swapped {row['swapped_observation']} "
                f"from {row['swapped_from']} accepted against printed {row['gold']}"
            )
    return "\n".join(lines)


def json_ready(report: Mapping[str, Any]) -> dict[str, Any]:
    payload = json.loads(json.dumps(report))
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Score the held-out Gurgaon and Karnal rainfall set. Delhi is excluded."
    )
    parser.add_argument(
        "--cases",
        type=Path,
        default=CASES_PATH,
        help="path to eval/cases.jsonl",
    )
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    args = parser.parse_args(argv)

    report = build_report(load_cases(args.cases))
    if args.json:
        print(json.dumps(json_ready(report), indent=2))
    else:
        print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
