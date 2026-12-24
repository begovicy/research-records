# R001 — Decision-preserving selective observation refresh

Status: exploratory; not a publication or novelty claim.

Question: When an agent chooses between explicit numeric policies using stale but bounded shared observations, can it certify the same decision as a fully refreshed snapshot while paying for fewer observations? Can a cost-aware, pairwise margin strategy approach the exact hindsight minimum?

Related work to examine before any publication:
- Query minimization under stochastic uncertainty, https://www.sciencedirect.com/science/article/abs/pii/S0304397521005612
- Limits of optimization with explorable uncertainty, https://ir.cwi.nl/pub/28413/28413D.pdf
- Information Collection for Linear Programs with Uncertain Objective Coefficients, https://doi.org/10.1137/12086279X
- Explorable Uncertainty Meets Decision-Making in Logistics, https://link.springer.com/chapter/10.1007/978-3-030-88662-2_2
- Hierarchical Caching for Agentic Workflows, https://www.mdpi.com/2504-4990/8/2/30
- Cross-Layer Effect Continuity and Independent Runtime Observation for AI Agent Execution (Internet-Draft, not an adopted standard), https://datatracker.ietf.org/doc/draft-das-agent-cross-layer-continuity/

Known overlap: explorable uncertainty, optimal verification, robust optimization, dependency-aware invalidation. A simple application of these ideas is not new research. The experiment tests whether there is a meaningful remaining engineering opportunity; it cannot demonstrate global novelty.

Protocol fixed before first run:
- 600 deterministic synthetic cases, three regimes, 200 per regime (independent coefficients, strong shared factors, strong shared factors with near ties), 6 affine actions, 10 integer observations.
- Integer box bounds; one immutable snapshot per case. Query returns an exact value and costs 1–10 units. Tie goes to lowest action index.
- Full refresh baseline, separate score interval certificate + cost-weighted uncertainty greedy, pairwise shared-variable certificate + same greedy principle, pairwise shared-variable certificate + 3-point lookahead. All algorithms must stop only with a proven winner.
- For each returned certificate verify all box corners independently and compare to full-refresh winner. Compute the exact minimum hindsight cost over all 1024 subsets, using the shared-variable pairwise certificate; the oracle is not a deployable baseline.
- Record per-case cost, number of queries and certificate checks. Report mean cost, median cost, regret relative to oracle, zero-query cases, and failures separately for each regime. No wall-clock speed claim.
- Hold if any false certificate appears, or if there is no meaningful improvement over the stronger pairwise greedy baseline (predeclared threshold: >=15% lower average cost in two of three regimes for the lookahead variant). Passing is necessary but not sufficient for publication: external prior-art review and real workload are required.
- Do not alter the prior public repositories or publish this research unless authorized and independently justified.

Limitations: the affine scoring functions and guaranteed uncertainty bounds are provided, not inferred from an LLM. This experiment does not certify free-form reasoning, policy legitimacy, changing snapshots, or external side effects. Synthetic observations are not empirical production data.
