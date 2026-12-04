#!/usr/bin/env python3
"""First Light analysis: turns the snapshots and the rebuilt history into docs/data/report.json.

Only aggregate figures go into the report. No validator is named except our own node (Brilliant Nodes),
used as the worked example.
"""
import collections
import csv
import datetime
import glob
import gzip
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "data")
OURS = "0xba10fc68b3402d85bdcb7fe0d05e250ddd94673f"
FINDING_NAMES = {"stake_below_minimum": "Stake below 42,000 GEN", "identity_incomplete": "Profile incomplete",
                 "not_linked": "Not linked to portal", "source_unavailable": "Monitoring delayed"}


def parse(ts):
    return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def load_snapshots():
    snaps = []
    for p in sorted(glob.glob(os.path.join(DATA, "snapshots", "*", "*.json.gz"))):
        try:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                snaps.append(json.load(f))
        except Exception:
            pass
    return snaps


def load_history():
    hours = collections.OrderedDict()
    with open(os.path.join(DATA, "history", "telemetry-hourly.csv"), newline="") as f:
        for r in csv.DictReader(f):
            h = hours.setdefault(r["hour"], {})
            if r["node"]:
                h[r["node"]] = r
    return hours


def load_network():
    out = collections.defaultdict(list)
    with open(os.path.join(DATA, "history", "network-5min.csv"), newline="") as f:
        for r in csv.DictReader(f):
            out[r["series"]].append((r["time"], float(r["value"])))
    return out


def main():
    snaps = load_snapshots()
    if not snaps:
        print("no snapshots")
        return 1
    last = snaps[-1]
    for s in reversed(snaps):  # latest snapshot with a complete Clarke read
        if s.get("roster", {}).get("clarke") and s.get("dashboard", {}).get("telemetry") is not None:
            last = s
            break
    clarke = last["roster"]["clarke"]
    brad = last["roster"].get("bradbury3", [])
    tel = last["dashboard"].get("telemetry", {})
    joins = {j["node"]: j for j in last["dashboard"].get("joins", [])}
    hist = load_history()
    net = load_network()
    report = {"generated_at": C.iso(C.utcnow()), "read_at": last["read_at"], "snapshots": len(snaps),
              "epoch0_start": C.iso(C.EPOCH0_START), "epoch1_earliest": C.iso(C.EPOCH1_EARLIEST)}

    # 1. Headline and lights
    lights = collections.Counter(r["light"] for r in clarke)
    report["clarke"] = {"validators": len(clarke), "lights": dict(lights),
                        "findings": dict(collections.Counter(f for r in clarke for f in r["findings"])),
                        "seen_by_dashboard": sum(1 for r in clarke if r["node"] in tel),
                        "linked": sum(1 for r in clarke if r["linked"]),
                        "stake_ok": sum(1 for r in clarke if r["self_stake_below_min"] is None),
                        "active": last["dashboard"].get("validator_set", {}).get("Active"),
                        "nodes_online": last["dashboard"].get("nodes_online", {})}
    report["bradbury3"] = {"validators": len(brad), "lights": dict(collections.Counter(r["light"] for r in brad)),
                           "labels": dict(collections.Counter(r["label"] for r in brad)),
                           "findings": dict(collections.Counter(f for r in brad for f in r["findings"]))}
    report["telemetry_only_nodes"] = len(set(tel) - {r["node"] for r in clarke})

    # 2. Readiness funnel (each step keeps only validators that passed every earlier step)
    steps = [("Joined Clarke", lambda r: True),
             ("Self-stake at least 42,000 GEN", lambda r: r["self_stake_below_min"] is None),
             ("Profile complete (logo, description)", lambda r: "identity_incomplete" not in r["findings"]),
             ("Linked to a portal account", lambda r: r["linked"]),
             ("Metrics reach GenLayer", lambda r: tel.get(r["node"], {}).get("blocks_behind") not in (None, "")),
             ("Logs reach GenLayer", lambda r: (tel.get(r["node"], {}).get("log_lines_5m") or 0) > 0),
             ("Synced (at most 5 blocks behind)", lambda r: tel.get(r["node"], {}).get("blocks_behind") not in (None, "") and float(tel[r["node"]]["blocks_behind"]) <= 5),
             ("Green on the portal", lambda r: r["light"] == "green")]
    pool = list(clarke)
    funnel = []
    for name, test in steps:
        pool = [r for r in pool if test(r)]
        funnel.append({"step": name, "count": len(pool)})
    report["funnel"] = funnel

    # 3. Combinations of findings (UpSet)
    combos = collections.Counter(tuple(sorted(r["findings"])) for r in clarke)
    report["finding_combinations"] = [{"findings": [FINDING_NAMES.get(f, f) for f in k], "count": v}
                                      for k, v in combos.most_common()]

    # 4. Self-stake bands
    bands = collections.Counter()
    for r in clarke:
        s = r["self_stake_below_min"]
        if s is None:
            bands["42,000 GEN or more"] += 1
        elif s < 0:
            bands["below 42,000 (amount not stated)"] += 1
        elif s < 100:
            bands["under 100 GEN"] += 1
        elif s < 1000:
            bands["100 to 999 GEN"] += 1
        else:
            bands["1,000 to 41,999 GEN"] += 1
    report["stake_bands"] = dict(bands)

    # 5. Hour by hour since epoch 0 began
    roster_nodes = {r["node"] for r in clarke}
    timeline = []
    for hour, nodes in hist.items():
        t_ms = parse(hour).timestamp() * 1000
        joined = sum(1 for j in joins.values() if j["joined_ms"] and j["joined_ms"] <= t_ms)
        joined_seen = sum(1 for n in nodes if n in roster_nodes)
        metrics = sum(1 for n, r in nodes.items() if r["blocks_behind"] != "")
        logs = sum(1 for n, r in nodes.items() if r["log_lines_5m"] not in ("", "0", "0.0"))
        timeline.append({"t": hour, "joined": joined, "seen": len(nodes), "seen_joined": joined_seen,
                         "metrics": metrics, "logs": logs})
    report["timeline"] = timeline

    # 6. Time to first signal (join -> first hour GenLayer's dashboard saw metrics or logs)
    first_seen = {}
    for hour, nodes in hist.items():
        for n in nodes:
            first_seen.setdefault(n, hour)
    waits, never, cohorts = [], 0, collections.defaultdict(list)
    for n, j in joins.items():
        if not j.get("joined_ms"):
            continue
        jt = datetime.datetime.fromtimestamp(j["joined_ms"] / 1000, datetime.timezone.utc)
        day = jt.strftime("%Y-%m-%d")
        if n in first_seen:
            w = max(0.0, (parse(first_seen[n]) - jt).total_seconds() / 3600.0)
            waits.append(w)
            cohorts[day].append(w)
        else:
            never += 1
            cohorts[day].append(None)
    report["time_to_signal"] = {
        "seen": len(waits), "never_seen": never,
        "median_hours": round(statistics.median(waits), 1) if waits else None,
        "within_1h": sum(1 for w in waits if w <= 1), "within_24h": sum(1 for w in waits if w <= 24),
        "over_24h": sum(1 for w in waits if w > 24),
        "waits_hours": sorted(round(w, 1) for w in waits),
        "cohorts": [{"day": d, "joined": len(v), "seen": sum(1 for x in v if x is not None)} for d, v in sorted(cohorts.items())]}

    # 7. Network series (GenLayer's own "Nodes online" and "Blocks behind" panels), hourly samples
    series = {}
    for name, pts in net.items():
        series[name] = [p for p in pts if p[0].endswith(":00:00Z")]
    report["network_series"] = series

    # 8. Our node as the worked example
    o = next((r for r in clarke if r["node"] == OURS), None)
    oj = joins.get(OURS)
    report["worked_example"] = {
        "joined": C.iso(datetime.datetime.fromtimestamp(oj["joined_ms"] / 1000, datetime.timezone.utc)) if oj else None,
        "first_seen": first_seen.get(OURS), "light": o and o["light"], "findings": o and o["findings"],
        "telemetry": tel.get(OURS)}

    # 9. Snapshot series (lights over time, from our own 30-minute snapshots)
    report["snapshot_series"] = [{"t": s["read_at"], "validators": len(s["roster"].get("clarke", [])),
                                  "lights": dict(collections.Counter(r["light"] for r in s["roster"].get("clarke", []))),
                                  "seen": len(s.get("dashboard", {}).get("telemetry", {}) or {})}
                                 for s in snaps if s.get("roster", {}).get("clarke")]

    # 10. Anonymous per-validator points for the plate (no addresses, no names; our node flagged)
    plate = []
    for r in clarke:
        j = joins.get(r["node"], {})
        t = tel.get(r["node"], {})
        plate.append({"j": j.get("joined_ms"), "s": first_seen.get(r["node"]), "l": r["light"],
                      "m": t.get("blocks_behind") not in (None, ""), "g": (t.get("log_lines_5m") or 0) > 0,
                      "k": r["self_stake_below_min"] is None, "o": r["node"] == OURS})
    plate.sort(key=lambda x: (x["j"] or 0))
    report["plate"] = plate
    grey = [r for r in clarke if r["findings"] == ["source_unavailable"]]
    red = [r for r in clarke if "stake_below_minimum" in r["findings"]]
    report["same_light"] = {
        "grey_only": len(grey),
        "grey_metrics": sum(1 for r in grey if tel.get(r["node"], {}).get("blocks_behind") not in (None, "")),
        "grey_logs": sum(1 for r in grey if (tel.get(r["node"], {}).get("log_lines_5m") or 0) > 0),
        "grey_nothing": sum(1 for r in grey if r["node"] not in tel),
        "red": len(red), "red_sending": sum(1 for r in red if r["node"] in tel)}

    with open(os.path.join(DATA, "report.json.tmp"), "w") as f:
        json.dump(report, f, separators=(",", ":"))
    os.replace(os.path.join(DATA, "report.json.tmp"), os.path.join(DATA, "report.json"))
    print(json.dumps({k: report[k] for k in ("read_at", "clarke", "funnel", "stake_bands", "time_to_signal", "worked_example", "telemetry_only_nodes")}, indent=1)[:4000])
    print("combos", report["finding_combinations"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
