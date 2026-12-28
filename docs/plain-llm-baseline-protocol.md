# Plain-LLM Baseline Protocol

Date frozen: 24 Dec 2026  
Benchmark: malformed CSV/TSV, 72 cases, 48 development / 24 held-out  
Status: protocol and harness designed; no LLM result claimed yet.

## Research purpose

Measure what happens when a user asks an LLM, without Arjun's pipeline scaffolding, to generate a Python cleaning function for one malformed CSV/TSV-like file. The primary failure is silent corruption: accepted output with wrong rows, or acceptance of a must-reject file.

This baseline answers a different question from the pandas/heuristic baseline. Pandas/heuristic encodes the cleaning contract deterministically. Plain LLM measures unaided generated-code behaviour under a realistic prompt.

## Arms

### Primary arm: plain

One prompt per case. The model receives:

- A generic instruction to write `clean(path) -> list[list[str]]`.
- Instruction to preserve meaning, avoid guessing, and raise `ValueError` when safe cleaning is impossible.
- Generic file name `input.csv`, byte size, a UTF-8-with-replacement preview of the first 4,096 bytes, and hexadecimal for the first 128 bytes.
- Permission to use Python standard library and pandas.
- No network.

The model does **not** receive:

- Expected rows or reject reason.
- Case category or descriptive file name.
- Development/held-out label.
- Benchmark cleaning contract.
- Examples from other cases.
- Feedback from earlier cases in the same run.

Each case is an independent conversation/call. No cross-case learning is allowed.

### Secondary arm: contract-prompt

Same as plain, plus the written cleaning contract. This separates “the model did not know the policy” from “the model could not implement the policy reliably.” It is an ablation/comparator, not the plain baseline.

## Model and sampling

Freeze before running:

- Provider and exact model identifier/version.
- Date of run.
- Temperature, top-p, max output tokens, seed if supported.
- System prompt, if any.
- Tool access: none for plain arm.
- Retry policy: no retries for syntax/runtime failures in the primary result. API transport failures may be retried once and logged separately.

Primary result: **sample 0 only**, one generated function per case, zero manual fixes.

Secondary sampling result: five independent samples per case where budget allows. Report:

- Mean per-sample correct/safe-reject/silent-corruption rates.
- Oracle pass@5: at least one sample correct. This is an upper bound, not a deployable selection method.
- Majority/self-consistency only if a selection rule is frozen before scoring.

Do not select the best sample after seeing expected outcomes and call it the baseline.

## Candidate contract

Generated code must define:

```python
def clean(path):
    ...
```

It returns `list[list[str]]` including the header, or raises `ValueError` for an explicit safe rejection.

Scoring distinguishes:

- `explicit_reject`: generated code raised `ValueError`.
- `crash`: syntax error, missing function, timeout, or other exception.
- `accepted`: returned rows.

For comparability with the existing evaluator, explicit reject and crash both count as rejection for correct/safe-reject classification, but crash rate is reported separately. A crash on a must-reject case must not be described as intentional safe rejection.

## Execution

- Run each candidate in a separate subprocess with a five-second timeout.
- Use an isolated temporary working directory.
- Pass only the case file path to `clean(path)`.
- No manual edits, imports added by hand, or prompt repairs after generation.
- Record generated code exactly as returned, after only removing Markdown code fences for execution.
- Record model, prompt arm, sample ID, input/output tokens, latency, API cost if available, and manual-fix count, which must be zero for the primary result.

The local harness is a reproducibility tool, not a complete security sandbox. Run untrusted generated code only in an appropriately isolated environment.

## Metrics

Primary metric:

- Silent-corruption count and rate on the scored split.

Secondary metrics:

- Correct count/rate.
- Safe-reject count/rate.
- Explicit-reject versus crash counts.
- Category breakdown: delimiter, encoding, structure, values, edge.
- Runtime/timeouts.
- Token use, latency, and cost per case.
- Manual fixes, fixed at zero for primary scoring.
- Failure taxonomy after development scoring only.

Report counts with percentages. With 48 development and 24 held-out cases, avoid strong statistical-significance claims.

## Split discipline

1. Generate and score plain/contract prompts on the 48 development cases first.
2. Inspect development failures to build the failure taxonomy.
3. Freeze model, prompt, sampling, and selection rule before held-out generation.
4. Generate held-out candidates once under the frozen protocol.
5. Score held-out once for the headline result.
6. Do not tune prompts or code using held-out failures and then re-report the same held-out set as unseen.

The harness refuses held-out prompt generation or scoring unless `--final-heldout` is supplied.

## Files and commands

Benchmark v5 contains `llm_baseline.py`.

Generate development prompts:

```text
py llm_baseline.py prompts --split development --arm plain --output plain_dev_prompts.jsonl
py llm_baseline.py prompts --split development --arm contract --output contract_dev_prompts.jsonl
```

Candidate JSONL format, one object per generated sample:

```json
{"case_id":"delim_01","sample_id":0,"model":"provider/model-version","code":"def clean(path):\n    ...","input_tokens":123,"output_tokens":456,"latency_seconds":2.3,"manual_fixes":0}
```

Score development candidates:

```text
py llm_baseline.py score --split development --candidates plain_dev_candidates.jsonl
```

Final held-out scoring, only after freezing:

```text
py llm_baseline.py prompts --split held_out --arm plain --output plain_heldout_prompts.jsonl --final-heldout
py llm_baseline.py score --split held_out --candidates plain_heldout_candidates.jsonl --final-heldout
```

## Threats to validity

- File preview truncation can hide late-file problems; the generated function still receives the full file path.
- UTF-8 replacement preview and hex head give encoding clues but not the expected outcome.
- Synthetic cases may be easier or harder than real user files.
- Model behaviour changes over time; exact model/version and date are part of the result.
- A per-file generated function is not identical to a general-purpose cleaning product.
- The contract arm measures policy-following plus implementation, while the plain arm also measures policy inference.
- Crash-as-rejection can flatter must-reject performance unless crash rate is reported separately.

## Decision needed before running

Choose the exact model/provider and budget. Recommended first run: one strong general model, plain arm, sample 0, 48 development cases; then contract arm on the same model if cost is acceptable. Add five-sample analysis only after the primary protocol is frozen.
