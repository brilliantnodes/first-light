# First Light

**Who will be ready when GenLayer Clarke's first epoch begins, and what is stopping the rest?**

Epoch 0 of GenLayer's Clarke testnet began on 26 November 2026 at 13:05 UTC and cannot end before 10 December 2026 at 13:05 UTC. No validator is active until it does. First Light records, every 30 minutes, what GenLayer's own public data says about every Clarke validator, and rebuilds the hours before that from GenLayer's public dashboard.

Work in progress: the report, the method and the forecast are being written. The data collection is live.

- `tools/collect.py`: one read-only snapshot of the portal roster (Clarke and Bradbury Phase 3) and GenLayer's public Clarke dashboard.
- `tools/rebuild.py`: hour-by-hour per-node telemetry since epoch 0 began, read back from GenLayer's public dashboard.
- `docs/data/`: the snapshots, `timeline.csv` and the rebuilt history.

Data: GenLayer's public validator data, compiled under CC BY 4.0. Code: MIT. By Brilliant Nodes.
