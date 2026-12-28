# Real-World Expansion Results

Date: 25 December 2026  
Cases: 36 synthetic realistic cases, 18 accept / 18 reject. Frozen held-out untouched.

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| GPT-5.6 Terra plain | 19/36 | 3 | 14 |
| Terra plain + validator reject-on-disagreement | 30/36 | 6 | 0 |
| Terra plain + deterministic fallback | 36/36 | 0 | 0 |
| Validation-assisted pipeline | 36/36 | 0 | 0 |

Terra plain status: 26 accepted, 8 explicit rejects, 2 crashes. Estimated API cost: $0.874.

Silent-corruption cases included invalid email, mixed currencies, ambiguous date, impossible age, footer total, NaN handling, infinity score, comment/title row, duplicate inventory rows changed, repeated header, invalid balance, multi-character delimiter, missing header, and null-token handling.

Interpretation: on realistic expansion cases, unaided LLM-generated cleaning code silently corrupted 14/36 files. Deterministic validation eliminated silent corruption; fallback recovered correctness. This strengthens the central claim, while held-out evaluation remains the frozen generalisation test.
