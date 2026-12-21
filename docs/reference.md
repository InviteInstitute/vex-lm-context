# Day 1 input reference

Each CSV row represents one VEX VR Castle Crasher+ Day 1 run. To inspect a valid record, run `python3 -m vex_lm_context demo --view original`.

The export follows INVITE’s [goal and strategy model](https://github.com/InviteInstitute/agent-lm-packages/tree/78f5e74a9d2eac7baaf57a16c3e7d8c236f54613/goal_strategy) with the Day 1 weight bands below. Other days and playgrounds need separate rules.

## CSV contract

Use a CSV parser. Include a header and at least one data row. Give each column a unique, case-sensitive name. Every row must have the same number of cells as the header.

| CSV field | Rule |
| --- | --- |
| `day` | The literal string `Day 1`. |
| `run_id` | Nonempty, unique in the file, equal to `run.run_id`. |
| `student`, `session` | Nonempty, equal to the corresponding values in `run`. |
| `run_seq`, `student_run_seq` | Nonnegative integer counts, equal to the corresponding values in `run`. |
| `model_output` | A JSON object, usually quoted as one CSV cell. |
| `question`, `code` | Required only for `convert --experimental` and `pilot`. The default renderer never reads them. |

The converter compares the five identifiers as text. For example, CSV `007` does not match JSON number `7`.

The converter places `lm_readable` and `lm_evidence` last and replaces any prior values. Other columns stay unchanged. To refresh experimental fields, use `--experimental` again.

## Model object

| Key | Required content |
| --- | --- |
| `run` | The five join fields for CSV conversion, `end_status`, `run_duration_s` and `has_telemetry`. Both sequence fields are also required for direct rendering. |
| `goal_indicators` | The four groups and eight indicators below. |
| `fidelity` | A `verdict` and semicolon-separated `flags`. Either may be null. |
| `test_battery_bands` | Entries for `clear_debris_zone` and `remain_on_island`. |
| `rubric_provisional` | A `status` of `provisional_stage2E` and a `levels` object with six keys. |

`run.end_status` is `ended` or `no_end_recorded`. Duration is nonnegative seconds or null. Telemetry accepts a boolean or the strings `true` and `false` in any letter case. When telemetry is false, even a populated outcome stays unverified.

A number may be a JSON number or a decimal string. Finite magnitudes must be below 10 to the power of 18. The formatter bounds numeric text to 96 characters and decimal exponents to a minimum of -100. Counts use 1 to 18 decimal digits. Machine labels use letters, digits, underscores, dots, slashes or hyphens and have a 128-character limit. Free text does not belong in a label. Unused metadata may exist outside the fixed group, level and test schemas.

## Eight indicators

Each indicator has `channel`, `value`, `rung`, `flags` and `abstain_reason`. A rung is the source model's category for a value. A non-null abstention reason requires null value and rung. The flags field accepts null, an empty string or a semicolon-separated list of machine labels.

| Group | Indicator | Channel and interpretation |
| --- | --- | --- |
| `playground_engagement` | `robot_moved` | `outcome` or `simulation`. Net displacement in mm. At least 100 is `moved`, below 100 is `stationary`. |
| `engage_plow` | `magnet_activation_intent` | `code`. `absent` has null value. `boost` has `boost\|magnet` or `boost\|drop\|magnet`. |
| `engage_plow` | `plow_approach_intent` | `simulation`. Closest distance in mm. Up to 190 is `reached`, up to 380 is `near`, up to 570 is `approached`, above 570 is `never_close`. |
| `engage_plow` | `plow_proximity_execution` | `simulation`. A signed contact margin at or below 0 mm is `attach_estimated`. A positive value is `armed_never_close`. `not_armed` has a null value. |
| `clear_debris_zone` | `weight_cleared` | `outcome`. Nonnegative whole kilograms with a matching Day 1 rung. Optional `rung_scheme` is retained in the readable view. |
| `clear_debris_zone` | `debris_zone_coverage` | `simulation`. A fraction from 0 to 1. Below 0.05 is `negligible`. The lower bounds for `some`, `meaningful` and `systematic` are 0.05, 0.10 and 0.20. |
| `remain_on_island` | `on_island_observed` | `outcome`. Value and rung must both be `on_island` or both `off_island`. |
| `remain_on_island` | `on_island_sim` | `simulation`. The same two labels describe a replay endpoint. |

If the code has no boost, the contact result must be `not_armed` or unavailable. The converter rejects a result that requires an active magnet.

## Weight and goals

The numeric reading determines whether a completed run reaches a target. The rung only validates the export profile.

| Recorded kg | Rung | Day 1 goal |
| --- | --- | --- |
| 0 | `none` | Below |
| 1 to 1,999 | `initial_goal` | Below |
| 2,000 | `initial_goal` | Met |
| 2,001 to 2,500 | `secondary_goal` | Met |
| 2,501 to 3,999 | `high_goal` | Met |
| 4,000 or more | `advanced_goal` | Met |

The optional Day 1 challenge is to clear at least 2,000 kg three times in a row. One row cannot establish it, so `lm_evidence` never reports it. The 2,500 kg band edge comes from the source model. It is not a Day 1 goal.

A final score requires telemetry, an unflagged weight and an end event. Without an end event, the summary reports only the last known weight. If the run stopped early, the summary flags the stop. If the weight is missing, the gap and result remain unknown.

## Fidelity

The evidence view combines `fidelity.flags` with all simulation flags. The readable view lists shared flags once under each source.

| Input | Effect on the evidence view |
| --- | --- |
| `fabricated_motion`, `nonfinite_numeric_clamped`, `evidence_post_sim_exit` | Withhold all replay estimates and state why. |
| Verdict `UNATTRIBUTED` or any unknown verdict or replay flag | Withhold all replay estimates. |
| `debris_bracket_divergent` | Omit coverage and state the disagreement. |
| `time_budget_exhausted`, `execution_budget_exhausted`, `sensor_reading_stale`, `duration_imputed` | Retain replay facts with a limit on time, execution, sensors or duration. |
| `attachment_boundary_marginal`, `wait_until_unmet`, `nondeterministic_variable` | Mark borderline contact, an unmet wait or a variable that may change. |
| `simulated_attainment`, `simulated_fallback`, `no_declared_intent` | Keep the simulation label. These tags alone do not suppress the replay. |
| Verdict `stopped` | Mention the early stop. |
| Verdict `edge_slip`, `override`, `nondeterministic`, `edge_zone_possible` or `sensor_uncertainty` | Include a plain-language limitation when the replay is usable. |
| Verdict `agree` or null | Add no verdict warning. All other evidence rules still apply. |

An outcome flag invalidates that reading for the summary. A code flag makes the magnet statement uncertain. The two channels remain independent of replay warnings.

## Separate tests

A missing battery uses `{"band": null, "reason": "not_tested"}` or another machine-readable reason. A scored result has a `band`, `score` in [0, 1], `valid_tests`, `abstained_tests` and `certainty` of `full` or `reduced`. Optional fields are `demotions`, `band_flags` and `calibrated_probability` in [0, 1]. With zero valid tests use a `U/` band with a reason after the slash and null score and probability.

The clearing bands are `broad_systematic`, `meaningful_multi_condition`, `narrow_inconsistent` and `little_no_capability`. The boundary bands are `boundary_safe`, `condition_dependent` and `boundary_unsafe`. A reduced result can name `sparse_evidence` or `budget_sensitive`. The evidence view marks `band_model_disagreement` explicitly and labels other test flags generically.

## Provisional program features

Each level is a small integer or its string equivalent, or `U/` followed by an abstention label. A zero and an abstention remain distinct in `lm_readable`. Neither creates a positive feature in `lm_evidence`.

| Key | Positive levels in order, starting at 1 |
| --- | --- |
| `environmental_feedback` | State-dependent response, repeated feedback responses |
| `control_structure` | Repetition, state-dependent control, coordinated control structures |
| `spatial_motion` | Specific fixed movements, state-dependent movement |
| `representation` | Reusable structure, reuse or parameterization |
| `task_state_regulation` | Task-triggered transition, repeated task transitions |
| `recovery` | Correction and reassessment, recovery across test conditions |

These levels describe the program. They cannot establish the learner’s ability. See [Evidence rules](decisions/001-evidence.md).
