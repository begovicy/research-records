# R001 decision — HOLD / do not publish

The predeclared gate failed. The shared-variable certificate is mathematically useful but its underlying affine uncertainty and cost-aware query principles overlap with existing research on explorable uncertainty, robust optimization and verification. This is not a demonstrated new contribution.

Experiment completed: 600 synthetic instances, four methods, 2,400 independent certificate checks. Each returned winner was checked at all 1,024 box corners and against the fully observed snapshot. No incorrect certificate was observed; the integer pairwise bound is exact for the stated box model. This does not validate untrusted uncertainty bounds or live-world actions.

Mean observation cost (lower is better):

| Regime | Full refresh | Separate interval greedy | Pairwise greedy | Pairwise lookahead | Hindsight optimum |
|---|---:|---:|---:|---:|---:|
| Independent | 55.465 | 38.065 | 31.075 | 30.995 | 25.945 |
| Shared | 54.790 | 40.985 | 18.035 | 18.135 | 15.950 |
| Shared, near ties | 54.930 | 48.135 | 27.055 | 27.085 | 25.150 |

Lookahead cost reductions versus stronger pairwise greedy baseline: +0.257%, -0.554%, -0.111%. Zero regimes achieved the predeclared 15% reduction, whereas two were required. A favorable comparison against only full refresh or separate interval bounds would be misleading.

The larger reduction from shared-variable pairwise reasoning over full refresh is attributable in part to common-factor cancellation by construction. Query costs are synthetic units, not actual money, API savings, latency or energy. No real model/tool integration or comparative evaluation against published competing implementations. No publication, no claims of novelty or superiority, no edits to old repositories.

Reproduction: Python with NumPy 2.4.6; run experiment.py from this directory. Protocol and all per-case costs are in protocol.md and results.json. Seed 20261225. R001 is retained locally as a negative result rather than added to the GitHub portfolio.
