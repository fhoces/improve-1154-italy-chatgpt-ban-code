"""Users from the profile file, the sample of users, and the balanced user-day panel (paper pages 7 to 9)."""
import csv, datetime as dt
import numpy as np, pandas as pd
from events import MEASURES

OUTCOME_COL = {"tableB1": "out_b1", "productive5": "prod5", "productive7": "prod7"}


def load_users(path, s, location_map=None):
    u = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in ("login", "location", "createdAt"):
        if c not in u.columns:
            raise SystemExit(f"user file lacks column {c}")
    if s["country_from"] == "column":
        if "country" not in u.columns:
            raise SystemExit("country_from=column needs a column country in the user file")
    elif s["country_from"] == "map":
        if location_map is None:
            raise SystemExit("country_from=map needs a location map file (location_term, country)")
        m = pd.read_csv(location_map, dtype=str, keep_default_na=False)
        terms = [(t.lower(), c) for t, c in zip(m["location_term"], m["country"])]
        def find(loc):
            hits = {c for t, c in terms if t and t in loc.lower()}
            return hits.pop() if len(hits) == 1 else ""      # no match or two countries: out
        u["country"] = u["location"].map(find)
    else:
        raise SystemExit("country_from must be column or map")
    u["created"] = pd.to_datetime(u["createdAt"], utc=True)
    lo = pd.Timestamp(s["created_from"], tz="UTC")
    hi = pd.Timestamp(s["created_to"], tz="UTC") + pd.Timedelta(days=1)
    keep = u["country"].isin(s["treated"] + s["control"]) & (u["created"] >= lo) & (u["created"] < hi)
    if s["exclude_bots"]:
        keep &= ~u["login"].str.lower().str.endswith("[bot]")
    u = u[keep].copy()
    u["key"] = u["login"].str.lower() if s["login_case"] == "lower" else u["login"]
    dup = u["key"].duplicated(keep=False)
    if dup.any():
        raise SystemExit(f"{dup.sum()} rows share a login in the user file; resolve them first")
    u["treated"] = u["country"].isin(s["treated"]).astype(int)
    u["year"] = u["created"].dt.year
    u["less_exp"] = (u["year"] >= s["less_experienced_from_year"]).astype(int)
    return u[["key", "login", "country", "treated", "year", "less_exp"]].reset_index(drop=True)


def build(users, tab, s):
    days = s["pre_days"] + s["post_days"]
    idx = pd.MultiIndex.from_product([users["key"], days], names=["key", "day"])
    counts = pd.DataFrame.from_dict(tab, orient="index", columns=MEASURES) if tab else pd.DataFrame(columns=MEASURES)
    if len(counts):
        counts.index = pd.MultiIndex.from_tuples(counts.index, names=["key", "day"])
    p = counts.reindex(idx, fill_value=0).reset_index()           # every user has all 8 days; no event = 0
    p[MEASURES] = p[MEASURES].astype(int)
    tot = p.groupby("key")["ev15"].sum()
    if s["inclusion"] == "any15":
        keep = tot[tot > 0].index
    elif s["inclusion"] == "output":
        o = p.groupby("key")["out_b1"].sum(); keep = o[o > 0].index
    elif s["inclusion"] == "all":
        keep = tot.index
    else:
        raise SystemExit("inclusion must be any15, output or all")
    if s["trim_top"] == "drop_p99":
        cut = tot.loc[keep].quantile(0.99); keep = tot.loc[keep][tot.loc[keep] <= cut].index
    elif s["trim_top"] != "none":
        raise SystemExit("trim_top must be none or drop_p99")
    p = p[p["key"].isin(set(keep))].merge(users, on="key", how="left", validate="many_to_one")
    p["post"] = p["day"].isin(s["post_days"]).astype(int)
    p["D"] = p["treated"] * p["post"]
    order = {d: i for i, d in enumerate(days)}
    if s["trend_index"] == "sequential":
        p["t"] = p["day"].map(order) + 1
    elif s["trend_index"] == "calendar":
        p["t"] = (pd.to_datetime(p["day"]) - pd.Timestamp(days[0])).dt.days
    else:
        raise SystemExit("trend_index must be sequential or calendar")
    p["dow"] = pd.to_datetime(p["day"]).dt.dayofweek
    for name, col in [("y_output", OUTCOME_COL[s["outcome"]]), ("y_shen", "out_shen"), ("y_ht", "out_ht"),
                      ("y_issue_closed", "issue_closed")]:
        p[name] = (p[col] > 0).astype(int)                       # 1 if any such action on the user-day (page 8)
    return p.sort_values(["key", "day"]).reset_index(drop=True)
