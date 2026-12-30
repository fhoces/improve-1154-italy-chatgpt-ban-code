# Improvement report: The Heterogeneous Productivity Effects of Generative AI (Italy's ChatGPT ban)

| | |
|---|---|
| Study | The Heterogeneous Productivity Effects of Generative AI: Evidence from Italy's ChatGPT Ban |
| Authors | David Kreitmeir and Paul A. Raschky, 2024 |
| Version used | arXiv version 2, 3 June 2024, https://arxiv.org/abs/2403.01964v2 |
| Census score before | 2 of 6: method described in detail with no materials; the repository the paper names for its user-location scraper no longer exists, and the authors' panel is not published |
| Census score after | 3 of 6: code for the whole chain from GitHub Archive event files and a user list to Table 1, written from the paper; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 5.02 dollars at API list prices: 2.46 for the searches, the code and its checks and 2.56 for the second check and this repository |

## 1. Summary
The authors published no code or data, and the repository that held their scraper of GitHub users by location no longer exists.
This repository adds Python code, written from the paper, that turns GitHub Archive hourly event files and a list of users into the user-day panel and estimates equation (1) for Table 1, Panel A, with every step the paper leaves open as a named switch.
It has run only on made-up files and on one real archive hour (to test the reader), so it reproduces no published number; with the authors' user list it would test the main result directly.

## 2. What the authors published
The paper (arXiv versions 1 and 2, and the same text on the first author's site), with Table 1, the definitions of Table B.1 and equation (1).
Appendix B.1 names a public GitHub repository for the scraper and its set of locations; it answered "Not Found" on 18 and 28 December 2026.
Searched again on 28 December 2026: DataCite by title, authors and DOI (no package); GitHub repository search by title and by the repository's name (nothing of the authors); the repositories of the first author (4, none for this paper) and of the research lab named in the address (24, none of that name); Crossref and OpenAlex (a preprint record only, no journal article); the first author's page (the paper is listed as under revision at a journal, with abstract, BibTeX and arXiv links, and no code or data).
The census found the same on 12 and 18 December 2026. The census does not use web-archive copies of a removed repository.

## 3. What was improved
`code/events.py` reads GitHub Archive hourly files (the 2023 JSON layout) and counts, for each user and day, the actions of Table B.1: the 15 event types, Output (commits, issues closed, pull requests closed and releases), the two other Output measures of Table 1, and issues closed.
`code/panel.py` reads the user list, keeps users of Italy, Austria, France and Spain created between 1 January 2009 and 11 April 2023, splits them at 2017 by account creation year, and builds the balanced panel of 8 user-days (27 to 30 March and 3 to 6 April 2023), with 1 when the user had any such action that day.
`code/estimate.py` estimates equation (1): user and date fixed effects, a linear trend for the treated group, and standard errors clustered by user.
`code/run_all.py` runs the chain and writes the panel and Table 1, Panel A, columns (1) to (4), for the overall, less experienced and experienced samples.
`code/settings.json` holds every open choice as a named switch.
`test/` holds a generator of made-up inputs in the real layout, the tests, and the printed targets of Table 1 (`test/targets.tsv`), which the code never reads.

## 4. How it was checked
All checks are in `out/checks.txt` (38 checks, all passed). They were run twice, the second time from a clean copy, with identical results.
- On made-up files (2 percent of the paper's sample size), the panel equals the generator's own record of every user-day, drawn before the events were written: same user-days, N equal to users times 8, the same output indicator on every row, the same groups.
- The estimator equals ordinary least squares with explicit user and date dummies and errors clustered by user (statsmodels), to 1e-8 for the coefficient and its standard error, under both readings of the fixed effects. The small-sample factor of the default switch differs from the dummy version by the expected ratio.
- Eight planted errors were each caught: issues of any action counted, pull requests of any action counted, pushes counted instead of commits, accounts of 2017 put among the experienced, days with no action dropped, the user taken from the repository owner instead of the actor, user fixed effects left out, and Friday and the weekend taken into the sample.
- At the paper's full size (36,358 users, 18,710 of them less experienced), made-up files give N = 290,864, 149,680 and 141,184, as printed. The effect of 0.02 planted for less experienced users in Italy after the ban lies inside the 95 percent interval (0.0274, standard error 0.0088), and 0 lies inside it for the experienced users, where nothing was planted.
- On one real GitHub Archive hour (27 March 2023, 10:00 to 11:00 UTC, 56,286 actors), every push event carries the field the code reads for commits, every pull request event carries the merged field, and the reader's output count by actor agrees with a second, plain count of the same file. This shows that the reader handles the real format. The second count was written by the same agent and is not fully independent.
- Every switch runs.
- A second check by a new agent wrote its own panel and estimator from the paper before reading this code. On the same made-up files the two panels agree on every user-day, and the coefficients agree under the default and under five other switches (local time, all users, users with output, day-of-week effects, calendar trend). Seven more planted errors were each caught: closed pull requests counted only when merged, releases left out, branch creation counted as output, the experience cut at 1 April 2017, the cut at 2016, the day taken one hour later, and the day taken one hour earlier. On the real hour an independent count gives the same 56,286 actors and 248,023 output actions.
Not checked: anything against the authors' numbers, because the user list is not public.

## 5. What it does not do
It does not reproduce any number of the paper. Made-up data never give a number of the study.
It does not rebuild the user list. The GitHub Archive events carry no location. The paper takes locations from the GitHub GraphQL API, which answers only with an access token, for a set of location terms that the paper does not print; locations typed today would also differ from those of April 2023.
It does not download the GitHub Archive files for the 8 sample days (about 16 GB; one hour is 75 to 95 MB).
It does not cover the package-contributor sample (which needs the lists of packages of page 8), the PR merge ratio of column (5), Panel B, the event study of Figure 1, or the appendix results.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`, listed with its place in the paper in `out/choices.tsv`.
- Which users enter the panel: those with at least one of the 15 event types on the 8 days (default), as Table C.1 prints a minimum of 1 event and N is users times 8; or all users of the list; or users with at least one output action.
- Over which days that one event is counted: the 8 sample days (default), or the whole collection window of 27 March to 9 April 2023 named on page 7. The second reading is not coded: the code reads only the archive hours of the 8 days. On made-up files it adds about 7 percent more users, so the printed N would separate the two.
- Which Output column (1) uses: the four items of Table B.1 (default), or any "productive" event, with the 5 types of footnote 20 or the 7 types of the Table B.1 note, as the text on page 7 describes column (1) as "Output limited to productive actions".
- Fixed effects: equation (1) as printed, with date effects (default), or the Table 1 notes, with day-of-week effects and a trend for each group. In a balanced panel the two give the same coefficient (an identity, checked also on random panels); only the standard error differs, by less than 0.1 percent.
- The day of an event: its date in UTC (default), or in Italian local time.
- How countries are assigned (the location term searched, or a map from location strings), how logins are compared (lower case), the trend index (1 to 8; counting calendar days instead moves the made-up estimate from 0.0274 to 0.0344, and the printed N cannot tell the two apart), the small-sample factor of the clustered errors, the dropping of the most active users (off; the winsorising of page 9 is stated for package contributors and cannot change a 0 or 1 outcome), and bot accounts (kept; the paper excludes them from the contributor list only).

## 7. How to get the data
- GitHub Archive hourly files: free, no sign-in, https://data.gharchive.org/ (or the BigQuery copy, which needs a Google Cloud account). None are in this repository.
- The user list (login, location, account creation date, country): held by the authors; the repository the paper names no longer exists. A new scrape would need a GitHub access token and the authors' set of locations, and would not give the April 2023 locations.

## 8. How to run it
Python 3.11 with numpy, pandas and (for the tests) statsmodels. From the folder `improved/`:
- With data: `python3 code/run_all.py <inputs folder> --out out`, where the inputs folder holds `archive/` and `users.csv` (see `inputs/README.txt`).
- Made-up inputs: `python3 test/make_fake.py <folder> --scale 0.05`.
- Tests: `python3 test/run_tests.py <scratch folder> [--full] [--real <one GitHub Archive hour file>]`.

## 9. Files
`improved/code/`: the chain (`events.py`, `panel.py`, `estimate.py`, `run_all.py`) and its switches (`settings.json`).
`improved/test/`: the generator of made-up inputs (`make_fake.py`), the tests (`run_tests.py`) and the printed targets of Table 1 (`targets.tsv`).
`improved/inputs/`: `README.txt` and `SOURCES.tsv`, no data.
`improved/out/`: `checks.txt`, `choices.tsv` and `main.txt`.
`improved/log/frozen.txt`: the note written before any code ran.
