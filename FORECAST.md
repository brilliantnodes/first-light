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

## Numbers
To be added by 6 December 2026 20:00 UTC, in a separate commit.

## Outcome
To be added after epoch 1.
