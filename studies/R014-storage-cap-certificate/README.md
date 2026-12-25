# Offline storage peak-cap prototype

Compute an approximate minimum grid-import cap for a restricted, perfectly known, hourly demand profile and constant-efficiency battery. This is a research prototype, not a deployed controller or a novel algorithm claim. The schedule maximizes reachable SOC at the proposed cap; it does not minimize throughput or cost.

## Standalone use

Python 3.11, NumPy 2.4.6. Create and activate a virtual environment, then:

    python -m pip install numpy==2.4.6
    python solve.py example.csv --capacity-kwh 2 --power-kw 1 --output demo-result.json

The CSV contains one column demand_kw (hourly nonnegative average power in kW, exactly one hour per row). Output includes peak_cap_kw and arrays of grid_kw, charge_kw, discharge_kw, soc_kwh. The example is synthetic. Default efficiencies are 0.95 and initial and minimum terminal SOC are half capacity. Optional --initial-kwh and --terminal-kwh must satisfy 0 <= terminal <= initial <= capacity. No overwrite of existing output. Fixed numerical tolerances are empirical; not a rigorous floating-point proof.

## Reproduce the experiment

From this study directory, place the exact OPSD CSV described in ../R012-peak-reserve/sources.json as ../R012-peak-reserve/source.csv. Check source hash and attribution. Install scipy==1.16.3 alongside numpy==2.4.6. Run in a separate copy with no preexisting results.json, audit.json, schedules.npz or prototype-validation.json:

    python experiment.py
    python audit.py
    python test_solve.py

Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, MKL_NUM_THREADS=1 for the recorded timing configuration. Runtime results vary; do not expect bitwise timing reproduction or guaranteed pass of the timing gate. The independent audit checks the saved schedules and measurements, not independently timed runs. Use the recorded original result files for historical evidence. Do not distribute the raw dataset or raw schedules with the archive. Plot rendering requires Pillow and FFmpeg and runs from repository root using python tools/tools_render_r014.py.

## Evidence and limitations

See protocol.md, decision.md, results.json, audit.json and prototype-validation.json. 72 cases and 648 timed solver calls; the restricted-model gate passed. Existing storage optimization and threshold methods predate this study. Follow-up: [R015 independent validation](../R015-native-storage-validation/decision.md) tested a separate measured load dataset and a compiled Rust scalar reference. The earlier speed advantage did not survive that comparison. No production or real-world impact claim.
