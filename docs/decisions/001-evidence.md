# Evidence rules

This decision record describes the Day 1 formatter. The two outputs answer different questions about a run. What did each source report? Which facts can a tutor use, with what limits?

## Why two views

Small tutor models receive the learner model alongside code, instructions and a question. Removing whitespace can save space without changing a single field. Grouping facts by source changes how the model reads them. Computing a shortfall also performs part of the tutor's reasoning. These interventions need separate comparisons.

| Representation | Transformation | What a reader can recover |
| --- | --- | --- |
| Original | None | The complete source string |
| Minified | Delete insignificant JSON whitespace | Every value, key, escape and numeric spelling |
| Readable | Choose fields, group by source, attach units and round values | Every indicator with its rung or abstention, flags, test details and provisional levels |
| Evidence | Apply reliability rules, compare goals, translate selected features and omit details | The supported claims and their limits |

Only minification preserves the entire parsed object. Retain the JSON for audit. If the tutor requires literal JSON paths, changing the representation also requires changing those instructions. Record that difference in your experiment.

## A worked decision

A fictional run ends with telemetry, an unflagged weight of 1,847 kg and a path covering 13.85% of the debris zone. Its program includes magnet boost. The replay estimates plow contact.

```text
Day 1: recorded 1847 kg cleared, 153 kg short of the 2,000 kg goal.
Recorded finish: on the island.
Recorded net displacement from start: 386.4 mm.
Code includes magnet boost.
Simulation only: Plow contact possible with boost active, pickup unverified. Path covered 13.8% of the debris zone. Coverage cannot establish weight cleared.
Provisional program features: repetition.
```

You can reproduce the whole block with `python3 -m vex_lm_context demo gap --view evidence`.

The 153 kg gap comes from subtracting 1,847 from 2,000. Only the recorded weight participates in that calculation. Coverage measures a path, net displacement measures separation from the start, and code can show a boost block even when execution never reaches it. None establishes that the robot picked up the plow.

## What changes a claim

1. Check the profile, unit and source. Reject incompatible measurements before producing either view.
2. Treat a value as recorded only when it comes from the outcome channel, telemetry is present and the item has no flag or abstention. A measured zero qualifies.
3. With no recorded end, call a usable measurement a last reading. Leave final success unknown.
4. Prefer the recorded island endpoint. If it is unavailable and the replay is usable, label the endpoint as an estimate.
5. Combine simulation flags and the fidelity verdict. Withhold unsafe estimates. Keep code and independently recorded outcomes.
6. Label evidence from separate tests. Preserve limited certainty and disagreement. Describe only positive provisional program features.

The readable view rounds distances and percentages to three decimal places. The evidence view uses one. Both use decimal rounding to nearest with ties to even. A positive margin smaller than 0.1 mm appears as `<0.1 mm` in the summary. The contact decision uses the original value before rounding.

## Change one assumption

| Try this example | What changes | What stays fixed |
| --- | --- | --- |
| `zero` then `missing` | A 2,000 kg gap becomes unknown. | The replay still covers the same area. |
| `exact` then `challenge` | The run reaches the main goal and then both targets. | The targets remain inclusive. |
| `partial` | The same reading loses its final result. | The last measured weight survives. |
| `conflict` | The replay ends off the island. | The recorded finish still wins in the summary. |
| `withheld` | A reliability flag removes the replay estimates. | The recorded weight and code evidence remain. |
| `tests` | A reduced-certainty battery appears separately. | The run score and final position do not change. |

## Consequences for an experiment

Use one context field per condition. The two default views are deterministic functions of the same `model_output`. Swapping the question, code column or answer label cannot change them. The CSV layer uses the five join fields only to check alignment.

The optional focused view reads the question and code. The handoff can also change the response instructions. Treat each as its own intervention. [The experiment guide](../experiments.md) describes how to compare replies and cost without mixing those changes.

The formatter assumes Day 1 thresholds and the [documented schema](../reference.md). New tasks or upstream label changes require a versioned decision and new boundary tests. A shorter context does not establish better tutoring.
