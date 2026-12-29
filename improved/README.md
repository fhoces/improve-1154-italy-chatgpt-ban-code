# The improved code

What it does, how it was checked and every open choice: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/run_all.py <inputs folder> --out <folder>` runs the chain: `events.py` (archive reader), `panel.py` (users and the balanced panel),
  `estimate.py` (equation (1), errors clustered by user). Switches: `code/settings.json`; their places in the paper: `out/choices.tsv`.
- `test/make_fake.py` writes made-up inputs; `test/run_tests.py` runs every check and the planted errors. `test/targets.tsv` holds the printed
  numbers of Table 1, Panel A, for comparison by hand; the code never reads it.
- `inputs/README.txt` says which files the chain needs and where they come from.
