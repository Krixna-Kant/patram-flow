# Cross-table method

Monsoon Memory checks station rainfall in [India's 1877 meteorological report](https://archive.org/details/reportonmeteorol1877indiuoft). The checker matches one station and one month across three printed tables, then accepts, flags, or abstains.

## Tables

| Role | Table | Archive page |
| --- | --- | --- |
| Observation | Table XII, inches of rainfall in each month of 1877 | n402 |
| Average | Table XV, average monthly and annual rainfall | n112 |
| Departure | Table XVI, comparison of 1877 rainfall with the Table XV average | n121 |

A month is accepted only when average plus signed departure equals the printed observation at printed precision. For Delhi, June 1877, that check is 2.92 + 0.78 = 3.70, which matches the printed observation.

A disagreement is flagged for review. The checker keeps the printed observation when the three tables agree. It never fills a calculated value as a printed reading.

## Abstain

If the observation is missing or printed as `...`, the checker abstains. It does not copy a value from the average or departure tables into that cell. Delhi September and November, and Gurgaon November, are printed as `...` and stay unread.

If the average or departure cannot be read, the checker also abstains. Station names must match across the three tables.

## What this repository scores

The Delhi demo uses hand-checked printed readings. The held-out score uses hand-labelled Gurgaon and Karnal readings from the same three pages. Delhi stays out of that score.

Patram readings in `eval/cases.jsonl` are recorded Kaggle crop reads, checked against the scans. See [kaggle.md](kaggle.md) for the load path. This repository does not re-run the model.

## Held-out result

`python3 eval/run.py` scores 24 months: Gurgaon and Karnal, January through December 1877.

| System | Wrong accepts | Coverage | Accepted | Review |
| --- | --- | --- | --- | --- |
| Archive OCR | 5 | 0.958 | 23 | 1 |
| Patram alone | 0 | 0.958 | 23 | 1 |
| Patram with the checker | 0 | 0.958 | 23 | 1 |

The one review on each of those rows is Gurgaon November, whose observation is printed as `...`.

On these checked Patram reads, Patram alone and Patram with the checker both had 0 wrong accepts and coverage 0.958 on 24 months. Both accepted the same 23 months. Patram already matched the printed observations on this set, so the checker had no remaining Patram observation error to catch.

A deliberate month swap is scored separately and is not mixed into the real-error table. Each month is given the next month's printed observation. A naive reader would accept 21 wrong values. The checker flagged 21 swaps, abstained on Gurgaon November, and accepted 2 swaps whose neighbouring month printed the same observation.

## Limits of the method

The checker tests whether the three printed tables agree. It does not independently measure rainfall, and it does not recover lost weather data. The held-out set is 24 months on two stations. A larger set with real Patram errors is still needed to measure whether the cross-table check reduces wrong accepts.
