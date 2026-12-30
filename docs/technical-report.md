# Silent Corruption in LLM-Generated Data-Cleaning Code

**Author:** Arjun Dange  
**Draft v2:** 28 December 2026  
**Status:** Technical report draft; not a publication claim.

## Abstract

LLM-generated data-cleaning code can run successfully while changing the meaning of malformed CSV/TSV files. We call this failure **silent corruption**: wrong output with no warning. We built a 72-case malformed CSV/TSV benchmark with a frozen 48 development / 24 held-out split, plus a 36-case real-world-style expansion (v1) and a harder 48-case expansion v2 with combined issues. Each case requires exact cleaned rows or a safe rejection. We compared naive parsing, GPT-5.6 Terra plain prompting, Terra contract prompting, a deterministic pandas/heuristic core, validator reject-on-disagreement, deterministic fallback, and (on expansion v2) one bounded repair round gated by validator agreement. Terra plain silently corrupted 11/48 development, 14/36 expansion v1, 9/24 held-out, and 22/48 expansion v2 cases. Reject-on-disagreement eliminated silent corruption on development, expansion v1, and held-out sets, and reduced it to 4/48 on expansion v2, at the cost of safe rejects. Repair raised correct outcomes on expansion v2 (38 vs 35 of 48) but *increased* silent corruption (7 vs 4), because all 9 triggered repairs converged to the fallible validator and inherited its errors. The main lesson is that safety comes from disagreement-aware rejection, not from trusting the LLM, a heuristic pipeline, or a repair loop gated only by agreement with that pipeline.

## 1. Problem

Data-cleaning software often receives files with ambiguous delimiters, duplicate headers, footer totals, mixed currencies, invalid typed values, formula-leading cells, encoding problems, ragged rows, and comment/title rows. A cleaner has three possible behaviours:

1. **Correct clean:** exact intended rows.
2. **Safe reject:** refuse to guess.
3. **Silent corruption:** plausible wrong rows with no warning.

Silent corruption is the primary failure metric because downstream analytics, billing, training data, or audits may consume wrong values as if they were correct.

## 2. Benchmark

The core benchmark contains 72 cases: delimiter 12, encoding 10, structure 16, values 20, edge 14. Forty cases require exact acceptance and 32 require rejection. The split is stratified and frozen: 48 development cases for tuning and 24 held-out cases hidden during tuning.

The expansion v1 set contains 36 synthetic realistic cases across CRM, finance, HR, ecommerce, logs, health, education, support, inventory, banking, and exports; 18 accept and 18 reject. Expansion v2 contains 48 harder combined-issue cases (24 accept / 24 must-reject), frozen before scoring and scored once on 28 December 2026.

Cleaning contract: infer obvious delimiter/encoding, trim whitespace, normalise null tokens to empty string, preserve leading zeros/phone/dates/percentages/scientific notation/JSON/single-currency amounts as strings, escape formula-leading cells, skip blank lines, and reject ambiguous/unsafe inputs instead of guessing.

## 3. Methods

- **Naive stdlib:** `csv.Sniffer` parsing with no validation.
- **Terra plain:** GPT-5.6 Terra, one independent prompt per case, sample 0, medium reasoning, 4096 max output tokens, zero manual fixes, no expected outcome/category/descriptive filename leakage.
- **Terra contract:** plain prompt plus written cleaning contract, development only.
- **Deterministic core:** pandas/heuristic parser and validator encoding the cleaning contract.
- **Plain + validator:** accept only if LLM candidate rows agree with deterministic validator; otherwise safe-reject.
- **Plain + fallback:** if LLM candidate disagrees/fails, return deterministic core output.
- **Pipeline:** validation-assisted prototype using deterministic core as authority and execution manifest.
- **Plain + 1 repair + validator (expansion v2 only):** on disagreement/crash where the validator accepts, one repair call with structured feedback that withholds validator cell values; accept only on exact agreement with the validator, no fallback.

Explicit rejects and crashes are reported separately where available. A crash on a must-reject case is not intentional safe rejection.

## 4. Results

### Development, 48 cases

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Naive | 20 | 1 | 27 |
| Terra plain | 36 | 1 | 11 |
| Plain + validator | 47 | 1 | 0 |
| Plain + fallback | 48 | 0 | 0 |
| Terra contract | 32 | 15 | 1 |
| Contract + validator | 32 | 16 | 0 |
| Deterministic core | 48 | 0 | 0 |

Contract prompting reduced silent corruption but crashed on 27/48 cases, with 31/48 responses incomplete at the 4096-token cap. Its apparent safety is therefore crash/truncation-driven.

### Real-world expansion, 36 cases

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Terra plain | 19 | 3 | 14 |
| Plain + validator | 30 | 6 | 0 |
| Plain + fallback | 36 | 0 | 0 |
| Pipeline | 36 | 0 | 0 |

Expansion initially exposed one pipeline silent-corruption case: a comment/title row before the header. The deterministic core was fixed to reject leading comment/title rows before Terra expansion scoring.

### Held-out, 24 cases

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Terra plain | 15 | 0 | 9 |
| Plain + validator | 21 | 3 | 0 |
| Plain + fallback | 18 | 0 | 6 |
| Pipeline / deterministic core | 18 | 0 | 6 |

Held-out results are the headline generalisation test. Deterministic perfection on development did not generalise. Reject-on-disagreement was safest because disagreement converted potential silent corruption into safe rejection.

### Expansion v2, 48 cases (scored once, 28 December 2026)

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Naive | 20 | 0 | 28 |
| Terra plain | 24 | 2 | 22 |
| Plain + validator | 35 | 9 | 4 |
| Plain + 1 repair + validator | 38 | 3 | 7 |
| Plain + fallback | 25 | 0 | 23 |
| Deterministic core | 38 | 3 | 7 |

This is the honest negative result of the study. Repair improved coverage but made safety worse: paired, 6 cases moved safe-reject → correct while 3 moved correct → silent corruption. Those 3 were must-reject cases where the validator wrongly accepted and disagreement had been protecting the system. All 9 triggered repairs converged to exact validator agreement, so the repair arm exactly matched the deterministic core. Validator-only silent corruption was 4, not 0 as on held-out and expansion v1: on 4 cases the LLM and validator agreed on wrong rows, so agreement alone does not protect. Total estimated API cost was $1.12, under the $2.50 run guard. These failures must not be tuned on and re-reported as unseen; any new repair variant needs a fresh set.

## 5. Failure taxonomy

Observed silent-corruption patterns include duplicate/blank headers, comment/footer/repeated-header rows, multi-character delimiters, NUL bytes, mixed currencies, ambiguous dates, invalid email/balance/age values, infinity amounts, missing headers, null-token mishandling, duplicate-row changes, and formula-cell handling.

The common mechanism is guessing under ambiguity: generated code chooses a plausible parse or normalisation instead of rejecting when intent is not determined by the file.

## 6. Limitations

- Cases are synthetic, though expansion cases are realistic in domain shape.
- One primary model, GPT-5.6 Terra, sample 0 only.
- Contract arm was development-only and affected by output-token truncation.
- Deterministic core encodes the stated contract and was checked against development failures.
- Held-out set is small, 24 cases.
- Expected outcomes for ambiguous files encode a safety-first policy; some users might prefer repair/ask behaviour.
- No second-model replication, five-sample variance analysis, or schema-aware variant yet.
- The repair result is one bounded design (one round, agreement-gated); it does not rule out repair with a stronger or independent gate.
- Held-out and expansion v2 failures must not be used for tuning and then re-reported as unseen.

## 7. Future work

1. Publish the clean repository with benchmark, harness, prompts, candidates, scoring scripts, and result tables, including expansion v2.
2. Design a repair variant with a stronger or independent gate (not agreement with the same fallible validator), and test it only on a fresh unseen set (expansion v3).
3. Add schema-aware generation and generated tests with execution feedback.
4. Replicate with a second model and five-sample variance analysis.
5. Consider workshop/preprint only after stronger external validity.

## 8. Conclusion

Unaided LLM-generated CSV/TSV cleaning code is not safe enough for malformed inputs: it silently corrupted roughly one-quarter to nearly one-half of cases across development, expansion, held-out, and expansion v2 sets. Prompt contract alone traded corruption for crashes. Deterministic fallback, and repair gated only by agreement with a fallible validator, both reintroduce heuristic silent corruption while improving coverage. The robust pattern remains **generate, validate independently, and reject on disagreement** — and treat any repair that removes disagreement as a safety risk until an independent gate proves otherwise on unseen cases.
