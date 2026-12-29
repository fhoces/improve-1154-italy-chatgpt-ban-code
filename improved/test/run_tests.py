"""Tests of the code on made-up files, planted errors that must fail, and the reader on one real archive hour.
  python3 test/run_tests.py <scratch folder> [--full] [--real <one GitHub Archive hour file>]
Writes a line per check to stdout; out/checks.txt is this output."""
import argparse, gzip, json, os, shutil, subprocess, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.join(os.path.dirname(HERE), "code")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(ok); print(f"{'PASSED' if ok else 'FAILED'}\t{name}\t{detail}")
    return ok


def gen(folder, scale, effect=0.02, seed=1):
    if not os.path.exists(os.path.join(folder, "truth.csv")):
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), folder, "--scale", str(scale),
                        "--effect", str(effect), "--seed", str(seed)], check=True, stdout=subprocess.DEVNULL)


def run(code, data, out, settings=None):
    cmd = [sys.executable, "-I", os.path.join(code, "run_all.py"), data, "--out", out]
    if settings:
        cmd += ["--settings", settings]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        return None, None
    return pd.read_csv(os.path.join(out, "panel.csv.gz")), pd.read_csv(os.path.join(out, "table1_panelA.tsv"), sep="\t")


def panel_checks(p, truth, label, quiet=False):
    """The panel against the generator's record. Returns True when every check holds."""
    if p is None:
        return False if quiet else check(f"{label}: run", False, "the run stopped")
    t = truth.copy(); t["y_true"] = (t["out_count"] > 0).astype(int)
    m = p.merge(t, on=["key", "day"], how="outer", indicator=True, suffixes=("", "_t"))
    oks = [("same user-days", (m["_merge"] == "both").all(), f"panel {len(p)}, record {len(t)}, both {(m['_merge'] == 'both').sum()}"),
           ("N = users x 8", len(p) == 8 * p["key"].nunique(), f"{len(p)} = 8 x {p['key'].nunique()}"),
           ("output indicator", (m["y_output"] == m["y_true"]).all(), f"{int((m['y_output'] != m['y_true']).sum())} of {len(m)} differ"),
           ("treated and experience", (m["treated"] == m["treated_t"]).all() and (m["less_exp"] == m["less_exp_t"]).all(),
            f"{int((m['treated'] != m['treated_t']).sum() + (m['less_exp'] != m['less_exp_t']).sum())} differ")]
    if quiet:
        return all(o for _, o, _ in oks)
    return all([check(f"{label}: {n}", bool(o), d) for n, o, d in oks])


def dummy_ols(p, y, effects):
    """Reference: ordinary least squares with explicit dummies, errors clustered by user (statsmodels)."""
    import statsmodels.formula.api as smf
    q = p.copy(); q["treated_t"] = q["treated"] * q["t"]
    f = f"{y} ~ D + treated_t + C(key) + C(day)" if effects == "eq1" else f"{y} ~ D + t + treated_t + C(key) + C(dow)"
    r = smf.ols(f, q).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(q["key"])[0]})
    return r.params["D"], r.bse["D"]


def estimator_checks(code, p, label, quiet=False):
    sys.path.insert(0, code)
    for m in ("estimate",):
        sys.modules.pop(m, None)
    import estimate
    sys.path.pop(0)
    q = p[p["less_exp"] == 1]
    ok_all = True
    for eff in ("eq1", "notes"):
        s = {"effects": eff, "small_sample": "areg"}
        r = estimate.did(q, "y_output", s); b, se = dummy_ols(q, "y_output", eff)
        ok = abs(r["b"] - b) < 1e-8 and abs(r["se"] / se - 1) < 1e-8
        ok_all &= ok
        if not quiet:
            check(f"{label}: estimator {eff} against dummies", ok, f"b {r['b']:.10f} vs {b:.10f}; se {r['se']:.10f} vs {se:.10f}")
    if not quiet:
        s = {"effects": "eq1", "small_sample": "reghdfe"}
        r2 = estimate.did(q, "y_output", s); r1 = estimate.did(q, "y_output", {"effects": "eq1", "small_sample": "areg"})
        n, G = r2["N"], r2["users"]; ratio = np.sqrt((n - (2 + 7 + G)) / (n - (2 + 7 + 1)))
        check(f"{label}: reghdfe factor", abs(r2["se"] / r1["se"] - ratio) < 1e-12, f"se ratio {r2['se'] / r1['se']:.10f} vs {ratio:.10f}")
    return ok_all


PLANTS = {
    "P1 issues of any action": ("events.py", 'c["out_ht"] = 1\n        if a == "closed":\n            c["out_b1"] = c["issue_closed"] = 1',
                                'c["out_ht"] = 1\n        if True:\n            c["out_b1"] = c["issue_closed"] = 1'),
    "P2 pull requests of any action": ("events.py", 'c["out_shen"] = c["out_ht"] = 1\n        if a == "closed":',
                                       'c["out_shen"] = c["out_ht"] = 1\n        if True:'),
    "P3 pushes not commits": ("events.py", 'return int(p.get("size") or 0)', "return 1"),
    "P4 2017 among experienced": ("panel.py", '(u["year"] >= s["less_experienced_from_year"])', '(u["year"] > s["less_experienced_from_year"])'),
    "P5 zero days dropped": ("panel.py", "p = counts.reindex(idx, fill_value=0).reset_index()", "p = counts.reset_index()"),
    "P6 user from repository owner": ("events.py", 'login = e["actor"]["login"]', 'login = e["repo"]["name"].split("/")[0]'),
    "P7 no user effects": ("estimate.py", 'fe = [p["key"], p["day"]]', 'fe = [p["day"]]'),
    "P8 weekend and Friday in": ("settings.json", '"pre_days": ["2023-03-27", "2023-03-28", "2023-03-29", "2023-03-30"]',
                                 '"pre_days": ["2023-03-27", "2023-03-28", "2023-03-29", "2023-03-30", "2023-03-31", "2023-04-01", "2023-04-02"]'),
}


def planted(scratch, data, truth):
    for name, (f, old, new) in PLANTS.items():
        c = os.path.join(scratch, "plant"); shutil.rmtree(c, ignore_errors=True); shutil.copytree(CODE, c)
        src = open(os.path.join(c, f)).read()
        if src.count(old) != 1:
            check(f"planted {name}", False, "the text to change was not found once"); continue
        open(os.path.join(c, f), "w").write(src.replace(old, new))
        p, _ = run(c, data, os.path.join(scratch, "plant-out"), os.path.join(c, "settings.json"))
        caught = not panel_checks(p, truth, name, quiet=True) or (p is not None and not estimator_checks(c, p, name, quiet=True))
        check(f"planted {name} is caught", caught, "the checks fail on it" if caught else "NOT caught")


def real_hour(path):
    sys.path.insert(0, CODE); import events; sys.path.pop(0)
    logins, n_push, n_size, pr_actions, n_merged, plain = set(), 0, 0, {}, 0, {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line); a = e["actor"]["login"].lower(); logins.add(a); t = e["type"]; p = e["payload"]
            v = 0
            if t == "PushEvent":
                n_push += 1; n_size += "size" in p; v = p.get("size", 0)
            elif t == "PullRequestEvent":
                pr_actions[p["action"]] = pr_actions.get(p["action"], 0) + 1; n_merged += "merged" in p["pull_request"]
                v = int(p["action"] == "closed")
            elif t == "IssuesEvent":
                v = int(p["action"] == "closed")
            elif t == "ReleaseEvent":
                v = 1
            plain[a] = plain.get(a, 0) + v
    folder = os.path.dirname(path); day = os.path.basename(path)[:10]
    tab, missing = events.count(folder, logins, [day], "utc", "lower")
    mine = {k: v["out_b1"] for (k, d), v in tab.items()}
    diff = sum(1 for a in logins if mine.get(a, 0) != plain.get(a, 0))
    check("real hour: every PushEvent has payload.size", n_size == n_push, f"{n_size} of {n_push}")
    check("real hour: every PullRequestEvent has pull_request.merged", n_merged == sum(pr_actions.values()), f"{n_merged}; actions {pr_actions}")
    check("real hour: reader against a plain count, output by actor", diff == 0,
          f"{len(logins)} actors, {diff} differ; output total {sum(mine.values())} vs {sum(plain.values())}; "
          f"actors with output {sum(1 for v in mine.values() if v > 0)}")


def main():
    a = argparse.ArgumentParser(); a.add_argument("scratch"); a.add_argument("--full", action="store_true"); a.add_argument("--real")
    o = a.parse_args(); os.makedirs(o.scratch, exist_ok=True)
    data = os.path.join(o.scratch, "fake002"); gen(data, 0.02)
    truth = pd.read_csv(os.path.join(data, "truth.csv"))
    p, tab = run(CODE, data, os.path.join(o.scratch, "out002"))
    panel_checks(p, truth, "made-up 2%")
    estimator_checks(CODE, p, "made-up 2%")
    sw = json.load(open(os.path.join(CODE, "settings.json")))
    for k, v in [("day_clock", "rome"), ("outcome", "productive5"), ("outcome", "productive7"), ("inclusion", "all"),
                 ("inclusion", "output"), ("trim_top", "drop_p99"), ("effects", "notes"), ("trend_index", "calendar"),
                 ("small_sample", "areg"), ("exclude_bots", True), ("login_case", "exact")]:
        s2 = dict(sw, **{k: v}); f = os.path.join(o.scratch, "s2.json"); json.dump(s2, open(f, "w"))
        q, t2 = run(CODE, data, os.path.join(o.scratch, "out-switch"), f)
        ok = t2 is not None
        r = t2[(t2["sample"] == "Less experienced") & (t2["outcome"] == "(1) Output")].iloc[0] if ok else None
        check(f"switch {k}={v} runs", ok, f"less experienced (1): b {r['b']:.4f}, N {r['N']}" if ok else "stopped")
    planted(o.scratch, data, truth)
    if o.full:
        big = os.path.join(o.scratch, "fake100"); gen(big, 1.0, effect=0.02, seed=7)
        p, tab = run(CODE, big, os.path.join(o.scratch, "out100"))
        r = tab.set_index(["sample", "outcome"])
        L, O, E = r.loc[("Less experienced", "(1) Output")], r.loc[("Overall", "(1) Output")], r.loc[("Experienced", "(1) Output")]
        check("full size: N less experienced = 149,680", L["N"] == 149680, f"{int(L['N'])}")
        check("full size: N overall = 290,864", O["N"] == 290864, f"{int(O['N'])}")
        check("full size: N experienced = 141,184", E["N"] == 141184, f"{int(E['N'])}")
        check("full size: planted 0.02 inside the 95% interval (less experienced)", abs(L["b"] - 0.02) < 1.96 * L["se"],
              f"b {L['b']:.4f}, se {L['se']:.4f}, mean {L['dep_mean']:.4f}")
        check("full size: no effect planted, 0 inside the 95% interval (experienced)", abs(E["b"]) < 1.96 * E["se"],
              f"b {E['b']:.4f}, se {E['se']:.4f}")
        panel_checks(p, pd.read_csv(os.path.join(big, "truth.csv")), "made-up full size")
    if o.real:
        real_hour(o.real)
    print(f"{sum(RESULTS)} of {len(RESULTS)} checks passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
