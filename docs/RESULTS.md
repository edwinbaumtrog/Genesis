# What did the archive actually buy?

[Protocol, in German](../VERSUCH-G11.md) · [Recorded summary](../runs/g11-rueckkehr-8qn6ppls/ergebnis.json) · [Individual trajectories](../runs/g11-rueckkehr-8qn6ppls/zweige.json)

A check costs 0.30. Flipping the switch costs 1. If a door is open with probability *p*, checking first costs **0.30 + (1 − p)** on average. A check is worthwhile when *p* exceeds 0.30. The learner never receives *p*.

On a paid check, the learner moves the estimate for that colour 5% of the way towards the observed saving: +0.70 for an open door, −0.30 otherwise. A positive estimate favours paying to check. A 10% exploration probability makes it possible to discover that a previously unhelpful check has become useful.

## Design

For each of 32 random seeds the learner encounters 600 doors under rule A and 600 under its reversal B. At observation 500 the archive variant saves a copy of the two current estimates. After observation 1,200 we run three separate continuations of 600 encounters each. The same seed supplies the same sequence of doors and exploration impulses across strategies within each world. Actual feedback depends on the action.

A hand-written detector accumulates evidence when the old estimates predict the observed saving better than the active estimates. It subtracts a penalty, never goes below zero and can fire only once. Restoring happens **after** paying for that observation. The simulation changes the rules without resetting the detector.

## Average cost per encounter in the first 100 steps of each continuation

Lower is better. These are costs actually paid, including exploration, not scores on a frozen test.

| Strategy | A returns | B continues | Both colours worth checking |
| :--- | ---: | ---: | ---: |
| Keep learning | 0.96378 | 0.78072 | 0.69347 |
| Restore the snapshot | 0.88356 | 0.79025 | 0.67153 |
| Reset both values on the same signal | 0.91619 | 0.78306 | 0.68494 |
| Swap the two current values on that signal | 0.89391 | 0.78528 | 0.67206 |
| Restart exactly at the boundary | 0.83844 | 0.83441 | 0.65956 |

**Reading the first column.** Restoring the snapshot saved 0.08022 per encounter relative to continued learning, or about 8.3%. It was cheaper in 24 paired runs and tied in eight. All 32 runs count, including the 23 that spent their one recall before A returned. Those early recalls can still affect later costs through the learner's subsequent history.

The reset comparison asks whether the saved numbers matter beyond just restarting. The swap comparison asks whether knowing the structure of the task would suffice. The timed restart got the lowest return cost, but it received information the other strategies never got: the exact boundary. It was worse when B continued.

## Why 32/32 and 9/32 are compatible

- **Storage:** read the archived estimates directly without exploration or updates. They prescribe checking blue but not orange in 32 of 32 runs. The current unassisted learner does that in zero. This two-decision test is not a prediction accuracy over all doors.
- **Retrieval:** let the detector decide. In the return branch only nine runs still have their recall available. All nine use it within 100 encounters. In the no-change branch, one false recall occurs within 100 encounters and eight within 600.

These are paired simulations of a small task with known rule families. They do not establish that the specific archive is necessary, that the learner can discover its own memory policy or that results transfer to other tasks. This is an exploratory follow-up to G10, not an independent replication.

## Reproduce

From the repository root, `python tools/verify_recall.py` reruns the study and compares the design, both checkpoints, all three continuations and the summary with the recorded JSON. Machine-dependent timings and worker counts are not used to judge agreement. See the [experiment guide](PROJECT.md).
