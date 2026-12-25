# R016 ? ADVANCE TO INDEPENDENT VALIDATION (restricted modeled capability)

36 cases derived from the previously verified R015 UCI household windows; 216 uncertainty-envelope traces, 432 causal schedules, 131,328 checked schedule-hours and 252 independent LP solutions (36 cap optima and 216 clairvoyant charge lower bounds). All numerical checks passed. The maximum upper-path cap discrepancy versus LP was 2.259e-7 kW. The predeclared median charge-reduction gate passed (23.508% over 180 non-upper traces, threshold 10%).

| Scenario | Traces | Median charge reduction vs maximal-SOC greedy |
|---|---:|---:|
| nominal | 36 | 26.762% |
| upper | 36 | 10.023% |
| lower | 36 | 31.631% |
| uniform | 36 | 23.284% |
| alternating | 36 | 22.580% |
| step | 36 | 15.662% |

**Important interpretation:** the reference greedily fills storage whenever possible; it is feasible but not a charge-minimization optimizer. Both causal policies have the same cap and forced discharge; the observed total charging difference is explained by lower terminal stored energy, not by improved conversion efficiency. Both satisfy the same minimum terminal SOC (70%), not identical terminal SOC. The post-hoc identity check covers all 216 traces. Candidate total modeled charge is 1.813% above the clairvoyant LP lower bound when summing the scenarios. No aggregate physical energy savings, electricity bill savings, battery longevity, emissions, hardware control or guarantee about real forecast error is established.

The worst-case bound is a mathematical property of the restricted model: a fixed, valid nonnegative demand box is known in advance, current demand is observed at each interval, efficiency and power limits are constant, and there is no export. All-upper is worst case by monotonicity; the backward reserve recurrence is sufficient and necessary in exact arithmetic. Numeric comparisons use tolerances, not interval-arithmetic certificates. Actual envelopes are artificial perturbations of past measurements, not forecasts. These are not independent real-world trials. No novelty claim: robust scheduling, reserve management and peak shaving are established research areas. The reference implementations are local diagnostic baselines, not reproduced external products.

Eight unit tests and an isolated-environment CSV command-line example passed; an attempted output overwrite returned exit code 2 with unchanged file bytes. See audit.json, cli-validation.json and posthoc.json. The standard-library tool is runnable; it is not a deployed battery controller. Next: independent forecast envelopes fitted before holdout, comparison to optimized causal methods with an explicitly equal final-state or value-adjusted objective, and out-of-envelope failure handling. Preserve all existing results.
