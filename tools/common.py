"""Shared helpers for First Light: read-only access to GenLayer's public validator data.

Sources (public, undocumented, may change):
  * Portal roster: https://portal-admin.genlayer.foundation/api/v1/validators/wallets/grafana/?network=<name>
  * GenLayer's public Clarke Grafana dashboard (public-dashboard API, token below).
Series are identified by their data source and labels, never by their order.
"""
import datetime
import json
import re
import time
import urllib.request

ROSTER_URL = "https://portal-admin.genlayer.foundation/api/v1/validators/wallets/grafana/?network={}"
NETWORKS = ("clarke", "bradbury3")
DASH_TOKEN = "8ce16ef9604c446d8f78714dae6def95"
GF = "https://genlayerfoundation.grafana.net/api/public/dashboards/" + DASH_TOKEN
UA = "first-light/0.1 (+https://github.com/brilliantnodes/first-light)"
EPOCH0_START = datetime.datetime(2026, 11, 26, 13, 5, tzinfo=datetime.timezone.utc)
EPOCH1_EARLIEST = datetime.datetime(2026, 12, 10, 13, 5, tzinfo=datetime.timezone.utc)
MIN_SELF_STAKE = 42000

# Dashboard panels used (titles are checked at run time; a changed layout is reported, not guessed).
P_VALIDATOR_SET, P_OPEN_ISSUES, P_NODES_ONLINE, P_EPOCH, P_VALIDATORS, P_BLOCKS_BEHIND, P_JOINS = 1, 4, 5, 6, 24, 26, 31
EXPECTED_TITLES = {1: "Validator set", 4: "Open issues", 5: "Nodes online", 6: "Epoch", 24: "Validators",
                   26: "Blocks behind", 31: "Latest joins"}


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def http_json(url, body=None, timeout=45, tries=3):
    err = None
    for i in range(tries):
        try:
            data = None if body is None else json.dumps(body).encode()
            req = urllib.request.Request(url, data=data, headers={
                "Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # network blips: retry politely
            err = e
            time.sleep(3 * (i + 1))
    raise err


def roster_rows(body):
    if isinstance(body, list):
        rows = body
    elif isinstance(body, dict) and isinstance(body.get("results"), list):
        rows = body["results"]
    else:
        raise ValueError("roster format not recognised")
    if rows and not all(isinstance(r, dict) and "node" in r for r in rows):
        raise ValueError("roster rows not recognised")
    return rows


def dashboard_panels():
    dash = http_json(GF)
    out = {}

    def walk(ps):
        for p in ps:
            out[p["id"]] = p
            walk(p.get("panels", []))
    walk(dash["dashboard"]["panels"])
    problems = [pid for pid, t in EXPECTED_TITLES.items() if out.get(pid, {}).get("title") != t]
    return out, problems


def panel_query(pid, to_ms, span_ms=300000, interval_ms=60000, max_points=500):
    body = {"intervalMs": interval_ms, "maxDataPoints": max_points,
            "timeRange": {"from": str(int(to_ms - span_ms)), "to": str(int(to_ms)), "timezone": "utc"}}
    res = http_json(GF + "/panels/%d/query" % pid, body)
    return {ref: r.get("frames", []) for ref, r in (res.get("results") or {}).items()}


def frame_table(frames):
    rows = []
    for f in frames:
        names = [x.get("name") for x in f.get("schema", {}).get("fields", [])]
        vals = f.get("data", {}).get("values", [])
        if vals:
            rows.extend(dict(zip(names, row)) for row in zip(*vals))
    return rows


def frame_series(frames):
    """Time series frames -> list of (labels, [(t_ms, value)])."""
    out = []
    for f in frames:
        fields = f.get("schema", {}).get("fields", [])
        vals = f.get("data", {}).get("values", [])
        if len(fields) < 2 or len(vals) < 2:
            continue
        out.append((fields[1].get("labels") or {}, [(t, v) for t, v in zip(vals[0], vals[1])]))
    return out


def ref_types(panel):
    return {t.get("refId"): (t.get("datasource") or {}).get("type") for t in panel.get("targets", [])}


def telemetry(panels, to_ms):
    """Per-node telemetry as GenLayer's dashboard saw it at to_ms: blocks behind, log lines in 5 min, version."""
    types = ref_types(panels[P_VALIDATORS])
    fr = panel_query(P_VALIDATORS, to_ms)
    tel = {}
    kinds_seen = set()
    for ref, typ in types.items():
        if typ not in ("prometheus", "loki"):
            continue
        series = frame_series(fr.get(ref, []))
        per_node = {}
        for lab, pts in series:
            node = (lab.get("node") or lab.get("instance") or "").lower()
            vals = [v for _, v in pts if v is not None]
            if node and vals:
                per_node[node] = (vals[-1], lab)
        if not per_node:
            continue
        if typ == "loki":
            kind = "log_lines_5m"
        elif any("version" in lab for _, lab in per_node.values()):
            kind = "version"
        else:
            kind = "blocks_behind"
        kinds_seen.add(kind)
        for node, (val, lab) in per_node.items():
            d = tel.setdefault(node, {})
            if kind == "version":
                d["version"] = lab.get("version")
                if lab.get("validator_name"):
                    d["validator_name"] = lab.get("validator_name")
            else:
                d[kind] = val
    return tel, sorted(kinds_seen), fr


STAKE_RE = re.compile(r"Self-stake is ([\d,\.]+) GEN")


def self_stake_below_min(findings):
    for f in findings or []:
        if isinstance(f, dict) and f.get("type") == "stake_below_minimum":
            m = STAKE_RE.search(f.get("detail") or "")
            if m:
                return float(m.group(1).replace(",", ""))
            return -1.0
    return None
