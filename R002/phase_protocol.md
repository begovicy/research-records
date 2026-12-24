# R002-A — sensitivity to arbitrary periodic schedule phase

Post-hoc robustness extension, not a new held-out experiment. R002 has already seen the test data.

The original round-robin grouping and start phase were arbitrary. We will enumerate all starting phases for each of 64 seeded permutations of the 12 station indices, for K=2,3,6. Compare the distribution of short episode recall against the frozen adaptive method. Report minimum, median, maximum and phase-averaged recall, without selecting a favorable phase as the baseline. Also verify the exact discrete uniform-phase result: with N/K equally spaced phases and event length d, the chance of at least one sample is min(1,d/(N/K)), regardless of station and event start. This is elementary periodic scheduling, not a novel theorem. Since events are complete runs of known high readings, an attempted sample inside a scored event is always valid in this replay. This bound is not a deployment guarantee if measurement fails, event timing adapts to the schedule, or resources are unequal.

Goal: make the earlier negative result less sensitive to an arbitrary station order, and quantify the appropriate randomized-phase comparator. No superiority or novelty claim. No refitting, no changed thresholds, no new algorithm selection.
