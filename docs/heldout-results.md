# Held-Out Results

Date: 25 December 2026  
Cases: 24 frozen held-out cases, scored once after freezing variants. GPT-5.6 Terra plain estimated API cost: $0.614.

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Terra plain | 15/24 | 0 | 9 |
| Plain + validator reject-on-disagreement | 21/24 | 3 | 0 |
| Plain + deterministic fallback | 18/24 | 0 | 6 |
| Validation-assisted pipeline / deterministic core | 18/24 | 0 | 6 |

Terra plain status: 19 accepted, 5 explicit rejects, 0 crashes.

Interpretation: held-out generalisation is weaker than development. Deterministic core alone silently corrupted 6 held-out cases, so development perfection did not generalise. The safest variant was plain+validator reject-on-disagreement: disagreement between LLM candidate and deterministic validator converted potential silent corruption into safe rejection, yielding 0 silent corruption with 3 safe rejects.

Do not tune on these held-out failures and re-report the same set as unseen. Future improvements need a new held-out/expansion set.
