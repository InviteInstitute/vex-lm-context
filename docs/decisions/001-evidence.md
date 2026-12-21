# Evidence rules

The readable view shows what each source reported. The evidence view shows which conclusions the measurements support.

## Why two views

A tutor receives the run, code, instructions and question together. Minification saves space without changing a field. The readable view groups the fields by source. The evidence view also calculates the gap to the goal. Test each change separately.

| Representation | Transformation | What a reader can recover |
| --- | --- | --- |
| Original | None | The complete source string |
| Minified | Delete insignificant JSON whitespace | Every value, key, escape and numeric spelling |
| Readable | Choose fields, group by source, attach units and round values | Every indicator with its rung or abstention, flags, test details and provisional levels |
| Evidence | Apply reliability rules, compare goals, translate selected features and omit details | The supported claims and their limits |

Only minification preserves the entire parsed object. Retain the JSON for audit. If the tutor requires literal JSON paths, changing the representation also requires changing those instructions. Record that difference in your experiment.

## A worked decision

In this example, the record shows 1,847 kg cleared. The simulated path covers 13.85% of the debris zone. The program includes magnet boost. The replay suggests contact with the plow.

```text
Day 1: recorded 1847 kg cleared, 153 kg short of the 2,000 kg goal.
Recorded finish: on the island.
Recorded net displacement from start: 386.4 mm.
Code includes magnet boost.
Simulation only: Plow contact possible with boost active, pickup unverified. Path covered 13.8% of the debris zone. Coverage cannot establish weight cleared.
Provisional program features: repetition.
```

You can reproduce the whole block with `python3 -m vex_lm_context demo gap --view evidence`.

The gap is 2,000 kg minus 1,847 kg, or 153 kg. Only the recorded weight enters the calculation.

Coverage measures the simulated path. Displacement measures the distance from the start. A boost block can exist without ever running. None of these facts confirms pickup.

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
| `exact` then `challenge` | The weight rises from 2,000 kg to 2,500 kg. | Both runs meet the goal. One run cannot show the challenge of three in a row. |
| `partial` | The same reading loses its final result. | The last measured weight survives. |
| `conflict` | The replay ends off the island. | The recorded finish still wins in the summary. |
| `withheld` | A reliability flag removes the replay estimates. | The recorded weight and code evidence remain. |
| `tests` | A reduced-certainty battery appears separately. | The run score and final position do not change. |

## Consequences for an experiment

Use one context field per condition. The two default views are deterministic functions of the same `model_output`. Swapping the question, code column or answer label cannot change them. The CSV layer uses the five join fields only to check alignment.

The focused view uses the question and code. The handoff can also change the instructions. [Test these changes separately](../experiments.md).

The formatter assumes Day 1 thresholds and the [documented schema](../reference.md). New tasks or upstream label changes require a versioned decision and new boundary tests. A shorter context does not establish better tutoring.
