# R014 ? ADVANCE TO INDEPENDENT VALIDATION

The predeclared specialized implementation gate passed. Six household grid-import series, two nonoverlapping windows per site/horizon, two battery configurations, 72 offline optimization cases. 648 interleaved timed solver calls, 196,992 hourly schedule checks on those calls. All final objective comparisons agreed with sparse HiGHS linear programming within 8.12176544e-08 kW. Independent audit checked all 216 saved schedules (65,664 hourly records), source alignment, a cap below the LP optimum, and timing aggregation.

| Horizon | Cases | Median speed ratio vs fastest tested reference | Minimum ratio |
|---|---:|---:|---:|
| 24 h | 24 | 0.987x | 0.710x |
| 168 h | 24 | 1.989x | 1.655x |
| 720 h | 24 | 4.323x | 2.961x |

The 168/720-hour pooled median ratio was 2.686x, minimum 1.655x. The 24-hour median was slightly below parity; no universal speedup. The reference is the faster per-case median of a Python scalar threshold recurrence and SciPy HiGHS, not a comparison with optimized native implementations or full power-system optimization packages. Timings are specific to one workstation and three repetitions per method; independent audit recomputed timings from records, not a second independent timing run.

The maximum-SOC envelope follows algebraically from the capped accumulation recurrence. Threshold peak shaving and storage optimization are established prior art. No novelty, freedom-to-operate, guaranteed floating-point certificate, real-time controller, physical battery validation, cost savings, emissions reduction or battery lifetime claim. Data represent measured grid import increments rather than full household demand. Perfect future knowledge, constant efficiency, no export or self-discharge, no tariffs or degradation. The successful gate supports further validation of the restricted prototype, not publication as a breakthrough or production-ready technology.

The standalone solver was tested against all 72 saved cases, six analytic edge cases, eight invalid-input cases, and a CLI smoke test including refusal to overwrite output. Its public input contract is narrower than arbitrary storage scheduling: nonnegative hourly demand and minimum terminal SOC no greater than initial SOC. See README.md for standalone use and experiment reproduction. Reproduction requires Python 3.11, NumPy 2.4.6; SciPy 1.16.3 is needed for the benchmark but not the standalone solver. Source CSV and raw schedules remain local and are not tracked. Cite Open Power System Data, household data 2020-04-15, original data at https://data.open-power-system-data.org/household_data/2020-04-15/ (CC BY 4.0).
