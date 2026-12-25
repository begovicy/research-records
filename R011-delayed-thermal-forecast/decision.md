# R011 ? HOLD: delayed-feedback residual correction

Two real ETTh datasets, four site/horizon combinations, 23,540 forecast origins, eight methods and 188,320 audited predictions.

| Site | Horizon (h) | Best reference | Reference MAE | Candidate MAE | Candidate change | P90 ratio |
|---|---:|---|---:|---:|---:|---:|
| ETTh1 | 6 | rolling90 | 0.99579 | 1.00697 | -1.123% | 1.0009 |
| ETTh1 | 24 | persist | 1.63239 | 1.76898 | -8.367% | 1.0477 |
| ETTh2 | 6 | global | 2.59591 | 2.60948 | -0.523% | 0.9869 |
| ETTh2 | 24 | persist | 3.18052 | 3.42821 | -7.788% | 1.0540 |

None of the four combinations met the 5% improvement gate. The ETTh2 24-hour p90 ratio also exceeded 1.05. Hold the candidate; no new technology or production safety claim. The two daily seasonal forecasts at horizon 24 coincide with persistence by construction. The regularization and backbone are selected on a separate validation period; the test correction only consumes matured residuals. The single prefix-invariance audit passed, and an independent audit checked target alignment and metrics, not a separate implementation of all models. Exact results SHA256 reproduced: b1a7cb971a06487e2649e9d5225016c228c4c448aad13b96f2b21ff75341b12f.

Prior work already covers online delayed feedback and transformer thermal prediction: PROCEED KDD 2025 (https://github.com/SJTU-DMTai/OnlineTSF), PADRE IJCAI 2026 (https://ijcai.org/proceedings/2026/503), EPOC preprint (https://arxiv.org/abs/2609.30929), EP2941674B1 (https://patents.google.com/patent/EP2941674B1/en), and Fang et al. 2025 (https://doi.org/10.1016/j.ijepes.2025.111170). Literature and patent screening was preliminary, not a claim of freedom to operate. Published implementations were not reproduced. The experiment only compares local baselines. Data: Zhou et al., ETT dataset, Informer AAAI 2021; https://github.com/zhouhaoyi/ETDataset.

Reproduce: Python 3.11 / NumPy 2.4.6, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. Fetch sources.json URLs into data/<name>.csv; source hashes checked by experiment.py. Run python experiment.py and python audit.py. Raw third-party data and prediction arrays remain local; regenerate predictions for audit.
