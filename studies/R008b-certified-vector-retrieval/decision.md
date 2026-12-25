# R008b ? HOLD: higher scalar precision beats block residual metadata

7,680 historical 384-dimensional pollutant windows, 256 held-out queries, k=10 and k=100. 5,898,240 interval checks across three methods and 1,536 exact top-k ranking checks completed without observed violations. Packed codes round-tripped and index payload accounted for per vector.

| Method | Index bytes/vector | Median exact rereads k=10 | Median exact rereads k=100 |
|---|---:|---:|---:|
| Global 4-bit | 204 | 500 | 939.5 |
| Global 5-bit | 252 | 126 | 390.5 |
| Block 4-bit | 248 | 420 | 838.5 |

Candidate versus equal/sub-budget global5 comparator: 3.33x as many rereads at k=10 and 2.15x at k=100. It improves over global4, but global4 is cheaper. Gate failed. Existing block-vector lower bounds and filter/refine search are established. No novelty or production ANN superiority claim. The reference database of exact original FP64 vectors must still be retained. Packed representation was generated and round-tripped, but no memory usage, disk I/O, throughput, latency or power was benchmarked. Real Beijing observations were transformed into windows; not learned AI embeddings. Overlapping windows and one dataset limit generalization. The numerical guard passed these tests but is not a formal floating-point guarantee. Upper-order stopping count is an analytical diagnostic only.

R008 had insufficient complete windows; R008b changed the sample size before any retrieval performance was measured. Both protocols preserved. Reproduce with NumPy 2.4.6, Python 3.11, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. Place original UCI Beijing archive (DOI 10.24432/C5RK5G) in sibling R002-episodic-monitoring/source.zip for original workspace; in research-records use R002/source.zip via a documented path adjustment or copy into the expected location. No third-party data redistributed.
