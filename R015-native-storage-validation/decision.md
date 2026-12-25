# R015 ? HOLD: native reference falsifies acceleration advantage

Independent UCI household demand data, 2,075,259 timestamped minute records; 34,085 complete nonnegative hourly averages. 36 restricted offline cases, 540 timed calls, 164,160 timed schedule-hour checks. Independent audit checked 108 saved schedules, 32,832 schedule-hour records and 5,448 distinct source hours.

| Horizon | Cases | Median speed ratio (fastest reference / NumPy) | Minimum |
|---|---:|---:|---:|
| 24 h | 12 | 0.1063x | 0.0980x |
| 168 h | 12 | 0.1139x | 0.0947x |
| 720 h | 12 | 0.1513x | 0.1045x |

All objective and feasibility checks passed; maximum LP peak objective discrepancy 1.50164813e-07 kW; maximum constraint residual 9.50350909e-14. The 168/720-hour pooled median ratio was 0.1311x, minimum 0.0947x. The compiled Rust scalar reference wins every case. R014's comparison to interpreted Python and HiGHS was valid for its tested workload, but does not establish speed superiority over optimized native code. The predeclared advancement gate failed. Native recurrence is an implementation reference, not an invention.

Input is one measured household's minute-average active power, aggregated into hourly means; no real battery, grid control, price, tariff, degradation, or energy savings measured. Perfect foresight, constant efficiency, symmetric power, no export; timing on one Windows machine, Rust 1.100.0 -O, five interleaved repetitions, not independently timed a second time. Earlier studies are unchanged. No production certification or novelty claim.

Reproduce: download the original UCI source zip from sources.json into this directory; Python 3.11, NumPy 2.4.6, SciPy 1.16.3 and Rust toolchain with Windows linker; run rustc --crate-type cdylib -O --edition=2021 native.rs -o native.dll, then python experiment.py and python audit.py in a fresh copy. The experiment refuses to overwrite results.json. The archived source and schedule hashes are recorded; raw dataset and binary files are not redistributed. Cite Hebrail & Berard, UCI, https://doi.org/10.24432/C58K54 (CC BY 4.0).
