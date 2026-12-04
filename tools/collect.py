#!/usr/bin/env python3
"""First Light collector: one read-only snapshot of GenLayer's public validator data.

Writes docs/data/snapshots/<day>/<HHMMSS>Z.json.gz, docs/data/latest.json and appends docs/data/timeline.csv.
"""
import csv
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "data")
TIMELINE_FIELDS = ["read_at", "network", "rows", "green", "yellow", "red", "gray", "other",
                   "f_stake_below_minimum", "f_identity_incomplete", "f_not_linked", "f_source_unavailable",
                   "f_other", "linked", "stake_ok", "seen_by_dashboard", "active", "quarantined", "joined_onchain"]


def trim_row(r):
    h = r.get("health") or {}
    findings = [f for f in (h.get("findings") or []) if isinstance(f, dict)]
    return {
        "node": (r.get("node") or "").lower(), "name": r.get("name"), "moniker": r.get("moniker"),
        "status": r.get("status"), "linked": r.get("linked"), "has_description": r.get("has_description"),
        "has_logo": bool(r.get("logo_uri")), "operator_is_active": r.get("operator_is_active"),
        "activation_pending": r.get("activation_pending"), "activation_epoch": r.get("activation_epoch"),
        "activation_at": r.get("activation_at"), "pending_stake": r.get("pending_stake"),
        "owner": r.get("owner"), "operator": r.get("operator"),
        "light": h.get("color"), "label": h.get("label"),
        "findings": [f.get("type") for f in findings],
        "self_stake_below_min": C.self_stake_below_min(findings),
    }


def counts(network, rows, seen_nodes, vset):
    c = {k: 0 for k in TIMELINE_FIELDS if k not in ("read_at", "network")}
    c["rows"] = len(rows)
    for r in rows:
        light = r["light"] if r["light"] in ("green", "yellow", "red", "gray") else "other"
        c[light] += 1
        for f in r["findings"]:
            key = "f_" + f if ("f_" + f) in c else "f_other"
            c[key] += 1
        c["linked"] += 1 if r["linked"] else 0
        c["stake_ok"] += 1 if r["self_stake_below_min"] is None else 0
        if network == "clarke" and r["node"] in seen_nodes:
            c["seen_by_dashboard"] += 1
    if network == "clarke":
        c["active"], c["quarantined"], c["joined_onchain"] = vset.get("Active"), vset.get("Quarantined"), vset.get("Joined")
    else:
        c["seen_by_dashboard"] = c["active"] = c["quarantined"] = c["joined_onchain"] = ""
    return c


def main():
    now = C.utcnow()
    now_ms = int(now.timestamp() * 1000)
    snap = {"schema": 1, "read_at": C.iso(now), "errors": [], "roster": {}, "dashboard": {}}
    for n in C.NETWORKS:
        try:
            snap["roster"][n] = [trim_row(r) for r in C.roster_rows(C.http_json(C.ROSTER_URL.format(n)))]
        except Exception as e:
            snap["errors"].append("roster %s: %s" % (n, e))
    vset = {}
    seen = set()
    try:
        panels, problems = C.dashboard_panels()
        if problems:
            snap["errors"].append("dashboard layout changed for panels %s" % problems)
        tel, kinds, _ = C.telemetry(panels, now_ms)
        snap["dashboard"]["telemetry"] = tel
        snap["dashboard"]["telemetry_kinds"] = kinds
        seen = set(tel)
        table = C.frame_table(C.panel_query(C.P_VALIDATORS, now_ms).get("A", []))
        snap["dashboard"]["validators_table"] = [
            {k: row.get(k) for k in ("node", "health_txt", "issues", "identity", "linked_txt", "status", "joined", "network")}
            for row in table]
        fr = C.panel_query(C.P_JOINS, now_ms)
        snap["dashboard"]["joins"] = [{"node": (j.get("node") or "").lower(), "joined_ms": j.get("joined_ms"),
                                       "stake_at_join": j.get("stake_gen")} for j in C.frame_table(fr.get("J", []))]
        for row in C.frame_table(sum(C.panel_query(C.P_VALIDATOR_SET, now_ms).values(), [])):
            vset.update({k: v for k, v in row.items() if k in ("Active", "Quarantined", "Joined")})
        snap["dashboard"]["validator_set"] = vset
        issues = {}
        for row in C.frame_table(sum(C.panel_query(C.P_OPEN_ISSUES, now_ms).values(), [])):
            issues.update(row)
        snap["dashboard"]["open_issues"] = issues
        epoch = {}
        for ref, frames in C.panel_query(C.P_EPOCH, now_ms).items():
            rows = C.frame_table(frames)
            if rows:
                epoch[ref] = rows[-1]
        snap["dashboard"]["epoch"] = epoch
        online = {}
        p5_types = C.ref_types(panels[C.P_NODES_ONLINE])
        p5_legend = {t.get("refId"): t.get("legendFormat") or t.get("refId") for t in panels[C.P_NODES_ONLINE].get("targets", [])}
        for ref, frames in C.panel_query(C.P_NODES_ONLINE, now_ms, span_ms=900000).items():
            for lab, pts in C.frame_series(frames):
                vals = [v for _, v in pts if v is not None]
                if vals:
                    online[p5_legend.get(ref, ref)] = vals[-1]
        snap["dashboard"]["nodes_online"] = online
        snap["dashboard"]["nodes_online_sources"] = p5_types
    except Exception as e:
        snap["errors"].append("dashboard: %s" % e)

    day = now.strftime("%Y-%m-%d")
    d = os.path.join(ROOT, "snapshots", day)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, now.strftime("%H%M%SZ") + ".json.gz")
    with gzip.open(path + ".tmp", "wt", encoding="utf-8") as f:
        json.dump(snap, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    with open(os.path.join(ROOT, "latest.json.tmp"), "w", encoding="utf-8") as f:
        json.dump(snap, f, separators=(",", ":"))
    os.replace(os.path.join(ROOT, "latest.json.tmp"), os.path.join(ROOT, "latest.json"))

    tl = os.path.join(ROOT, "timeline.csv")
    new = not os.path.exists(tl)
    with open(tl, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TIMELINE_FIELDS)
        if new:
            w.writeheader()
        for n, rows in snap["roster"].items():
            row = {"read_at": snap["read_at"], "network": n}
            row.update(counts(n, rows, seen, vset))
            w.writerow(row)
    print("snapshot", path, "errors:", snap["errors"] or "none")
    return 1 if snap["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
