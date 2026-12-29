"""Made-up inputs in the layout of the real ones: GitHub Archive hourly files (the 2023 JSON layout, the 15 event types)
and a user file as a GraphQL scrape returns it (login, location, createdAt, followers, following, repositories, country).
Nothing here is data of the study. The generator writes its own record of every user-day (truth.csv) at the moment it
draws the events, not by counting them afterwards.
  python3 test/make_fake.py <out folder> [--scale 0.05] [--effect 0.02] [--seed 1]"""
import argparse, csv, gzip, json, os, random, zlib, datetime as dt
from collections import defaultdict

ACTOR_PATH = "users"  # the path segment of an actor link in GitHub Archive events

SAMPLE = ["2023-03-27", "2023-03-28", "2023-03-29", "2023-03-30", "2023-04-03", "2023-04-04", "2023-04-05", "2023-04-06"]
OTHER = ["2023-03-26", "2023-03-31", "2023-04-01", "2023-04-02", "2023-04-07"]     # Sunday, Friday, weekend, Good Friday
PLACES = {"IT": ["Milan, Italy", "Roma", "Torino, Piemonte", "Italy", "Napoli, Italia"],
          "FR": ["Paris, France", "Lyon", "France", "Toulouse, France"],
          "ES": ["Madrid, Spain", "Barcelona", "España", "Valencia, Spain"],
          "AT": ["Vienna, Austria", "Wien", "Graz, Austria"],
          "DE": ["Berlin, Germany", "München"]}
SHARE = {"IT": 0.30, "FR": 0.40, "ES": 0.24, "AT": 0.06}
N_LESS, N_EXP = 18710, 17648                       # group sizes of Table C.1


class Gen:
    def __init__(s, seed):
        s.r = random.Random(seed); s.eid = 26000000000; s.events = defaultdict(list); s.truth = {}

    def ev(s, user, typ, day, payload, repo=None, hour=None):
        r = s.r
        h = r.randrange(24) if hour is None else hour
        t = dt.datetime.strptime(day, "%Y-%m-%d") + dt.timedelta(hours=h, minutes=r.randrange(60), seconds=r.randrange(60))
        if repo is None:
            repo = f"{user['login']}/{r.choice(['tools', 'site', 'thesis', 'api', 'notes'])}" if r.random() < 0.6 \
                else f"{r.choice(['acme-labs', 'opendata-eu', 'pyproj', 'webcore', 'unimi-cs'])}/{r.choice(['core', 'docs', 'app'])}"
        s.eid += 1
        e = {"id": str(s.eid), "type": typ,
             "actor": {"id": user["id"], "login": user["login"], "display_login": user["login"], "gravatar_id": "",
                       "url": f"https://api.github.com/{ACTOR_PATH}/{user['login']}",
                       "avatar_url": f"https://avatars.githubusercontent.com/u/{user['id']}?"},
             "repo": {"id": zlib.crc32(repo.encode()) % 600000000, "name": repo, "url": f"https://api.github.com/repos/{repo}"},
             "payload": payload, "public": True, "created_at": t.strftime("%Y-%m-%dT%H:%M:%SZ")}
        s.events[t.strftime("%Y-%m-%d-") + str(t.hour)].append(e)

    def pr(s, action, merged=False):
        return {"action": action, "number": s.r.randrange(1, 900),
                "pull_request": {"merged": merged, "additions": s.r.randrange(1, 400), "deletions": s.r.randrange(0, 90),
                                 "changed_files": s.r.randrange(1, 12)}}

    def push(s, size):
        return {"repository_id": s.r.randrange(10**8), "push_id": s.r.randrange(10**10), "size": size, "distinct_size": size,
                "ref": "refs/heads/main", "head": "%040x" % s.r.getrandbits(160), "before": "%040x" % s.r.getrandbits(160),
                "commits": [{"sha": "%040x" % s.r.getrandbits(160), "message": "update", "distinct": True} for _ in range(size)]}

    def output_events(s, u, day):
        """At least one output action (Table B.1); returns the output count drawn."""
        n = 0
        for _ in range(s.r.choice([1, 1, 1, 2, 2, 3])):
            k = s.r.random()
            if k < 0.70:
                c = s.r.choice([1, 1, 2, 3, 5]); s.ev(u, "PushEvent", day, s.push(c)); n += c
            elif k < 0.80:
                s.ev(u, "IssuesEvent", day, {"action": "closed", "issue": {"number": s.r.randrange(900), "labels": []}}); n += 1
            elif k < 0.95:
                s.ev(u, "PullRequestEvent", day, s.pr("closed", merged=s.r.random() < 0.7)); n += 1
            else:
                s.ev(u, "ReleaseEvent", day, {"action": "published", "release": {"tag_name": "v1.0"}}); n += 1
        return n

    def other_events(s, u, day, k):
        """k actions that are not output under Table B.1 (some are output under other definitions)."""
        for _ in range(k):
            t = s.r.choices(["WatchEvent", "CreateEvent", "IssueCommentEvent", "IssuesEvent", "PullRequestEvent", "PushEvent0",
                             "ForkEvent", "DeleteEvent", "PullRequestReviewEvent", "PullRequestReviewCommentEvent",
                             "CommitCommentEvent", "GollumEvent", "MemberEvent", "PublicEvent"],
                            [20, 18, 12, 8, 8, 6, 5, 5, 5, 4, 2, 2, 1, 1])[0]
            if t == "IssuesEvent":
                s.ev(u, t, day, {"action": s.r.choice(["opened", "reopened"]), "issue": {"number": 1, "labels": []}})
            elif t == "PullRequestEvent":
                s.ev(u, t, day, s.pr(s.r.choice(["opened", "reopened"])))
            elif t == "PushEvent0":
                s.ev(u, "PushEvent", day, s.push(0))      # a push with no commit (a branch reset): no output
            elif t == "WatchEvent":
                s.ev(u, t, day, {"action": "started"})
            elif t == "MemberEvent":
                s.ev(u, t, day, {"action": "added", "member": {"login": "someone"}})
            elif t in ("IssueCommentEvent", "PullRequestReviewCommentEvent", "PullRequestReviewEvent"):
                s.ev(u, t, day, {"action": "created", "comment": {"body": "ok"}})
            else:
                s.ev(u, t, day, {})


def main():
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--scale", type=float, default=0.05)
    a.add_argument("--effect", type=float, default=0.02); a.add_argument("--seed", type=int, default=1)
    o = a.parse_args(); g = Gen(o.seed); r = g.r
    users, uid = [], 1000
    def new_user(country, year, created=None):
        nonlocal uid; uid += 1
        stem = r.choice(["marco", "Giulia", "jdupont", "LuisG", "anna", "dev", "Kev", "sofia", "pmartin", "Hans"])
        login = f"{stem}{r.choice(['', '-', ''])}{uid}{r.choice(['', 'x', 'Dev'])}"
        if created is None:
            created = dt.datetime(year, 1, 1) + dt.timedelta(days=r.randrange(365 if year < 2023 else 100), seconds=r.randrange(86400))
        u = {"id": uid, "login": login, "location": r.choice(PLACES[country]), "createdAt": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "followers": int(r.paretovariate(1.2)) - 1, "following": int(r.paretovariate(1.3)) - 1,
             "repositories": r.randrange(0, 80), "country": country}
        users.append(u); return u
    def country():
        return r.choices(list(SHARE), list(SHARE.values()))[0]
    less_years = [2017, 2018, 2019, 2020, 2021, 2022, 2023]; less_w = [16, 17, 17, 16, 15, 13, 6]
    exp_years = list(range(2009, 2017)); exp_w = [4, 6, 8, 10, 12, 14, 15, 16]
    n_less, n_exp = round(N_LESS * o.scale), round(N_EXP * o.scale)
    for less, n in ((1, n_less), (0, n_exp)):
        for _ in range(n):
            y = r.choices(less_years, less_w)[0] if less else r.choices(exp_years, exp_w)[0]
            u = new_user(country(), y); u["_in"] = True
            base = min(0.9, r.betavariate(0.9, 3.0)); act = min(0.95, base + r.betavariate(1.2, 3))
            forced = r.choice(SAMPLE)                       # every included user acts on at least one sample day
            for day in SAMPLE + OTHER:
                post = day >= "2023-04-03" and day in SAMPLE
                p_out = base + (o.effect if (less and post and u["country"] == "IT") else 0.0)
                out = r.random() < p_out
                n_out = g.output_events(u, day) if out else 0
                k = r.choice([0, 0, 1, 1, 2, 3, 5]) if r.random() < act else 0
                if day == forced and n_out == 0 and k == 0:
                    k = 1
                g.other_events(u, day, k)
                if day in SAMPLE:
                    g.truth[(u["login"].lower(), day)] = (n_out, None, k)   # output count as drawn
    # Users that must stay out: no sample-day event; only out-of-window days; other country; created too late.
    for _ in range(max(3, round(0.08 * (n_less + n_exp)))):
        u = new_user(country(), r.choice(less_years + exp_years)); u["_in"] = False
        for day in r.sample(OTHER, 2):
            g.output_events(u, day); g.other_events(u, day, 1)
    for _ in range(max(3, round(0.03 * (n_less + n_exp)))):
        u = new_user(country(), r.choice(less_years + exp_years)); u["_in"] = False      # scraped, never active
    for _ in range(max(3, round(0.05 * (n_less + n_exp)))):
        u = new_user("DE", r.choice(less_years)); u["_in"] = False
        for day in r.sample(SAMPLE, 3):
            g.output_events(u, day)
    for _ in range(max(3, round(0.01 * (n_less + n_exp)))):
        u = new_user("IT", 2023, created=dt.datetime(2023, 4, 12) + dt.timedelta(days=r.randrange(20))); u["_in"] = False
        for day in r.sample(SAMPLE[4:], 2):
            g.output_events(u, day)
    # actors with no profile in the scrape (the rest of the world)
    for _ in range(round(0.5 * (n_less + n_exp))):
        uid += 1; u = {"id": uid, "login": f"ghost{uid}"}
        for day in r.sample(SAMPLE + OTHER, 3):
            g.output_events(u, day); g.other_events(u, day, 2)
    os.makedirs(os.path.join(o.out, "archive"), exist_ok=True)
    start = dt.datetime(2023, 3, 26)
    for h in range(13 * 24):                         # every hour file of 26 March to 7 April, empty ones too
        t = start + dt.timedelta(hours=h); key = t.strftime("%Y-%m-%d-") + str(t.hour)
        evs = sorted(g.events.get(key, []), key=lambda e: e["created_at"])
        with gzip.open(os.path.join(o.out, "archive", key + ".json.gz"), "wt", encoding="utf-8") as f:
            for e in evs:
                f.write(json.dumps(e, separators=(",", ":")) + "\n")
    cols = ["login", "location", "createdAt", "followers", "following", "repositories", "country"]
    with open(os.path.join(o.out, "users.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader()
        for u in r.sample(users, len(users)):
            w.writerow(u)
    with open(os.path.join(o.out, "truth.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["key", "day", "out_count", "treated", "less_exp"])
        info = {u["login"].lower(): u for u in users}
        for (k, d), (n_out, _, _) in sorted(g.truth.items()):
            u = info[k]; w.writerow([k, d, n_out, int(u["country"] == "IT"), int(int(u["createdAt"][:4]) >= 2017)])
    json.dump({"effect": o.effect, "scale": o.scale, "seed": o.seed, "n_less": n_less, "n_exp": n_exp},
              open(os.path.join(o.out, "meta.json"), "w"))
    print(f"users in file {len(users)}, included {n_less + n_exp}, events {sum(len(v) for v in g.events.values())}")


if __name__ == "__main__":
    main()
