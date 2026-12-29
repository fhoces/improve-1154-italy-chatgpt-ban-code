"""Read GitHub Archive hourly files (YYYY-MM-DD-H.json.gz) and count, for each user and day, the actions that make the
outcomes of Table 1 (definitions: Table B.1 of the paper's appendix). Only actors in the user list are kept."""
import gzip, json, os, re, datetime as dt
from collections import defaultdict

TYPES15 = ["CommitCommentEvent", "CreateEvent", "DeleteEvent", "ForkEvent", "GollumEvent", "IssuesEvent",
           "IssueCommentEvent", "MemberEvent", "PublicEvent", "PullRequestEvent", "PullRequestReviewEvent",
           "PullRequestReviewCommentEvent", "PushEvent", "ReleaseEvent", "WatchEvent"]          # Table B.1, "Events"
PROD5 = {"PullRequestEvent", "PullRequestReviewEvent", "PullRequestReviewCommentEvent", "PushEvent", "ReleaseEvent"}  # note 20
PROD7 = PROD5 | {"CreateEvent", "IssuesEvent"}                                                  # Table B.1 note
MEASURES = ["ev15", "out_b1", "out_shen", "out_ht", "issue_closed", "prod5", "prod7"]
FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d{1,2})\.json\.gz$")


def commits(p):
    return int(p.get("size") or 0)                         # Table B.1: "# Commits [PushEvent$.size]"


def measures(e):
    """Counts that one event adds to each measure of its user-day."""
    t, p = e["type"], e.get("payload") or {}
    a = p.get("action")
    c = {m: 0 for m in MEASURES}
    if t in TYPES15:
        c["ev15"] = 1
    if t == "PushEvent":
        c["out_b1"] = c["out_shen"] = c["out_ht"] = commits(p)
    elif t == "IssuesEvent":
        c["out_ht"] = 1
        if a == "closed":
            c["out_b1"] = c["issue_closed"] = 1
    elif t == "PullRequestEvent":
        c["out_shen"] = c["out_ht"] = 1
        if a == "closed":
            c["out_b1"] = 1
    elif t == "ReleaseEvent":
        c["out_b1"] = 1
    elif t in ("IssueCommentEvent", "PullRequestReviewCommentEvent", "CommitCommentEvent"):
        c["out_ht"] = 1
    c["prod5"] = int(t in PROD5)
    c["prod7"] = int(t in PROD7)
    return c


def event_day(created_at, clock):
    ts = dt.datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ")
    if clock == "rome":
        ts = ts + dt.timedelta(hours=2)                    # CEST on every sample day (from 26 March 2023)
    elif clock != "utc":
        raise SystemExit(f"day_clock must be utc or rome, not {clock}")
    return ts.strftime("%Y-%m-%d")


def actor_key(e, case):
    login = e["actor"]["login"]
    return login.lower() if case == "lower" else login


def hours_needed(days, clock):
    """UTC hour files that cover the sample days on the chosen clock."""
    out = []
    for d in days:
        start = dt.datetime.strptime(d, "%Y-%m-%d") - dt.timedelta(hours=2 if clock == "rome" else 0)
        out += [(start + dt.timedelta(hours=h)) for h in range(24)]
    return [f"{h:%Y-%m-%d}-{h.hour}.json.gz" for h in out]


def count(archive_dir, user_keys, days, clock, case):
    """Return {(user_key, day): {measure: count}} for the sample days, and a list of missing hour files."""
    need = hours_needed(days, clock)
    have = set(os.listdir(archive_dir))
    missing = [f for f in need if f not in have]
    dayset = set(days)
    tab = defaultdict(lambda: dict.fromkeys(MEASURES, 0))
    for f in sorted(set(need) & have):
        with gzip.open(os.path.join(archive_dir, f), "rt", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                e = json.loads(line)
                k = actor_key(e, case)
                if k not in user_keys:
                    continue
                d = event_day(e["created_at"], clock)
                if d not in dayset:
                    continue
                row = tab[(k, d)]
                for m, v in measures(e).items():
                    row[m] += v
    return tab, missing
