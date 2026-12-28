# patram-flow

Cross-table checks for station rainfall in India's 1877 meteorological report.

`pipeline/verify.py` matches Delhi by station and month across the hand-checked observation (n402), average (n112), and departure (n121) tables. A month is accepted only when average plus signed departure equals the printed observation. Missing observation cells stay unread.

`pipeline/read.py` records the Kaggle Patram load path that already worked. This repository has not run Patram.

`pipeline/viewer.py` serves the station evidence page. It opens on Delhi, June 1877: archive OCR 8.70, printed observation 3.70, average 2.92, departure +0.78.

`eval/cases.jsonl` holds hand-labelled Gurgaon and Karnal readings from the same three pages. Delhi stays out of that score. `eval/run.py` compares archive OCR, recorded Patram readings, and the cross-table checker, then scores a deliberate month swap separately. Gurgaon and Karnal Patram readings are recorded Kaggle reads, with colons normalized to decimals.

```bash
python3 -m pipeline.verify
python3 eval/run.py
python3 -m unittest tests.test_verify tests.test_viewer tests.test_eval
python3 -m pipeline.viewer
```

Then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Pick a month to see the three source values, the checker result, and the scan crops. Export the reviewed Delhi readings as CSV or JSON. September and November stay unread because those observation cells are printed as `...`.
