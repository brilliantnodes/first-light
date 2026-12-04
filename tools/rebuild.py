#!/usr/bin/env python3
"""First Light history rebuild: what GenLayer's public Clarke dashboard saw, hour by hour, since epoch 0 began.

GenLayer's dashboard answers queries for past moments, so per-node telemetry (blocks behind, log lines in 5 min,
version) can be read back for every hour since 26 Nov 2026 13:00 UTC. Writes:
  docs/data/history/telemetry-hourly.csv  (hour, node, blocks_behind, log_lines_5m, version)
  docs/data/history/network-5min.csv      (time, series, value) for "Nodes online" and "Blocks behind"
Re-running extends the files; existing hours are kept.
"""
import csv
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "data", "history")
TEL = os.path.join(ROOT, "telemetry-hourly.csv")
NET = os.path.join(ROOT, "network-5min.csv")
START = datetime.datetime(2026, 11, 26, 13, 0, tzinfo=datetime.timezone.utc)


def done_hours():
    if not os.path.exists(TEL):
        return set()
    with open(TEL, newline="") as f:
        return {r["hour"] for r in csv.DictReader(f)}


def main():
    os.makedirs(ROOT, exist_ok=True)
    panels, problems = C.dashboard_panels()
    if problems:
        print("dashboard layout changed for panels", problems)
        return 2
    now = C.utcnow()
    have = done_hours()
    new = not os.path.exists(TEL)
    t = START
    added = 0
    with open(TEL, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["hour", "node", "blocks_behind", "log_lines_5m", "version"])
        while t <= now - datetime.timedelta(minutes=5):
            key = C.iso(t)
            if key not in have:
                tel, kinds, _ = C.telemetry(panels, int(t.timestamp() * 1000))
                if tel:
                    for node in sorted(tel):
                        d = tel[node]
                        w.writerow([key, node, d.get("blocks_behind", ""), d.get("log_lines_5m", ""), d.get("version", "")])
                else:
                    w.writerow([key, "", "", "", ""])  # hour checked, nothing seen
                f.flush()
                added += 1
                time.sleep(0.7)
            t += datetime.timedelta(hours=1)
    # network series at 5-minute resolution, rewritten in full each run
    rows = []
    to_ms = int(now.timestamp() * 1000)
    span = to_ms - int(START.timestamp() * 1000)
    for pid in (C.P_NODES_ONLINE, C.P_BLOCKS_BEHIND):
        legend = {t_.get("refId"): t_.get("legendFormat") or t_.get("refId") for t_ in panels[pid].get("targets", [])}
        fr = C.panel_query(pid, to_ms, span_ms=span, interval_ms=300000, max_points=5000)
        for ref, frames in fr.items():
            for lab, pts in C.frame_series(frames):
                name = "%s: %s" % (panels[pid]["title"], legend.get(ref, ref))
                rows.extend((C.iso(datetime.datetime.fromtimestamp(tm / 1000, datetime.timezone.utc)), name, v)
                            for tm, v in pts if v is not None)
    with open(NET + ".tmp", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "series", "value"])
        w.writerows(sorted(rows))
    os.replace(NET + ".tmp", NET)
    print("hours added:", added, "network rows:", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
