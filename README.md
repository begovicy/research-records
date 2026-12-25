<p align="center">
  <img src="docs/banner.svg" alt="BEGOVIC Research ? Open experiments, reproducible evidence" width="100%">
</p>

# BEGOVIC Research

Open scientific and engineering experiments, with reproducible code, explicit evaluation criteria, independent checks and honest records of failures.

[Research catalogue](studies/README.md) ? [Detailed evidence](docs/RESEARCH.md) ? [Reproduce results](#quick-start) ? [Validation report](docs/verification.json) ? [MIT license](LICENSE)

## Featured runnable prototypes

| Study | Capability | Evidence |
| :--- | :--- | :--- |
| **[Storage reserve planner](studies/R016-robust-storage-reserve/README.md)** | Robust peak-cap replay with asymmetric power limits and a known demand envelope. Standard-library Python. | [Decision](studies/R016-robust-storage-reserve/decision.md) ? [Tests](studies/R016-robust-storage-reserve/test_reserve.py) |
| **[Offline peak-cap solver](studies/R014-storage-cap-certificate/README.md)** | Constant-efficiency storage optimization with perfect foresight. | [Decision](studies/R014-storage-cap-certificate/decision.md) ? [Native baseline validation](studies/R015-native-storage-validation/decision.md) |

<p align="center">
  <img src="docs/r016-reserve.png" alt="R016 measured simulation comparison, not field savings" width="49%">
  <img src="docs/r015-native.png" alt="R015 performance comparison with compiled native reference" width="49%">
</p>

**Evidence, not marketing:** R014 passed its restricted benchmark, but R015 found a substantially faster compiled baseline. R016 passed its modeled reserve gate; reduced charging reflects lower surplus terminal state of charge, not established real electricity savings. R017 tested the reserve planner with chronologically calibrated demand envelopes: none of six methods met all coverage requirements. R018's regional-demand experiment also reproduced its archived numerical results exactly; [validation](studies/R018-australian-demand-calibration/fresh-release-validation.json). None of these studies establishes a novel algorithm or production-ready controller.

## Research programme

| Area | Studies |
| :--- | :--- |
| Energy & infrastructure | R011?R018 |
| Environmental monitoring & forecasting | R002, R009 |
| Numerical computing & verification | R001, R003?R007 |
| Retrieval & AI reliability | R008, R008b, R010 |

Explore all 19 study records in the **[research catalogue](studies/README.md)**. Each entry links to its protocol, decision and available evidence. Negative results remain part of the record.

## Quick start

Python 3.11 recommended. From a fresh checkout:

    python -m venv .venv

Activate the environment (Windows PowerShell: `.venv/Scripts/Activate.ps1`; macOS/Linux: `source .venv/bin/activate`), then:

    python -m pip install -r requirements.txt
    python verify_release.py

The verification command reproduces two data-free synthetic studies and checks the R003 audit without rewriting historical records. This is not a full-suite or production-readiness guarantee. Individual real-data studies document additional datasets, dependencies and procedures.

Try the standard-library reserve prototype:

    cd studies/R016-robust-storage-reserve
    python -m unittest -v test_reserve.py
    python reserve.py example.csv --capacity-kwh 4 --charge-power-kw 2 --discharge-power-kw 2 --initial-kwh 1.2 --terminal-kwh 2.8 --output example-output.json

The prototype runs on simulated hourly inputs, not hardware. Output files are not overwritten.

## Repository structure

    studies/           Protocols, source code, decisions and evidence
    docs/              Detailed research reports, plots and animations
    tools/             Reproducible figure and video generation
    verify_release.py  Isolated reproduction checks
    CONTINUE.md        Public research handoff

## Research standards

Define hypotheses and failure criteria before comparison. Retain competing methods and negative outcomes. Record source hashes, constraints and limits. Validate code and distinguish mathematical results from physical deployment. Source datasets and generated private trajectories remain outside the public archive; use each study's documented source and terms. The MIT license applies to original repository code, not third-party datasets.

See [research evidence](docs/RESEARCH.md) and [continuity notes](CONTINUE.md).
