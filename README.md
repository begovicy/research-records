# BEGOVIC / Research Records

Reproducible records of exploratory investigations, including negative findings. These are not released technologies, peer-reviewed papers, or claims of original inventions. Both candidates failed their predeclared advancement gates. This repository is prepared separately from the earlier portfolio.

## R001 — Decision-preserving observation refresh

600 synthetic cases and 2,400 certificate checks. The proposed lookahead rule did not materially reduce cost compared with pairwise greedy selection. See [protocol](R001/protocol.md), [implementation](R001/experiment.py), [results](R001/results.json), and [decision](R001/decision.md).

## R002 — Budgeted environmental episode detection

Retrospective, causal partial-observation replay over 12 Beijing stations. At three queries per hour, the short-episode policy detected 295 of 744 complete short episodes; the original periodic schedule detected 335. The candidate did not meet its gate.

A post-hoc robustness extension now compares 768 periodic schedules (64 permutations and every phase at three budgets). At K=3, phase-averaged periodic recall is 42.44%, versus 39.65% for the candidate. The candidate beats 18 of 256 periodic schedules at this budget. Phase variation therefore matters, but does not reverse the original decision.

![Measured results](docs/phase-robustness.png)

[Protocol](R002/protocol.md) · [Decision](R002/decision.md) · [Independent scoring audit](R002/audit.json) · [Phase protocol](R002/phase_protocol.md) · [Phase results](R002/phase_audit.json) · [Animation](docs/phase-robustness.gif) · [MP4](docs/phase-robustness.mp4)

## Reproduce

Python 3.11 and NumPy 2.4.6. The source data archive is deliberately not tracked. Download the Beijing Multi-Site Air Quality dataset from UCI, DOI [10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G), and put the original zip at R002/source.zip. The experiment verifies its SHA-256 before loading. Dataset attribution and terms are in the R002 protocol. The project license covers our code and not third-party data.

    python -m pip install -r requirements.txt
    python R001/experiment.py
    python R002/experiment.py
    python R002/audit.py
    python R002/phase_audit.py
    python tools_render.py

Rendering additionally requires Pillow and FFmpeg. Test data were already examined before the phase audit; it is a descriptive robustness check, not independent external validation. The event definition is based on training-set quantiles, not health guidance. The physical sensor network was not deployed. No claim of clinical utility, actual energy savings, or global novelty.

Prior art includes [Yau et al., 2010](https://doi.org/10.1145/1824766.1824774), [Adaptive Sampling for Urban Air Quality, 2017](https://doi.org/10.3390/s17112531), and [Improving Temporal Coverage](https://pmc.ncbi.nlm.nih.gov/articles/PMC3291947/). These are related studies, not implementations reproduced in this archive.
