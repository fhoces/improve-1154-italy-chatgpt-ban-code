# Improvement of "The Heterogeneous Productivity Effects of Generative AI: Evidence from Italy's ChatGPT Ban" (Kreitmeir and Raschky)

arXiv 2403.01964, version 2, 3 June 2024.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from GitHub Archive event files and a list of users to the user-day panel and equation (1) of Table 1, Panel A, with
every step the paper leaves open as a named switch, and tests on made-up files. Everything is in `improved/`. It holds none of the authors'
materials and no input data. The code has never run on the authors' data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2403.01964v2. The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **GitHub Archive hourly event files** (public, free, no sign-in): https://data.gharchive.org/, files `YYYY-MM-DD-H.json.gz` for the UTC hours of
  27 to 30 March and 3 to 6 April 2023 (about 16 GB). The same data are on Google BigQuery, which needs a Google Cloud account.
- **The user list** (login, location, account creation date, country), from the authors' scrape of the GitHub GraphQL API for a set of locations:
  not public. The repository the paper names for it (https://github.com/sodalabsio/GitHub_scrape) no longer exists.

## Running

Python 3 with numpy and pandas (statsmodels for the tests). From `improved/`:

    python3 test/make_fake.py fake --scale 0.05        # made-up inputs in the real layout
    python3 code/run_all.py fake --out out-fake        # the chain on them
    python3 test/run_tests.py scratch                  # all tests on made-up files; add --full for the paper's size

With the real inputs, put `archive/` and `users.csv` in a folder (see `improved/inputs/README.txt`) and run `python3 code/run_all.py <folder> --out out`.
