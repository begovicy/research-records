# R009 ? HOLD; subgroup coverage matters

204,315 historical next-hour prediction cases from 12 monitoring sites; seven methods, 1,430,205 saved intervals and 144 site/season/forecast-level strata independently audited.

| Method | Coverage | 10th percentile group coverage | Worst group coverage | Mean interval score |
|---|---:|---:|---:|---:|
| fixed | 93.047% | 83.805% | 70.390% | 86.1095 |
| rolling_raw | 90.163% | 77.409% | 73.402% | 82.9475 |
| rolling_norm | 89.984% | 86.063% | 84.121% | 75.3661 |
| rolling_group | 90.204% | 89.322% | 87.619% | 75.5668 |
| aci_station | 90.000% | 86.133% | 83.807% | 74.9269 |
| aci_group | 90.013% | 89.475% | 88.762% | 76.1821 |
| shrink_aci | 90.003% | 89.460% | 89.099% | 75.2759 |

Fixed calibration achieved 93.05% pooled coverage but just 70.39% in the worst evaluated group. The clipped group ACI-style and shrinkage variants show better worst-group coverage, but the proposed shrinkage method's mean interval score (75.2759) is 0.466% worse than the best eligible reference, station ACI-style (74.9269). Gate required at least 5% improvement and failed. No published conformal theorem is claimed for these heuristics. The subgroup minimum is descriptive, not a population guarantee.

The audit independently aligned saved targets and strata with source observations and recomputed interval metrics. One station passed a prefix invariance test; this is not an independent reimplementation of the calibration method. The historical Beijing archive was used previously in other investigations, so this is not external generalization. One-hour persistence baseline; no health threshold, forecast deployment, real-world risk reduction, or comparison to original SPCI/SAOCP/MVP implementations. No novelty claim.

Reproduce: Python 3.11, NumPy 2.4.6; original UCI archive at sibling R002-episodic-monitoring/source.zip or R002/source.zip (hash verified). Run python R009-forecast-uncertainty/experiment.py then python R009-forecast-uncertainty/audit.py. Original interval arrays are retained in the workspace but not distributed in the Git archive; regenerate them before running the audit. Source DOI 10.24432/C5RK5G, CC BY 4.0. Result SHA256: cadfd669d351c3b38526111df438644f1d8e4032463235a791465623b8200cd1.
