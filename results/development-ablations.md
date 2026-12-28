# Development Ablations

Date: 25 December 2026  
Split: development only, 48 cases. Held-out untouched. No extra API calls; existing Terra candidates reused.

| Variant | Correct | Safe reject | Silent corruption | Interpretation |
|---|---:|---:|---:|---|
| Naive stdlib | 20 | 1 | 27 | Unsafe baseline |
| Terra plain | 36 | 1 | 11 | LLM alone still corrupts |
| Terra plain + validator reject-on-disagreement | 47 | 1 | 0 | Validator converts silent corruption to correct/safe rejection |
| Terra plain + deterministic fallback | 48 | 0 | 0 | Fallback recovers remaining safe reject |
| Terra contract | 32 | 15 | 1 | Low corruption but 27 crashes |
| Terra contract + validator reject-on-disagreement | 32 | 16 | 0 | Validator removes last silent corruption; crashes remain safe rejects |
| Terra contract + deterministic fallback | 48 | 0 | 0 | Fallback recovers crash/safe-reject cases |
| Deterministic core alone | 48 | 0 | 0 | Strong comparator; pipeline v1 authority |

## Conclusion

The safeguard that matters is deterministic validation. Prompt contract alone reduced silent corruption but introduced truncation/crash failure. Validator reject-on-disagreement eliminated silent corruption in both Terra arms on development. Deterministic fallback maximised correctness, but because the deterministic core already solves development cases, this is not independent generalisation evidence.

Next: expand real-world-style cases and freeze variants before held-out evaluation. Report held-out silent corruption, safe reject, crash, cost, and latency separately.
