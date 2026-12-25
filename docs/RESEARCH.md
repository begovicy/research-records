# Detailed research evidence

Reproducible records of exploratory investigations, including negative findings. These are not released technologies, peer-reviewed papers, or claims of original inventions. R014 passed its restricted-model gate; R015 found a faster native baseline. R016 passed its restricted replay gate; see its decision for limitations. This repository is prepared separately from the earlier portfolio.

## Quick start ? verify the archived data-free experiments

Run commands from the repository root. Use Python 3.11 and an isolated environment. No data downloads, external APIs or account credentials are needed after installing the pinned dependency.

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_release.py
```

The verifier reruns R003 and R004 in temporary copies, compares their full parsed JSON results against the archive, and runs the independent R003 audit. The original files remain unchanged. This is a reproduction check, not a scientific success gate: both studies have negative results. Exact numerical reproduction was tested on Windows with Python 3.11.9 and NumPy 2.4.6; other platforms have not been verified. Individual real-data studies require the downloads and optional dependencies documented in their own protocols. No claim of a fully installable production product.

## R001 — Decision-preserving observation refresh

600 synthetic cases and 2,400 certificate checks. The proposed lookahead rule did not materially reduce cost compared with pairwise greedy selection. See [protocol](../studies/R001/protocol.md), [implementation](../studies/R001/experiment.py), [results](../studies/R001/results.json), and [decision](../studies/R001/decision.md).

## R002 — Budgeted environmental episode detection

Retrospective, causal partial-observation replay over 12 Beijing stations. At three queries per hour, the short-episode policy detected 295 of 744 complete short episodes; the original periodic schedule detected 335. The candidate did not meet its gate.

A post-hoc robustness extension now compares 768 periodic schedules (64 permutations and every phase at three budgets). At K=3, phase-averaged periodic recall is 42.44%, versus 39.65% for the candidate. The candidate beats 18 of 256 periodic schedules at this budget. Phase variation therefore matters, but does not reverse the original decision.

![Measured results](phase-robustness.png)

[Protocol](../studies/R002/protocol.md) · [Decision](../studies/R002/decision.md) · [Independent scoring audit](../studies/R002/audit.json) · [Phase protocol](../studies/R002/phase_protocol.md) · [Phase results](../studies/R002/phase_audit.json) · [Animation](phase-robustness.gif) · [MP4](phase-robustness.mp4)

## R003 and R004 ? Scientific checkpoint compression
R003's signed-error interaction selection reduced error against limited mixed-bit baselines, but failed its gate. R004 uses 72 fresh cases and stronger equal/sub-budget baselines, with 432 serialized-stream roundtrips. Uniform 10-bit and predictive coding outperform the candidate across all three model families. Neither is a claimed original technology. The forward diffusion model is synthetic and deterministic; no practical memory or speed improvement is established.

[Original experiment and decision](../studies/R003-adjoint-precision/decision.md) ? [R004 protocol](../studies/R004-predictive-compression-audit/protocol.md) ? [R004 decision](../studies/R004-predictive-compression-audit/decision.md) ? [Raw results](../studies/R004-predictive-compression-audit/results.json)

![Median gradient errors, measured on synthetic diffusion model](r004-comparison.png)

[GIF](r004-comparison.gif) ? [MP4](r004-comparison.mp4)

### Reproduce R003/R004
Set OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 before running:

    python studies/R003-adjoint-precision/experiment.py
    python studies/R003-adjoint-precision/audit.py
    python studies/R004-predictive-compression-audit/experiment.py
    python tools/tools_render_r004.py

## R005 ? Mixed-precision CPU solver pilot
Nine synthetic finite-difference systems, 180 timed solves. The condition-screened candidate passed manufactured-solution and backward-error checks but had a median speed ratio of 0.747 versus the fastest passing baseline. Gate failed. Actual CPU measurements, not real structural matrix data: both official download routes returned HTTP 403. See [protocol](../studies/R005-structural-solver-audit/protocol.md), [decision](../studies/R005-structural-solver-audit/decision.md), [raw results](../studies/R005-structural-solver-audit/results.json) and [audit](../studies/R005-structural-solver-audit/audit.json).

![Measured CPU speed ratios](r005-speed.png)

[GIF](r005-speed.gif) ? [MP4](r005-speed.mp4)

## R006/R007 ? Source acquisition and real network topology
R006 structural matrix acquisition failed; see [access record](../studies/R006-real-structural-validation/source-access.md). R007 instead uses three real public SNAP graphs to construct six shifted graph Laplacian systems. Manufactured RHS, 72 timed batches and 216 RHS solutions; the mixed-precision candidate passes accuracy checks but has a median speed ratio of 0.490 versus the best tested FP64 baseline. No novel method or physical accuracy claim. [Protocol](../studies/R007-network-laplacian/protocol.md) ? [Decision and reproduction](../studies/R007-network-laplacian/decision.md) ? [Results](../studies/R007-network-laplacian/results.json).

![R007 measured CPU speed ratios](r007-speed.png)

[GIF](r007-speed.gif) ? [MP4](r007-speed.mp4)

## R008/R008b ? Exact vector retrieval diagnostic
The initial eligibility gate failed (7,881 complete training windows instead of 8,192). R008b reduced the database to 7,680 before measuring retrieval. On 256 held-out Beijing pollutant windows, three quantization methods passed 5,898,240 interval checks and 1,536 top-k ranking checks. Block residual metadata did not beat the near-equal-budget 5-bit scalar reference: median exact rereads were 420 versus 126 (k=10), and 838.5 versus 390.5 (k=100). This is not a latency, memory or production ANN benchmark. [Initial decision](../studies/R008-certified-vector-retrieval/decision.md) ? [Amended protocol](../studies/R008b-certified-vector-retrieval/protocol.md) ? [Results](../studies/R008b-certified-vector-retrieval/results.json) ? [Decision](../studies/R008b-certified-vector-retrieval/decision.md).

![R008b actual reread counts](r008b-reads.png)

[GIF](r008b-reads.gif) ? [MP4](r008b-reads.mp4)

Reproduce: use the original R002/source.zip archive and run python studies/R008b-certified-vector-retrieval/experiment.py with one BLAS thread. The archived code accepts the R002 path; only its data-path fallback differs from the original experiment.

## R009 ? Causal uncertainty calibration on real environmental observations

204,315 historical next-hour predictions, seven methods and 144 evaluation groups. Fixed intervals reached 93.05% pooled coverage but just 70.39% in the worst group. The proposed shrinkage variant reaches 89.10% in the worst group, but its mean interval score is 0.466% worse than the best eligible baseline. The gate failed. This is descriptive historical replay, not a coverage guarantee or new conformal algorithm. [Protocol](../studies/R009-forecast-uncertainty/protocol.md) ? [Decision](../studies/R009-forecast-uncertainty/decision.md) ? [Results](../studies/R009-forecast-uncertainty/results.json) ? [Audit](../studies/R009-forecast-uncertainty/audit.json).

![R009 measured coverage and interval score](r009-coverage.png)

[GIF](r009-coverage.gif) ? [MP4](r009-coverage.mp4)

Run python studies/R009-forecast-uncertainty/experiment.py followed by python studies/R009-forecast-uncertainty/audit.py using the original R002/source.zip. Regenerate interval arrays locally; raw source and interval arrays are not tracked.

## Research continuity

See [CONTINUE.md](../CONTINUE.md) for the public research handoff. Negative results and incomplete studies are retained rather than replaced with unsupported success claims.

## R011 ? Causal delayed-feedback thermal forecasting
Two ETT transformer time series, 23,540 forecast origins and eight local methods. The residual-shrinkage candidate lost to the best baseline in all four cases. Independent target/metric audit checked 188,320 predictions; exact results reproduced. [Protocol](../studies/R011-delayed-thermal-forecast/protocol.md) ? [Decision](../studies/R011-delayed-thermal-forecast/decision.md) ? [Results](../studies/R011-delayed-thermal-forecast/results.json) ? [Audit](../studies/R011-delayed-thermal-forecast/audit.json).

![R011 measured MAE ratios](r011-mae.png)

[GIF](r011-mae.gif) ? [MP4](r011-mae.mp4)

Fetch the original data using the experiment's sources.json and run experiment.py followed by audit.py, as documented. Not a deployed safety or energy-efficiency technology.

## R012 ? Energy-limited household peak reduction

Six CoSSMic household grid-import time series; 1,631 held-out days, 9,786 policy-day records and 234,864 hourly checks. The conservative reserve policy failed its primary mean-peak improvement gate. Descriptively, it used less discharge energy and lowered P95 peaks compared with the median-scenario reference across all six households. This does not establish actual grid savings, battery degradation improvements or novelty. The modeled discharge-only resource is replenished separately each day. [Protocol](../studies/R012-peak-reserve/protocol.md) ? [Decision](../studies/R012-peak-reserve/decision.md) ? [Raw results](../studies/R012-peak-reserve/results.json) ? [Audit](../studies/R012-peak-reserve/audit.json).

![R012 measured trade-off](r012-tradeoff.png)

[GIF](r012-tradeoff.gif) ? [MP4](r012-tradeoff.mp4)

Download the source specified in R012-peak-reserve/sources.json, then run python studies/R012-peak-reserve/experiment.py and python studies/R012-peak-reserve/audit.py. Source and per-hour trajectory files are not tracked.

## R013 ? Missing-load-channel thermal forecast diagnostic

Two real ETT sites, four site/horizon cases, 64 artificial availability patterns and six methods. An affine coefficient representation stores 427 values compared with a 2,368-value mask-specific bank and attains comparable bank accuracy. It is nevertheless worse than the strongest simple baseline in all four cases; the advancement gate failed. This is an empirical coefficient-count tradeoff, not a new adaptive regression algorithm, actual memory measurement, or operational electrical safety result. [Protocol](../studies/R013-missing-load-forecast/protocol.md) ? [Decision](../studies/R013-missing-load-forecast/decision.md) ? [Raw metrics](../studies/R013-missing-load-forecast/results.json) ? [Audit](../studies/R013-missing-load-forecast/audit.json).

![R013 measured forecast errors and coefficient counts](r013-masks.png)

[GIF](r013-masks.gif) ? [MP4](r013-masks.mp4)

Use the ETT source files described in R011-delayed-thermal-forecast/sources.json. Run R013-missing-load-forecast/experiment.py, audit.py, then tools/tools_render_r013.py. Regenerate local prediction arrays; source data are not redistributed.

## R010 ? Local arithmetic-consistency selection pilot

Eight seeded GSM8K questions, two local model draws each. Independent arithmetic and outcome audit checked all 16 recorded responses. The arithmetic-consistency selector obtained 4 correct, 2 wrong and 2 abstentions; first draw obtained 4 correct, 3 wrong and 1 abstention. Four of ten arithmetically consistent draws were semantically wrong. Advancement gate failed. No novelty or general reliability claim. [Protocol](../studies/R010-arithmetic-verification/protocol.json) ? [Decision](../studies/R010-arithmetic-verification/decision.md) ? [Metrics](../studies/R010-arithmetic-verification/progress.json) ? [Audit](../studies/R010-arithmetic-verification/audit.json).

![R010 observed selector outcomes](r010-selection.png)

[GIF](r010-selection.gif) ? [MP4](r010-selection.mp4)

Follow the study's reproduction instructions; exact source and model digests are recorded. Source questions and model-generated raw text are excluded from the archive.

## R014 ? Offline storage peak-cap research prototype

72 real-load scenarios; 648 timed solver calls. Vector prefix-envelope feasibility + bisection matched the LP objective within 8.13e-8 kW, with a 2.69x median speed ratio against the fastest tested scalar/HiGHS reference on 168/720-hour horizons. The 24-hour median did not improve. This restricted-model gate passed, warranting independent validation. Threshold optimization is established prior art; no novelty or production claim. [Study and CLI usage](../studies/R014-storage-cap-certificate/README.md) ? [Protocol](../studies/R014-storage-cap-certificate/protocol.md) ? [Decision](../studies/R014-storage-cap-certificate/decision.md) ? [Raw metrics](../studies/R014-storage-cap-certificate/results.json) ? [Audit](../studies/R014-storage-cap-certificate/audit.json).

![Measured R014 speed ratios](r014-storage-cap.png)

[GIF](r014-storage-cap.gif) ? [MP4](r014-storage-cap.mp4)

## R015 ? Independent storage solver validation against a native reference

36 offline cases on a separate measured household dataset (UCI), 540 timed calls, and 108 saved schedules independently audited. All objective and constraint checks passed. The R014 NumPy method did not retain its speed advantage against an optimized Rust scalar implementation: the pooled 168/720-hour median fastest-reference/NumPy ratio was 0.1311x. R015 fails its advancement gate. This is a restricted offline numerical comparison, not a new storage algorithm or operational energy claim. [Protocol](../studies/R015-native-storage-validation/protocol.md) ? [Decision](../studies/R015-native-storage-validation/decision.md) ? [Results](../studies/R015-native-storage-validation/results.json) ? [Audit](../studies/R015-native-storage-validation/audit.json).

![R015 measured native-reference timing ratios](r015-native.png)

[GIF](r015-native.gif) ? [MP4](r015-native.mp4)

See the R015 decision for source attribution, native compilation and reproducibility instructions. The original source and compiled binary are deliberately not tracked.

## R016 ? Robust peak-cap reserve replay

36 previously verified measured household windows with artificial demand envelopes; 216 scenarios, 432 causal schedules, 131,328 schedule-hour checks and 252 LP references. The restricted numerical gate passed: median modeled charging reduction 23.51% versus maximal-SOC greedy (180 non-upper traces). The reduction is explained by lower surplus terminal SOC, not physical efficiency; both policies meet the same minimum terminal SOC. No real forecast accuracy, cost savings, deployment or algorithmic novelty is established. [Runnable standard-library prototype](../studies/R016-robust-storage-reserve/README.md) ? [Protocol](../studies/R016-robust-storage-reserve/protocol.md) ? [Decision](../studies/R016-robust-storage-reserve/decision.md) ? [Results](../studies/R016-robust-storage-reserve/results.json) ? [Audit](../studies/R016-robust-storage-reserve/audit.json).

![R016 measured modeled charging comparison](r016-reserve.png)

[GIF](r016-reserve.gif) ? [MP4](r016-reserve.mp4)

## R017 ? Day-ahead demand-envelope calibration

Six CoSSMic grid-import series, 1,019 holdout days, 6,114 forecast envelopes, 146,736 hourly comparisons, 42 independent LP spot checks. None of the six methods met all coverage and cap adequacy gates. Rolling scaled calibration reached 89.30% full-day coverage and 99.21% retrospective cap adequacy, with greater excess cap than rolling simple references. HOLD. [Protocol](../studies/R017-day-ahead-envelope/protocol.md) ? [Decision](../studies/R017-day-ahead-envelope/decision.md) ? [Results](../studies/R017-day-ahead-envelope/results.json) ? [Audit](../studies/R017-day-ahead-envelope/audit.json).

![Measured joint-day coverage and cap excess](r017-envelope.png)

[GIF](r017-envelope.gif) ? [MP4](r017-envelope.mp4)

## R018 ? Australian regional demand calibration

Five independent regional demand histories relative to R017, 6,018 held-out state-days, seven methods and 2,022,048 audited half-hour bounds. Dynamic-scale feedback passed reliability eligibility but had a 17.13% larger upper margin than the best eligible fixed-scale feedback reference; HOLD. Twenty-two negative training measurements in Tasmania were retained under a documented source-eligibility amendment. No physical dispatch, novelty or cost-saving claim. [Protocol](../studies/R018-australian-demand-calibration/protocol.md) ? [Amendment](../studies/R018-australian-demand-calibration/amendment.md) ? [Decision](../studies/R018-australian-demand-calibration/decision.md) ? [Results](../studies/R018-australian-demand-calibration/results.json) ? [Audit](../studies/R018-australian-demand-calibration/audit.json) ? [Fresh-copy validation](../studies/R018-australian-demand-calibration/fresh-release-validation.json).

![Measured joint coverage and normalized margins](r018-calibration.png)

[GIF](r018-calibration.gif) ? [MP4](r018-calibration.mp4)

## Reproduce

Python 3.11 and NumPy 2.4.6. The source data archive is deliberately not tracked. Download the Beijing Multi-Site Air Quality dataset from UCI, DOI [10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G), and put the original zip at studies/R002/source.zip. The experiment verifies its SHA-256 before loading. Dataset attribution and terms are in the R002 protocol. The project license covers our code and not third-party data.

    python -m pip install -r requirements.txt
    python studies/R001/experiment.py
    python studies/R002/experiment.py
    python studies/R002/audit.py
    python studies/R002/phase_audit.py
    python tools/tools_render.py

Rendering additionally requires Pillow and FFmpeg. Test data were already examined before the phase audit; it is a descriptive robustness check, not independent external validation. The event definition is based on training-set quantiles, not health guidance. The physical sensor network was not deployed. No claim of clinical utility, actual energy savings, or global novelty.

Prior art includes [Yau et al., 2010](https://doi.org/10.1145/1824766.1824774), [Adaptive Sampling for Urban Air Quality, 2017](https://doi.org/10.3390/s17112531), and [Improving Temporal Coverage](https://pmc.ncbi.nlm.nih.gov/articles/PMC3291947/). These are related studies, not implementations reproduced in this archive.
