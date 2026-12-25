# R005 ? HOLD / no speedup

All 45 candidate timed solves met the independent manufactured-solution and componentwise backward-error thresholds. Median candidate speed ratio versus best passing baseline = 0.7468132955; threshold >=1.20. The minimum ratio is below 0.85. Gate failed.

| Grid | Regime | Fastest passing baseline | Screened median ms | Speed ratio | Fallbacks / 5 |
|---:|---|---|---:|---:|---:|
| 24 | uniform | fp64 | 16.647 | 0.587 | 0 |
| 24 | scaled | mixed_raw | 17.148 | 0.849 | 0 |
| 24 | periodic | fp64 | 19.174 | 0.505 | 5 |
| 32 | uniform | fp64 | 61.898 | 0.747 | 0 |
| 32 | scaled | mixed_raw | 61.257 | 0.897 | 0 |
| 32 | periodic | fp64 | 85.852 | 0.543 | 5 |
| 40 | uniform | mixed_raw | 160.942 | 0.889 | 0 |
| 40 | scaled | mixed_raw | 165.130 | 0.864 | 0 |
| 40 | periodic | fp64 | 254.120 | 0.579 | 5 |

Real CPU timings on the user's Windows laptop, NumPy 2.4.6 and SciPy 1.16.3 (project-local dependency). Single-thread settings requested via environment variables. This is a dense direct solver pilot on manufactured finite-difference systems, not a sparse engineering solver or a GPU benchmark. Timing is variable and no independent timing repetition has been performed. Condition screening adds cost after FP32 factorization; FP64 fallback is slower. All periodic candidate runs fell back. No novelty claim. Both real-data download routes returned HTTP 403; sources.json is empty. Data cannot be substituted silently. The audit independently recomputes the recorded summaries, not the numerical solutions. No source matrix files or installed dependency binaries will be tracked.

Reproduce: install scipy==1.16.3 with pip --target _deps in the R005 folder; use Python 3.11 and NumPy 2.4.6. Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1. Run python experiment.py. Runtime results will vary. Original results SHA-256: 7a24da922fd0e26f16671d59475696ddfed4223542dd7a28546fb876584030f0.
