# R007 ? HOLD: real graph topology, manufactured solves

72 timed batches / 216 right-hand sides, six derived SPD systems. Every candidate batch passed independent edge-flux residual and manufactured-solution checks. Median speed ratio 0.490322; target 1.20; gate failed.

| Graph | Shift | Nodes | Unique nonloop edges | Best baseline | Mixed ms | Speed ratio |
|---|---:|---:|---:|---|---:|---:|
| email-Eu-core | 0.01 | 1005 | 16064 | jacobi64 | 21.783 | 0.6376 |
| email-Eu-core | 0.0001 | 1005 | 16064 | jacobi64 | 25.588 | 0.6087 |
| facebook_combined | 0.01 | 4039 | 88234 | jacobi64 | 363.253 | 0.5281 |
| facebook_combined | 0.0001 | 4039 | 88234 | lu64 | 436.920 | 0.4526 |
| ca-GrQc | 0.01 | 5242 | 14484 | lu64 | 211.060 | 0.4299 |
| ca-GrQc | 0.0001 | 5242 | 14484 | lu64 | 573.535 | 0.1555 |

The matrices are constructed from public SNAP edge lists; right-hand sides are manufactured. No real engineering stiffness matrices or measured physical solutions. No privacy or identity analysis. The candidate uses known mixed-precision iterative refinement techniques and is slower than the fastest tested FP64 solver in all systems. The comparison does not establish global novelty or superiority to published methods. Timing is specific to this CPU, not a GPU/energy benchmark. Three repetitions, one machine, no independent rerun; accuracy checked by edge accumulation. The separate audit verifies aggregation only.

Reproduce from repo root: install scipy==1.16.3 into R005-structural-solver-audit/_deps (NumPy 2.4.6 and Python 3.11); fetch each sources.json URL to R007-network-laplacian/data/<name>.txt.gz. The experiment verifies SHA-256 before using the file. Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, MKL_NUM_THREADS=1; run python R007-network-laplacian/experiment.py. Runtime varies. Original result SHA-256: 995426c1a7226e387073481524ca15207199c0058f0500bfb81b755d275fc33a.

Sources: https://snap.stanford.edu/data/email-Eu-core.html ; https://snap.stanford.edu/data/ego-Facebook.html ; https://snap.stanford.edu/data/ca-GrQc.html . Cite original papers listed in protocol.md and SNAP. Raw files are not redistributed.
