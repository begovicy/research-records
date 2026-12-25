# R016 ? Box-bounded storage reserve planner

A small runnable, dependency-free Python diagnostic for hourly nonnegative demand, asymmetric charge/discharge limits, fixed 95% conversion efficiencies, and a specified minimum final state of charge. Given an upper demand envelope known before the replay, it computes a robust modeled peak cap and backward reserves, then simulates a causal minimum-reserve policy using the current observed load.

**Not for hardware control, live grid operation, financial savings estimates or operational safety decisions.** The envelope must actually bound demand for the mathematical feasibility argument to apply. The prototype rejects out-of-envelope replay inputs. Numeric feasibility is checked with tolerances. The model excludes time-varying efficiencies, export, tariffs, self-discharge and degradation.

## Run the prototype

Python 3.11; no third-party package required for the solver and unit tests.

    python -m unittest -v test_reserve.py
    python reserve.py example.csv --capacity-kwh 4 --charge-power-kw 2 --discharge-power-kw 2 --initial-kwh 1.2 --terminal-kwh 2.8 --output example-output.json

Run from this study directory. CSV columns: upper_kw,actual_kw. Each row is one hour; both values are nonnegative and finite, actual must not exceed upper. The output is a JSON plan (cap, reserve values, parameters) and replay (charge, discharge, SOC and grid power). Existing outputs are not overwritten.

## Reproduce the research comparison

Install NumPy 2.4.6 and SciPy 1.16.3 in a dedicated environment. First reproduce R015's source and schedules as described in its decision. Keep the original source.zip and generated schedules.npz in the sibling R015 directory. R016 checks their hashes against the R015 manifest and audit. The raw dataset and generated trajectory arrays are not distributed.

    python experiment.py
    python audit.py

Use a fresh copy without pre-existing generated result files; the experiment intentionally refuses to overwrite archived result records. See [protocol](protocol.md), [decision](decision.md), [results](results.json), [audit](audit.json), [CLI validation](cli-validation.json) and [post-hoc interpretation](posthoc.json).

The 23.5% median modeled charging reduction compares to a maximal-SOC greedy reference, with an identical minimum (not identical final) SOC. It arises from lower surplus final energy; it is not physical efficiency or bill savings. The real UCI source measurements are attributed in R015; uncertainty traces are synthetic. No new robust-control algorithm is claimed.
