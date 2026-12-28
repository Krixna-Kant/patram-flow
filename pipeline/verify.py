"""Cross-table rainfall verifier.

Match station and month across the observation, average, and departure
tables. Accept a month only when average + signed departure equals the
printed observation at printed precision.

If the observation is missing or unreadable, abstain. Do not fill it from
the other tables. Flag disagreements. Never present a calculated value as
a printed reading.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping

from pipeline.delhi_1877 import (
    AVERAGE,
    DEPARTURE,
    MONTHS,
    OBSERVATION,
    STATION,
)

UNREADABLE_MARKERS = {
    "",
    ".",
    "..",
    "...",
    "…",
    "-",
    "—",
    "–",
    "na",
    "n/a",
    "unreadable",
    "missing",
}

PRINTED_NUMBER = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


@dataclass(frozen=True)
class MonthCheck:
    station: str
    month: str
    status: str
    observation: str | None
    average: str | None
    departure: str | None
    reading: str | None
    check_sum: str | None
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_station(name: str | None) -> str:
    return " ".join(str(name or "").split()).casefold()


def normalize_month(name: str | None) -> str:
    return str(name or "").strip().casefold()


def printed_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def is_unreadable(value: Any) -> bool:
    text = printed_text(value)
    if text is None:
        return True
    compact = text.replace(" ", "")
    if compact.casefold() in UNREADABLE_MARKERS:
        return True
    return set(compact) <= {".", "…"}


def parse_printed_number(value: Any) -> Decimal | None:
    text = printed_text(value)
    if text is None or is_unreadable(text):
        return None
    cleaned = text.replace("−", "-").replace(",", "")
    if not PRINTED_NUMBER.match(cleaned):
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def printed_precision(value: Any) -> int | None:
    text = printed_text(value)
    if text is None:
        return None
    cleaned = text.replace("−", "-").lstrip("+-")
    if "." not in cleaned:
        return 0
    fraction = cleaned.split(".", 1)[1]
    if not fraction.isdigit():
        return None
    return len(fraction)


def format_at_precision(number: Decimal, places: int) -> str:
    quant = Decimal("1").scaleb(-places)
    return f"{number.quantize(quant):.{places}f}"


def lookup_month(table: Mapping[str, Any], month: str) -> Any:
    wanted = normalize_month(month)
    for key, value in table.items():
        if normalize_month(key) == wanted:
            return value
    if wanted in {"year", "total"}:
        for alias in ("year", "total"):
            for key, value in table.items():
                if normalize_month(key) == alias:
                    return value
    return None


def stations_match(*tables: Mapping[str, Any]) -> bool:
    names = [normalize_station(table.get("station")) for table in tables]
    return bool(names[0]) and all(name == names[0] for name in names)


def verify_month(
    station: str,
    month: str,
    observation: Any,
    average: Any,
    departure: Any,
) -> MonthCheck:
    obs_text = printed_text(observation)
    avg_text = printed_text(average)
    dep_text = printed_text(departure)

    if is_unreadable(observation):
        return MonthCheck(
            station=station,
            month=month,
            status="abstained",
            observation=obs_text,
            average=avg_text,
            departure=dep_text,
            reading=None,
            check_sum=None,
            reason="observation missing or unreadable; not filled from other tables",
        )

    obs_num = parse_printed_number(observation)
    places = printed_precision(observation)
    if obs_num is None or places is None:
        return MonthCheck(
            station=station,
            month=month,
            status="abstained",
            observation=obs_text,
            average=avg_text,
            departure=dep_text,
            reading=None,
            check_sum=None,
            reason="observation is not a readable printed number",
        )

    avg_num = parse_printed_number(average)
    dep_num = parse_printed_number(departure)
    if avg_num is None or dep_num is None:
        missing = []
        if avg_num is None:
            missing.append("average")
        if dep_num is None:
            missing.append("departure")
        return MonthCheck(
            station=station,
            month=month,
            status="abstained",
            observation=obs_text,
            average=avg_text,
            departure=dep_text,
            reading=None,
            check_sum=None,
            reason=f"{' and '.join(missing)} missing or unreadable",
        )

    check = avg_num + dep_num
    check_text = format_at_precision(check, places)
    obs_at_precision = format_at_precision(obs_num, places)

    if Decimal(check_text) == Decimal(obs_at_precision):
        return MonthCheck(
            station=station,
            month=month,
            status="accepted",
            observation=obs_text,
            average=avg_text,
            departure=dep_text,
            reading=obs_text,
            check_sum=check_text,
            reason="average + signed departure equals the printed observation",
        )

    return MonthCheck(
        station=station,
        month=month,
        status="flagged",
        observation=obs_text,
        average=avg_text,
        departure=dep_text,
        reading=None,
        check_sum=check_text,
        reason=(
            "printed observation disagrees with average + signed departure "
            f"at printed precision ({obs_at_precision} vs {check_text})"
        ),
    )


def verify_tables(
    observation: Mapping[str, Any],
    average: Mapping[str, Any],
    departure: Mapping[str, Any],
    months: Iterable[str] = MONTHS,
) -> list[MonthCheck]:
    station = str(observation.get("station") or average.get("station") or departure.get("station") or "")
    if not stations_match(observation, average, departure):
        return [
            MonthCheck(
                station=station,
                month=month,
                status="abstained",
                observation=printed_text(lookup_month(observation, month)),
                average=printed_text(lookup_month(average, month)),
                departure=printed_text(lookup_month(departure, month)),
                reading=None,
                check_sum=None,
                reason="station names do not match across tables",
            )
            for month in months
        ]

    results = []
    for month in months:
        results.append(
            verify_month(
                station=str(observation.get("station") or station),
                month=month,
                observation=lookup_month(observation, month),
                average=lookup_month(average, month),
                departure=lookup_month(departure, month),
            )
        )
    return results


def verify_delhi_1877(
    observation: Mapping[str, Any] | None = None,
) -> list[MonthCheck]:
    return verify_tables(observation or OBSERVATION, AVERAGE, DEPARTURE)


def summarize(results: Iterable[MonthCheck]) -> dict[str, int]:
    counts = {"accepted": 0, "flagged": 0, "abstained": 0}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
    return counts


def format_report(results: Iterable[MonthCheck]) -> str:
    rows = list(results)
    lines = [
        f"{'Month':<12} {'Status':<10} {'Reading':<8} {'Obs':<8} {'Avg':<8} {'Dep':<8} Reason",
    ]
    for row in rows:
        reading = row.reading if row.reading is not None else "—"
        lines.append(
            f"{row.month:<12} {row.status:<10} {reading:<8} "
            f"{row.observation or '—':<8} {row.average or '—':<8} "
            f"{row.departure or '—':<8} {row.reason}"
        )
    counts = summarize(rows)
    lines.append(
        "accepted={accepted} flagged={flagged} abstained={abstained}".format(**counts)
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify hand-checked Delhi 1877 rainfall across three tables."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print machine-readable results",
    )
    args = parser.parse_args(argv)

    results = verify_delhi_1877()
    if args.json:
        print(json.dumps([row.as_dict() for row in results], indent=2))
    else:
        print(f"{STATION} 1877 cross-table check")
        print(format_report(results))
        june = next(row for row in results if row.month == "June")
        print(f"Delhi June: {june.status} as {june.reading}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
