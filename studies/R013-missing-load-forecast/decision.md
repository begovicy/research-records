# R013 ? HOLD: compact mask-adaptive coefficients, no forecasting advantage

Two measured transformer temperature series, 6/24-hour horizons, 23,540 held-out forecast origins, six methods and all 64 artificially imposed load-channel availability patterns. Independent audit checked 9,039,360 saved prediction values and aligned targets to source hashes.

| Case | Best nonbank method | Reference MAE | Affine MAE | Mask-bank MAE | Candidate/reference ratio |
|---|---|---:|---:|---:|---:|
| ETTh1 / 6 h | target_only | 1.11155 | 1.15357 | 1.15433 | 1.03781 |
| ETTh1 / 24 h | persistence | 1.63239 | 1.66835 | 1.67297 | 1.02203 |
| ETTh2 / 6 h | target_only | 2.68727 | 2.71331 | 2.72856 | 1.00969 |
| ETTh2 / 24 h | target_only | 3.14878 | 3.33075 | 3.35766 | 1.05779 |

The affine representation stores 427 coefficient values versus the explicit mask bank's 2,368 (81.97% fewer); it attained similar or slightly lower missing-mask MAE across all four cases. But the predeclared best-simple-reference criterion failed in all four cases. Candidate MAE is 0.97?5.78% worse than the best non-bank reference. All other gates passed. Parameter accounting is only coefficient payload, not actual memory, runtime, or throughput. The test implementation expands coefficients into a full mask matrix for scoring; it does not demonstrate memory-efficient serving. Affine/adaptive regression and dropout are known prior art. No new algorithm, superiority to published systems, operational safety, or energy benefit is established.

Historical ETT records are real; absent-channel scenarios are simulated, not actual sensor failure events. Oil-temperature history is always available; training and validation were chronological. Audit independently verifies source alignment and metrics, not the training procedure. The 9,039,360 prediction values are repeated evaluations over shared origins, not independent field observations.

Reproduce: Python 3.11, NumPy 2.4.6. Download the two original ETT files described in sibling R011-delayed-thermal-forecast/sources.json into its data/ subfolder. Use OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, MKL_NUM_THREADS=1; run python R013-missing-load-forecast/experiment.py then python R013-missing-load-forecast/audit.py. Regenerate predictions.npz locally. Third-party data and prediction arrays are not tracked. Source: https://github.com/zhouhaoyi/ETDataset (cite Informer, AAAI 2021). Results SHA256: f66d3fa6a13fd872246db8df4bd80a862e6a01f926d328eb9b8ab2bbec7b02c6.
