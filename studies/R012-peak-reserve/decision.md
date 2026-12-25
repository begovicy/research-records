# R012 ? HOLD on primary gate; descriptive tail/throughput trade-off

Six real household import-meter series, 1,631 held-out household-days. Six control policies, 9,786 daily policy records and 234,864 hourly physical constraint checks. The independent audit reconstructed source-day eligibility and verified the offline bound with 1,631 bisection checks (max discrepancy 3.56e-15 kW).

| House | Test days | Mean peak reduction vs best causal baseline | P95 peak reduction vs median | Discharge reduction vs median |
|---:|---:|---:|---:|---:|
| 1 | 250 | -3.73% | 9.08% | 36.30% |
| 2 | 232 | -0.42% | 5.78% | 23.38% |
| 3 | 193 | -1.06% | 14.42% | 25.48% |
| 4 | 202 | -1.42% | 17.76% | 26.19% |
| 5 | 422 | 0.81% | 12.70% | 23.95% |
| 6 | 332 | 1.02% | 9.72% | 18.72% |

The candidate did not achieve the preregistered primary gate (at least 5% mean peak reduction at four sites and no site more than 2% worse). Median scenario control was the best tested mean-peak causal comparator at all six sites. The candidate reduced P95 peaks and simulated discharged energy versus that comparator at all six sites; this is descriptive, not a predeclared success gate, and fixed-threshold control can have a better P95. No inference about actual grid savings, battery wear, economics or round-trip losses. Daily replenishment and observed current hourly mean are idealized; no intra-day recharging. Grid import is not gross consumption. Known prior art includes adaptive thresholds and online peak-shaving (protocol links). No originality claim. An independently preregistered Pareto comparison on different households and full-cycle storage dynamics would be needed before advancing this observation.

Reproduce: use Python 3.11 and NumPy 2.4.6; download the exact URL in sources.json to source.csv in this directory. The SHA256 is checked before evaluation. Set OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1; run python experiment.py and python audit.py. Both source and trajectory arrays are excluded from the research archive and can be regenerated. Original results SHA256 cc7955df0423b37ca2de9577b6fb81c98f6a7043b0de5d3295a400ee48266dc2.

Attribution: Open Power System Data. 2020. Data Package Household Data. Version 2020-04-15. https://data.open-power-system-data.org/household_data/2020-04-15/ . Primary source CoSSMic. Original data CC Attribution-International per publisher; raw files not redistributed.
