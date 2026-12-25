# R017 ? HOLD: day-ahead demand-envelope calibration

Six actual CoSSMic grid-import series, 1,019 held-out complete days, 6,114 forecasts and 146,736 hourly comparisons. Independent audit reconstructed source alignment and causal calibration, verified each envelope cap and lower-cap feasibility, and checked 42 independent linear programs. Maximum LP discrepancy: 1.7205e-7 kW.

| Method | Entire-day coverage | Worst-site coverage | Cap adequacy | Mean positive cap excess (kW) |
|---|---:|---:|---:|---:|
| fixed_peak | 70.56% | 22.22% | 95.49% | 1.0366 |
| fixed_additive | 73.21% | 21.43% | 95.58% | 1.0375 |
| fixed_scaled | 72.62% | 23.02% | 96.27% | 1.5193 |
| rolling_peak | 88.22% | 83.33% | 99.02% | 1.2651 |
| rolling_additive | 89.21% | 83.57% | 98.82% | 1.2626 |
| rolling_scaled | 89.30% | 84.54% | 99.21% | 1.7595 |

No method met all preregistered eligibility criteria (90% pooled full-day coverage, 85% worst-site coverage, 95% cap adequacy). The candidate reached 89.30%, 84.54%, and 99.21%, respectively. Its mean positive cap excess was larger than both rolling simple references. The comparison is HOLD, not a successful improvement. Cap adequacy is a retrospective comparison to an offline oracle using actual demand; it is not a guarantee that the R016 policy can run when the envelope is exceeded. Out-of-envelope days were not counted as successful causal replays.

All methods used the same initial and minimum terminal SOC, and only modeled peak-cap comparisons; no electricity savings claim. Calendar profiles and scales trained on earlier days only; rolling quantile uses at most 90 preceding complete days. Real grid-import increments are not total household load. The source was previously used in R012/R014 but is distinct from the UCI household used in R016. Complete-case sampling, one dataset and time dependence limit generalization. No new algorithm, production controller, financial value, formal conformal coverage or patent clearance established. Literature includes existing multistep calibrated load forecasting and storage dispatch; see protocol.

Reproduce in a fresh archive copy: install NumPy 2.4.6 and SciPy 1.16.3 in Python 3.11, place the exact R012 source CSV at sibling R012-peak-reserve/source.csv (manifest in that directory), retain the sibling R016 planner, then run python experiment.py and python audit.py from this study directory. Both reject overwriting results. Raw data and hourly envelope arrays are not included. Cite Open Power System Data household data 2020-04-15, https://data.open-power-system-data.org/household_data/2020-04-15/ . Next: do not tune on this holdout; predefine a distinct external dataset or prospective test, and compare risk-control methods under nonstationarity.
