# R018 ? HOLD: adaptive upper-envelope calibration on independent regional data

Five Australian regional half-hourly demand histories, 6,018 chronological test days, 42,126 method-day evaluations, 2,022,048 independently verified half-hour bounds.

| Method | Joint-day coverage | Worst region | Rolling 90-day coverage p10 | Mean normalized upper margin | Eligible |
|---|---:|---:|---:|---:|---|
| fixed_unit | 90.13% | 87.02% | 76.67% | 0.22865 | False |
| rolling_unit | 87.74% | 87.02% | 76.67% | 0.24396 | False |
| rolling_fixed | 88.04% | 86.86% | 77.78% | 0.20891 | False |
| rolling_dynamic | 89.03% | 87.27% | 81.11% | 0.24888 | False |
| feedback_unit | 89.81% | 89.52% | 83.33% | 0.27123 | True |
| feedback_fixed | 89.88% | 89.60% | 83.33% | 0.22132 | True |
| feedback_dynamic | 90.03% | 89.77% | 84.44% | 0.25924 | True |

The candidate reached 90.03% joint-day coverage, 89.77% worst-region coverage and 84.44% rolling p10. It passed eligibility but the mean upper margin was 17.13% larger than the best eligible fixed-scale feedback reference (0.25924 vs 0.22132). The preregistered improvement gate failed. Dynamic scales reduce average positive exceedance, but that secondary outcome does not reverse HOLD. No holdout tuning.

Source eligibility initially failed: 22 negative Tasmania readings, all in training, were retained without imputation after a documented amendment. Their physical interpretation remains unverified. This is a statistical calibration experiment on the original signed observations, not a physical grid model. The original implementation and amendment are archived. The source is independent of R017, not a prospective field trial. State normalization uses training medians; margin is dimensionless, not a grid capacity or a measured saving. Rolling observations overlap. Feedback calibration and scale adaptation are established prior art. No distribution-free theorem, novel technology, patent clearance, dispatch or cost-saving claim.

Reproduce with Python 3.11 and NumPy 2.4.6 in a fresh copy. Download the exact original archive specified in sources.json from https://zenodo.org/records/4659727 into this study directory as source.zip; verify the published MD5 and recorded SHA256. Run python experiment.py then python audit.py. The audit independently reconstructs lag forecasts, scores, prefix-sum scales, ranks, feedback states and coverage. Raw source and per-time-step arrays are excluded. Cite Monash Time Series Forecasting Archive, Australian Electricity Demand Dataset, https://doi.org/10.5281/zenodo.4659727, derived from tsibbledata; see its original terms. No full patent screening was completed. Do not retune on this holdout.

Fresh-copy reproduction: exact parsed JSON match and independent audit passed on the archived source and existing Python environment in 62.219 seconds. See [validation record](fresh-release-validation.json). This is a reproducibility check, not new data or a reversal of HOLD.
