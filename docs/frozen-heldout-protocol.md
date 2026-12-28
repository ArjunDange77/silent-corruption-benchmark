# Frozen Held-Out Protocol

Frozen: 25 December 2026, before held-out generation/scoring.

Variants: Terra plain; plain+validator reject-on-disagreement; plain+deterministic fallback; validation-assisted pipeline/deterministic core. Contract held-out not run in this frozen evaluation due budget and known truncation/crash weakness.

Settings: GPT-5.6 Terra, plain prompt, one independent call per held-out case, sample 0, medium reasoning, 4096 max output tokens, zero manual fixes, no retries for bad code/truncation. Score once. No tuning based on held-out failures and re-reporting same set as unseen.
