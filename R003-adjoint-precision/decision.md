# R003 — HOLD: promising directional signal, failed advancement gate

## Results
All 72 seeded cases completed. 40 of 160 pre-step states were stored as INT16 and 120 as INT8 in the payload calculation for each matched method. Codes (25,600 B), FP64 scales (1,280 B), and precision mask (20 B) sum to 26,900 B; the uncompressed FP64 states occupy 163,840 B. This is 83.58% smaller **state payload**, not measured disk or peak memory reduction, nor a speedup. Selection required access to the full trajectories and calibration adjoints.

| Initial-state family | Best matched baseline median error | Candidate median error | Relative error reduction | Candidate/best baseline p90 ratio |
|---|---:|---:|---:|---:|
| Smooth | 0.52314% | 0.44956% | 14.07% | 0.83968 |
| Localized | 0.58317% | 0.48184% | 17.38% | 0.81926 |
| Multiscale | 0.29432% | 0.21067% | 28.42% | 0.85516 |

Only one of three families meets the preregistered 20% median reduction threshold, where two were required. All tail ratios satisfy their condition. The overall gate fails. Do not tune this protocol retroactively or claim a validated new technology.

## Verification
Central finite-difference normalized maximum error: 1.52627e-9. Separate forward-sensitivity matrix implementation checked three new cases; maximum relative Frobenius discrepancy 7.35741e-15. Each of the 360 matched configurations verifies exact INT8/INT16 selection count, byte accounting, decoded gradient, and the linear error identity. A full rerun produced identical results.json SHA-256 F1325272A03F513C13E7EA9AA9E60766D8E63B4B4BF8592E6B679A8B7E2643FA with NumPy 2.4.6, Python 3.11.9 and single-thread BLAS settings.

## Scientific interpretation
For the linear-in-state discrete gradient map, each checkpoint promotion removes a signed error contribution d_t from residual r. Squared calibration error decreases by 2<r,d_t>-||d_t||^2, so choosing by individual norms can miss cancellation between steps. This identity is elementary algebra; its use here is a hypothesis, not a novelty claim. The held-out sensor objectives show directional improvements in this model, but they are related to calibration probes, and the result is not sufficient for generalization. Error metrics concern the discrete diffusion model, not accuracy relative to physical reality.

Existing QoI-preserving compression and adjoint compression research overlap materially. No external compressor implementation has been compared; no claim of superiority to MGARD, ZFP, or published techniques. No GPU computation, practical bandwidth gain, real sensor dataset, or nonlinear adjoint experiment tested. Next research only on fresh predeclared workloads if prior-art review justifies it.

## Reproduction
Run experiment.py then audit.py with Python 3.11 and NumPy 2.4.6, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. See protocol.md and raw results.json; audit.json is the separate check. Research retained locally. Earlier public GitHub repository visibility is unchanged; no new public repository or paid services.
