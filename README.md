# Monsoon Memory

Monsoon Memory helps researchers decide which station-level rainfall readings from [India's 1877 meteorological report](https://archive.org/details/reportonmeteorol1877indiuoft) to trust. Digital text of the report can contain wrong numbers. This repository checks a monthly observation against the printed average and signed departure for the same station, then keeps, flags, or abstains.

The claim is more reliable transcription of a public printed report. The project does not recover lost weather data.

## What the checker does

`pipeline/verify.py` matches station and month across three tables:

- observation, Table XII, page n402
- average, Table XV, page n112
- departure, Table XVI, page n121

A month is accepted only when average plus signed departure equals the printed observation at printed precision. A disagreement is flagged for review. If the observation is missing or printed as `...`, the checker abstains. It never presents a calculated value as a printed reading.

`pipeline/read.py` records the Kaggle load path that already worked for Patram 1.5: `Patram15Processor`, `processor(text, images)`, and `device_map="auto"` across two T4s. This repository scores recorded Kaggle reads. It does not run Patram.

Further detail is in [docs/method.md](docs/method.md) and [docs/kaggle.md](docs/kaggle.md).

## Delhi, June 1877

The station evidence viewer opens on Delhi, June 1877. These figures were checked by hand against the scans. Delhi is the demo station and is excluded from the held-out score.

| Source | Value |
| --- | --- |
| Archive OCR, observation page n402 | 8.70 |
| Printed observation, n402 | 3.70 |
| Printed average, n112 | 2.92 |
| Printed departure, n121 | +0.78 |

Average plus signed departure is 2.92 + 0.78 = 3.70, which matches the printed observation. The archive OCR value 8.70 disagrees with that check and is flagged. The checker keeps the printed reading 3.70.

On the hand-checked Delhi tables, the checker accepts 10 months, flags 0, and abstains on September and November because those observation cells are printed as `...`.

## How to run

Python 3 is enough. The checker, evaluation, tests, and viewer use the standard library.

From the repository root:

```bash
python3 -m pipeline.verify
python3 eval/run.py
python3 -m unittest tests.test_verify tests.test_viewer tests.test_eval
python3 -m pipeline.viewer
```

- Checker: `python3 -m pipeline.verify` prints the Delhi 1877 cross-table check. June is accepted as 3.70. Use `--json` for machine-readable output.
- Evaluation: `python3 eval/run.py` prints the held-out Gurgaon and Karnal scores. Use `--json` for machine-readable output.
- Tests: the unittest command above covers the checker, viewer, and evaluation.
- Viewer: `python3 -m pipeline.viewer`, then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Pick a month to see the three source values, the checker result, and the scan crops. Export reviewed Delhi readings as CSV or JSON.
- Public page: open [`site/index.html`](site/index.html) in a browser. No build step is required.

## Held-out score

`eval/cases.jsonl` holds hand-labelled Gurgaon and Karnal readings from the same three pages: 24 months. Delhi stays out of that score. Printed labels were checked against the scans. Patram readings are recorded Kaggle crop reads, with colons normalized to decimals.

`python3 eval/run.py` reports:

| System | Wrong accepts | Coverage | Accepted | Review |
| --- | --- | --- | --- | --- |
| Archive OCR | 5 | 0.958 | 23 | 1 |
| Patram alone | 0 | 0.958 | 23 | 1 |
| Patram with the checker | 0 | 0.958 | 23 | 1 |
| Checker on archive OCR | 0 | 0.500 | 12 | 12 |

The one review on the first three rows is Gurgaon November, whose observation is printed as `...`.

On these checked Patram reads, Patram alone and Patram with the checker accept the same 23 months. Both have 0 wrong accepts and coverage 0.958. Patram already matched the printed observations on this set, so the checker had no remaining Patram observation error to catch.

Archive OCR wrong accepts:

- Gurgaon August: OCR `010` vs printed `0.10`
- Gurgaon December: OCR `8.50` vs printed `3.50`
- Karnal March: OCR `110` vs printed `1.10`
- Karnal May: OCR `300` vs printed `3.00`
- Karnal December: OCR `8.10` vs printed `3.10`

A deliberate month swap is scored separately. Each month is given the next month's printed observation. A naive reader would accept 21 wrong values. The checker flagged 21 swaps, abstained on the missing Gurgaon November observation, and accepted 2 swaps whose neighbouring month printed the same observation: Gurgaon April from May (`0.90`) and Karnal August from September (`0.80`). Checker wrong accepts on the swap set: 0.

## Limitations

- Three stations on one report: Delhi for the demo, Gurgaon and Karnal for the held-out score. Other stations, years, and tables are untested.
- The held-out set is small: 24 months, with one missing observation. On these checked Patram reads, the checker matched Patram alone. A larger set with real Patram errors is still needed to measure whether the cross-table check reduces wrong accepts.
- Patram ran on a Kaggle GPU (T4 x2). This repository does not re-run the model. Reproducing inference needs that GPU path, `Patram15Processor`, and crop reads.
- The viewer currently serves hand-checked Delhi 1877 tables only.
- September and November Delhi observations, and Gurgaon November, stay unread because those cells are printed as `...`.
- The checker tests internal consistency of the printed tables. It does not independently measure rainfall.

## Documentation

- [docs/method.md](docs/method.md): observation, average, and departure tables; accept, flag, and abstain rules; held-out result.
- [docs/kaggle.md](docs/kaggle.md): Patram 1.5 load path on Kaggle T4 x2, including crop reads.

## License

MIT. See [LICENSE](LICENSE).
