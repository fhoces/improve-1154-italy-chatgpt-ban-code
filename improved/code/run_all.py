"""One command: python3 code/run_all.py <inputs folder> [--settings file] [--out folder] [--location-map file]
The inputs folder holds archive/ (GitHub Archive hourly files) and users.csv (the authors' GraphQL user scrape)."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import events, panel, estimate

OUTCOMES = [("y_output", "(1) Output"), ("y_shen", "(2) Output (Shen, 2023)"), ("y_ht", "(3) Output (Holub & Thies, 2023)"),
            ("y_issue_closed", "(4) Issue closed")]
SAMPLES = [("Overall", None), ("Less experienced", 1), ("Experienced", 0)]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("inputs"); a.add_argument("--settings", default=os.path.join(os.path.dirname(__file__), "settings.json"))
    a.add_argument("--out", default="out"); a.add_argument("--location-map", default=None)
    a.add_argument("--allow-missing-hours", action="store_true")
    o = a.parse_args()
    s = json.load(open(o.settings))
    users_path, arch = os.path.join(o.inputs, "users.csv"), os.path.join(o.inputs, "archive")
    for f in (users_path, arch):
        if not os.path.exists(f):
            sys.exit(f"STOP: input missing: {f}")
    users = panel.load_users(users_path, s, o.location_map)
    days = s["pre_days"] + s["post_days"]
    tab, missing = events.count(arch, set(users["key"]), days, s["day_clock"], s["login_case"])
    if missing and not o.allow_missing_hours:
        sys.exit(f"STOP: {len(missing)} hourly archive files missing, first {missing[0]}")
    p = panel.build(users, tab, s)
    os.makedirs(o.out, exist_ok=True)
    p.drop(columns=["login"]).to_csv(os.path.join(o.out, "panel.csv.gz"), index=False)
    lines = ["sample\toutcome\tb\tse\tN\tusers\tdep_mean"]
    for sname, flag in SAMPLES:
        q = p if flag is None else p[p["less_exp"] == flag]
        for y, lab in OUTCOMES:
            r = estimate.did(q, y, s)
            lines.append(f"{sname}\t{lab}\t{r['b']:.6f}\t{r['se']:.6f}\t{r['N']}\t{r['users']}\t{r['mean']:.6f}")
    open(os.path.join(o.out, "table1_panelA.tsv"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"missing hour files: {len(missing)}")


if __name__ == "__main__":
    main()
