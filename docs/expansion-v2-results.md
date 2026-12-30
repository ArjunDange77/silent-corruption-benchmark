# Expansion v2 results — scored once, 28 Dec 2026

Frozen protocol: `expansion-v2-freeze-record.md`. Manifest SHA-256
`ccb544185fd1ff6409da49f1cc02bbf38d62ef53e16f83f20d7b765790359392`.
48 cases, 24 accept / 24 must-reject. GPT-5.6 Terra plain, sample 0,
medium reasoning, 4,096 max output tokens, zero manual fixes.
Validator: deterministic `pandas_heuristic_clean`, reject on disagreement.
Repair: at most one triggered repair, structured feedback without validator
cell values, accept only on exact agreement with validator, no fallback.

Run history: first stopped at `xv2_08` with HTTP 429
`api_key_spend_limit_exceeded` after 7 plain calls ($0.195616 estimated).
Two resumes after limit updates hit the same 429 at $0 extra. Third resume
probed `xv2_08` only, succeeded, then completed the remaining plain calls
and triggered repairs. No partial scoring, no tuning.

## Headline: repair vs validator-only

**Repair increased silent corruption: 7/48 vs 4/48 for validator-only.**
Repair also increased correct outcomes (38 vs 35) and cut safe rejects
(3 vs 9). All 9 triggered repairs converged to exact validator agreement,
so arm C exactly matched the deterministic core (38 correct / 3 safe /
7 silent): repair inherited every validator error it was triggered on.
Paired differing cases: 6 safe-reject → correct, 3 correct → silent
corruption (`xv2_28`, `xv2_39`, `xv2_41`, all must-reject cases where the
validator wrongly accepted and disagreement had been protecting the system).

Interpretation: reject-on-disagreement remains the safest policy measured.
A repair loop gated only by agreement with a fallible validator trades
safety for coverage. Any future repair variant needs a stronger or
independent gate and a fresh unseen set (expansion v3); do not tune on
these failures and re-report as unseen.

## Results (correct / safe reject / silent corruption, of 48)

| Arm | Correct | Safe reject | Silent corruption | Accepted | Explicit reject | Crash |
|---|---:|---:|---:|---:|---:|---:|
| A plain Terra | 24 | 2 | 22 | 39 | 8 | 1 |
| B plain + validator | 35 | 9 | 4 | 19 | 29 | 0 |
| C plain + 1 repair + validator | 38 | 3 | 7 | 28 | 20 | 0 |
| Plain + deterministic fallback | 25 | 0 | 23 | 42 | 6 | 0 |
| Deterministic core alone | 38 | 3 | 7 | 28 | 20 | 0 |
| Naive stdlib | 20 | 0 | 28 | 48 | 0 | 0 |

Note B silent corruption is 4, not 0: on 4 cases plain and validator
agreed on wrong rows, so agreement alone did not protect. This differs
from held-out (0/24) and expansion v1 (0/36) and shows validator fallibility
on harder combined-issue cases.

## Triggers and repair outcomes

Triggers: agree-accept 19, validator-rejects 20,
rows-differ/validator-accepts 6, candidate-rejects/validator-accepts 2,
crash/validator-accepts 1. Repair calls: 9, all repaired to exact
validator agreement.

## Cost

- Plain: 48 calls, 20,178 input / 78,452 output tokens
  (60,273 reasoning), 1 incomplete at token cap, estimated **$0.981780**.
- Repair: 9 calls, 11,572 input / 9,391 output tokens
  (6,528 reasoning), estimated **$0.135836**.
- **Total estimated $1.117616**, under the $2.50 run guard.
  Pricing $2/$12 per 1M input/output tokens.

Raw candidates, runs, prompts, and score JSON are in hidden bookkeeping
(`hidden_files/expansion-v2-run/`). Category/domain breakdowns are in
`expansion_v2_score.json` there.
