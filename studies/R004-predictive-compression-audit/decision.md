# R004 ? HOLD / candidate rejected by stronger baselines

72 fresh cases, 432 actual serialized-stream roundtrips and 72 exact deterministic replays passed. The advancement gate failed.

| Family | Signed-greedy median error | Uniform 10-bit | Previous-state prediction | Physics prediction |
|---|---:|---:|---:|---:|
| smooth | 0.4949024% | 0.0984268% | 0.0008352% | 0.0005995% |
| localized | 0.4654628% | 0.1387151% | 0.0014867% | 0.0009041% |
| multiscale | 0.1896143% | 0.0607948% | 0.0022130% | 0.0005501% |

The physics predictor has approximately 345?826 times lower median gradient error than signed-greedy, at 20 fewer serialized bytes per trajectory. Uniform 10-bit coding alone also defeats the candidate in all families. Predictive coding costs sequential decoding; physics prediction requires model computations. No runtime, peak RAM, or energy advantage was measured. Exact replay needs only the initial state and shared model parameters, but repeats the forward solve. This simplified deterministic model is insufficient to demonstrate a practical checkpoint advantage.

The original R003 comparison omitted strong equal-budget baselines. Do not present its earlier favorable results as evidence of competitive compression. Temporal prediction and compressed adjoints are established prior art. Neither R003 nor R004 establishes a novel technology. R004 changes the experimental conclusion, not the earlier raw results.

Reproduce with Python 3.11, NumPy 2.4.6 and OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1. Run this directory's experiment.py; the sibling R003-adjoint-precision/experiment.py is required. The full serialized streams were built and decoded during testing, not persisted. The zlib byte counts are exploratory and not equal-size comparisons. Results SHA-256: 41ba15899c5d8c98dd46cfbb8a7a1ca0a6f87024723041258324419c6f0fc499.
