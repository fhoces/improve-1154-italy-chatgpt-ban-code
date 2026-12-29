This folder holds no data. To run the chain on real data, put here:
  archive/   the GitHub Archive hourly files YYYY-MM-DD-H.json.gz for the UTC hours of 27 to 30 March and 3 to 6 April 2023
             (with day_clock = rome, from 26 March 22:00 UTC); free at https://data.gharchive.org/, about 16 GB.
  users.csv  the user scrape: columns login, location, createdAt (ISO, UTC), country (IT, AT, FR, ES or other).
             The authors' scrape (GitHub GraphQL API, users created 1 January 2009 to 11 April 2023, for their set of
             locations) is not public. With country_from = map, give --location-map with columns location_term, country.
Then: python3 code/run_all.py inputs --out out
test/targets.tsv holds the printed numbers of Table 1, Panel A, for comparison by hand.
Made-up inputs of the same layout: python3 test/make_fake.py <folder> --scale 0.05
