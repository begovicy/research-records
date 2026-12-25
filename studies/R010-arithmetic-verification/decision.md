# R010 ? Arithmetic-consistency selection: HOLD

A small, preregistered local-model pilot: 8 seeded GSM8K test cases, 2 draws each, qwen2.5-coder:7b, exact recorded model digest and Ollama version in protocol.json. Same draws used for all four selectors. No hosted inference. The independent recursive-descent rational-arithmetic audit reproduced the primary AST-based analysis of all saved outputs.

| Selector | Correct | Wrong | Abstained |
|---|---:|---:|---:|
| First draw | 4 | 3 | 1 |
| First parseable | 4 | 3 | 1 |
| Two-draw agreement | 2 | 1 | 5 |
| Arithmetic-consistent | 4 | 2 | 2 |

The candidate eliminated one wrong selected answer relative to first draw without increasing correct answers. Of 10 arithmetically consistent draws, 6 were correct and 4 wrong. Arithmetic correctness is not semantic correctness. Three numeric answers could not be parsed; the primary reason label invalid_json also covers invalid numeric formats, not necessarily malformed JSON. The preregistered advancement gate failed. No discovery, reliability guarantee, benchmark-wide performance estimate or superiority claim. Only eight test questions, potentially present in training data; no independent inference rerun or newer held-out dataset. The equal-draw baselines are local selectors, not reproductions of published verifiers or Program of Thoughts.

Prior art: GSM8K and calculator-based verification (https://arxiv.org/abs/2110.14168), Program of Thoughts (https://arxiv.org/abs/2211.12588; https://github.com/TIGER-AI-Lab/Program-of-Thoughts), self-consistency (https://arxiv.org/abs/2203.11171), and related numeric-comparison correction patent US12670149 (https://patents.justia.com/patent/12670149). This is preliminary related-work screening, not patent clearance or a novelty determination.

Reproduction: Python 3.11 standard library, existing local Ollama 0.33.3 and exact model digest from protocol.json. Download the original test.jsonl from source.json, verify SHA-256, and place it alongside the scripts. In a fresh study copy without draws/ or progress.json, run python experiment.py --max-new 4 four times; then python audit.py. The runner locks the study directory and checkpoints each draw. Do not remove a lock while another process is running. Model generation is not guaranteed bitwise reproducible even with the recorded seeds. The historical raw model responses and source questions remain local; they are not included in the publication archive. The recorded aggregate audit is from those actual saved outputs; to repeat the audit with freshly generated draws, use a separate study copy and retain originals. The current audit asserts agreement with the recorded HOLD gate, so a changed result must be investigated rather than silently overwritten.
