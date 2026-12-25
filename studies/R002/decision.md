# R002 — HOLD / not approved for publication

## Evidence

Original archive verified against recorded SHA-256. 12 stations, 420,768 station-hours, 8,739 missing PM2.5 values. Train: 17,520 hours (March 2013–February 2015); untouched chronological test: 17,544 hours (March 2015–February 2017). Test includes 1,684 complete above-training-quantile episodes, of which 744 last 1–3 hours. The 90th-percentile thresholds are statistical, not health limits.

The primary budget is 3 of 12 station queries each hour, or 52,632 attempts across the test. Independent transition-boundary audit verified the event counts, exact per-hour budgets and detection counts for all 30 stored schedules. Random baseline is the mean of five seeds. Lower-budget and higher-budget sensitivity results are retained in results.json.

| Policy | Short-episode recall | All-episode recall |
|---|---:|---:|
| Round robin | 45.03% (335/744) | 75.71% |
| Uniform random | 37.18% | 66.27% |
| Empirical high-state occupancy | 19.22% | 31.35% |
| Occupancy + age bonus | 21.24% | 32.07% |
| Empirical new-episode probability | 38.31% | 71.02% |
| Candidate short-episode probability | 39.65% (295/744) | 66.75% |

Candidate is 11.94% worse in relative short-episode recall than the strongest baseline, not 15% better as required. All-episode recall is 8.97 percentage points lower, beyond the predeclared 5-point tolerance. Both held-out year slices also lose to round robin. Gate fails; no post-test optimization. This supports a narrow negative finding for these particular policies and historical replay, not a universal claim that adaptive monitoring is inferior. No demonstrated original contribution or deployment-ready system.

A useful lesson is that a myopic risk policy can spend observations on a limited set of stations. Even a novelty-oriented objective may not beat regular temporal coverage. Any future hypothesis must address coverage explicitly, use a fresh test dataset, and compete against established event-capture and proportional-share scheduling methods rather than only a naive random baseline.

## Additional prior-art screening

- Yau et al., Quality of Monitoring of Stochastic Events by Periodic and Proportional-Share Scheduling of Sensor Coverage, 2010, https://doi.org/10.1145/1824766.1824774 — explicitly models arrival dynamics, duration and periodic coverage.
- Dynamic Activation Policies for Event Capture in Rechargeable Sensor Network, https://repository.sutd.edu.sg/esploro/outputs/journalArticle/Dynamic-Activation-Policies-for-Event-Capture/9911317009846 — partial-observation event capture and cooperative sensor scheduling.
- Adaptive spatial sampling design for environmental field prediction using low-cost sensing technologies, 2020, https://doi.org/10.1016/j.atmosenv.2019.117091.
- Adaptive Sampling for Urban Air Quality through Participatory Sensing, 2017, https://doi.org/10.3390/s17112531.
- Microsoft SentinelBench, https://github.com/microsoft/sentinel_environments — adjacent research in long-running agent monitoring; not a direct comparator for this environmental replay.

These are targeted source/abstract screenings, not exhaustive review or reproduction of the papers. Generic budgeted event detection and adaptive air quality sensing are already established. No relevant YouTube presentation was independently viewed in this pass.

## Reproduce

Python 3.11 + NumPy. Place the original UCI archive at source.zip with the exact hash in protocol.md. Run experiment.py then audit.py. results.json contains metrics, thresholds and individual seed results; selection_masks.npz contains compressed selection masks. audit.json records independent scoring checks. Dataset credit: Chen, S. (2017). Beijing Multi-Site Air Quality [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5RK5G (CC BY 4.0). No new repository or external publication; no previous repo changes.
