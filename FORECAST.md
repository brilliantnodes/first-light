# First Light forecast for Clarke epoch 1

This file is committed before epoch 1, so its Git timestamp proves it was written beforehand. This commit holds the method. A second commit, no later than 6 December 2026 20:00 UTC, adds the numbers without changing the method. After epoch 1 the outcome is added below.

## When the outcome is read
Epoch 0 began on 26 November 2026 at 13:05 UTC and cannot end before 10 December 2026 at 13:05 UTC. The outcome is read from the first collector snapshot in which GenLayer's public Clarke dashboard reports more than 0 active validators, or an epoch number of 1 or higher. It is read again 24 hours later. If neither happens by 12 December 2026 13:05 UTC, the forecast is scored as "epoch 1 had not started within the window".

## What is forecast
- **T1. Active validators.** The "Active" count on GenLayer's public Clarke dashboard (panel "Validator set").
- **T2. Green validators.** The number of Clarke rows on GenLayer's portal roster whose light is green.
- **T3. Validators at or above the minimum self-stake.** The number of Clarke rows on the portal roster without the finding "stake below minimum" (minimum 42,000 GEN).

## Two rules we test
GenLayer's own sources say no validator is active in epoch 0, and that a qualifying day needs a full epoch in which the node is registered and active, not quarantined or banned, with at least 42,000 GEN of self-stake. They do not say whether the node must also be running when the epoch begins. We test two rules:

- **Rule S, stake decides.** Active at epoch 1 = validators with self-stake of 42,000 GEN or more at the boundary.
- **Rule R, stake and a running node.** Active at epoch 1 = validators with self-stake of 42,000 GEN or more whose node GenLayer's dashboard can see (any metric or log value) at the boundary.

The values of both rules are computed from the last snapshot before the boundary.

**How it is scored.** If T1 is within 2 of Rule S and further from Rule R, stake decides. If T1 is within 2 of Rule R and further from Rule S, a running node is also needed. Anything else is reported as "neither rule explains it", with the numbers.

## Portal lights
- **If the portal's monitoring check works on Clarke by then,** T2 should be close to the number of validators that pass every check in this study's readiness funnel.
- **If it does not,** T2 stays 0, because every Clarke row carries "Monitoring delayed".

The outcome will say which of the two happened.

## Inputs at the time of writing (snapshot read 4 December 2026 at 19:31 UTC)
- 74 validators joined.
- 33 at or above 42,000 GEN.
- 24 of those with a node GenLayer's dashboard sees; 20 with metrics.
- Every validator that joined from 2 December onwards (36 of them) joined below the minimum stake.

## Numbers (added before the 6 December 2026 20:00 UTC deadline; the method above is unchanged)

Inputs: collector snapshot read 5 December 2026 at 22:21 UTC.
- 79 validators joined; 0 active; lights 0 green, 29 grey, 46 red, 4 yellow.
- 33 at or above 42,000 GEN. This count has not moved since our first snapshot (4 December, 19:25 UTC).
- 41 validators joined from 2 December onwards; none of them is at the minimum stake today (the largest holds about 1,600 GEN).
- 25 of the 33 have a node GenLayer's dashboard sees. In the rebuilt hourly history, at the end of each day, this was 12 on 28 November, 18 on 30 November, 21 on 1 December, 22 on 2 December, 24 on 3 and 4 December, and 25 at 22:00 UTC on 5 December: still rising, but more slowly.
- 17 of the 33 pass every check in the readiness funnel (profile, link, metrics, logs, synced).
- Epoch numbering: GenLayer's staking guide (last updated 25 November 2026) says the network normally moves from epoch 0 straight to epoch 2, and waits in epoch 1 only if epoch 2's inflation has not yet arrived from Ethereum. In this file "epoch 1" means the first epoch after epoch 0; the outcome rule above covers both. A first read showing epoch 1 with 0 active would be scored "neither rule explains it", and is part of our 15% below.

Each forecast is a central number and an 80% range. Forecasts and the rule test are scored on the first outcome read; the read 24 hours later is reported next to it.

| | Forecast | 80% range |
|---|---|---|
| **T3**, validators at or above 42,000 GEN | **34** | 33 to 37 |
| Rule S value at the boundary (the T3 count in the last snapshot before the boundary) | **34** | 33 to 37 |
| Rule R value at the boundary | **28** | 25 to 31 |
| **T1**, active validators (if epoch 1 starts) | **34** | 28 to 37 (33 to 37 if stake decides; 25 to 31 if a running node is also needed) |
| **T2**, green validators | **0** if every Clarke row still carries "Monitoring delayed" at the outcome read; **19** if not | 0 to 0; 16 to 23 |

Our calls, with probabilities:
- Epoch 1 starts inside the window (by 12 December 2026, 13:05 UTC): **80%**.
- If it starts, **stake decides** (T1 within 2 of Rule S and further from Rule R): **75%**. A running node is also needed: **10%**. Neither rule explains it (for example a read in epoch 1 with 0 active, or a cap on the active set below 34): **15%**.
- At the outcome read, some Clarke rows no longer carry "Monitoring delayed" (the portal's check works on Clarke): **35%**. Every row still carries it, so T2 is 0: **65%**.

Why: GenLayer's staking guide (last updated 25 November 2026) says validators who joined in epoch 0 need take no action and become active when epoch 2 begins if their own stake is at least 42,000 GEN; those below it stay registered but inactive. It also says priming, the on-chain call a running node makes each epoch, is not required in epoch 0. So at this boundary the chain itself has no running-node test, and we expect stake to decide. We keep some weight on a running node because we do not know exactly what the dashboard's "Active" panel counts. (The method above says GenLayer's sources do not settle this; we found the guide's epoch 0 section while checking these numbers, and keep Rule R as a test.) The stake count has not moved since our first snapshot on 4 December, and every recent joiner is far below the minimum; a few may top up before the boundary, which is why the range leans upward. Every Clarke row has carried "Monitoring delayed" since our first snapshot, so we expect the portal lights to stay grey unless GenLayer fixes the check before epoch 1 starts.

Correction note: the numbers were first committed on 5 December 2026 at 22:51 UTC. An independent review then found that the T1 range did not match the stated probabilities and that GenLayer's staking guide answers part of the question. This version, committed before the 6 December 20:00 UTC deadline and before epoch 1, replaces them; the Git history keeps both.

## Outcome
To be added after epoch 1.
