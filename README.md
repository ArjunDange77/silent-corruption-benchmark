# Silent Corruption in LLM-Generated Data-Cleaning Code

A benchmark and technical-report draft measuring **silent corruption** in
LLM-generated CSV/TSV data-cleaning code: output that looks plausible, raises
no error, and is wrong.

**Status: research draft. Not peer-reviewed, not a publication claim.**
Cases are synthetic. LLM results are one model (GPT-5.6 Terra via the OpenAI
API), sample 0 only, zero manual fixes.

## Research question

How can LLM-generated or AI-assisted data-cleaning software handle malformed
CSV/TSV files safely, so it either cleans them correctly or rejects unsafe
inputs instead of silently corrupting data?

Outcomes per case:

- **Correct** — exact expected rows, or rejection when rejection was expected.
- **Safe reject** — refused a cleanable file. Not ideal, but no data corrupted.
- **Silent corruption** — accepted with wrong rows, or accepted a must-reject
  file. This is the primary metric.

Central claim: **generate, validate independently, and reject on
disagreement.** An LLM candidate checked by an independent deterministic
validator, with disagreement converted to safe rejection, eliminated silent
corruption on development, expansion v1, and held-out sets, and reduced it
to 4/48 on the harder expansion v2 set, at the cost of safe rejects.
Deterministic fallback (trusting the validator's own output on disagreement)
looked perfect on development/expansion v1 but silently corrupted 6/24
held-out and 23/48 expansion v2 cases, so fallback is not the safe default.
One bounded repair round gated by validator agreement raised correct
outcomes on expansion v2 (35 to 38 of 48) but made safety worse (silent
corruption 4 to 7), because repairs converged to the fallible validator.

## Benchmark

- 72 malformed CSV/TSV cases (delimiter 12, encoding 10, structure 16,
  values 20, edge 14); 40 accept with exact expected rows, 32 must-reject.
- Frozen stratified split: **48 development / 24 held-out**
  (held-out: 13 accept / 11 must-reject), seed and method in
  `benchmark/split_manifest.json`.
- 36 additional synthetic real-world-style expansion v1 cases (18 accept /
  18 reject; CRM, finance, HR, ecommerce, logs, health, education, support,
  inventory, banking, exports), separate from the frozen held-out set.
- 48 harder expansion v2 cases (24 accept / 24 must-reject, combined
  issues), frozen before scoring and scored once on 28 December 2026.
  Manifest: `benchmark/expansion_v2_manifest.json`; generator:
  `benchmark/generate_expansion_v2.py`.

Case files are **generated, not committed**: several cases are intentionally
non-UTF-8 (invalid bytes, UTF-16, NUL, Latin-1), so generators recreate them
byte-for-byte and the expansion generator verifies SHA-256. Generated case
directories are gitignored.

## Headline results

Model: GPT-5.6 Terra (`gpt-5.6-terra`), OpenAI Responses API, medium
reasoning, 4,096 max output tokens, one independent prompt per case,
sample 0, zero manual fixes. Estimated total API cost: about $6.06
(development plain+contract $3.45, expansion v1 plain $0.87, held-out plain
$0.61, expansion v2 plain+repair $1.12).

### Development, 48 cases

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Naive stdlib | 20 | 1 | 27 |
| Terra plain | 36 | 1 | 11 |
| Plain + validator reject-on-disagreement | 47 | 1 | 0 |
| Plain + deterministic fallback | 48 | 0 | 0 |
| Terra contract prompt | 32 | 15 | 1 |
| Contract + validator | 32 | 16 | 0 |
| Deterministic core / pipeline | 48 | 0 | 0 |

Terra plain: 11 explicit rejects, 0 crashes. Terra contract: 9 explicit
rejects, **27 crashes**, 31/48 responses incomplete at the 4,096-token cap —
its low silent-corruption count is crash/truncation-driven and must not be
overstated. Full ablations: `results/development-ablations.md`.

### Real-world expansion, 36 cases

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Terra plain | 19 | 3 | 14 |
| Plain + validator reject-on-disagreement | 30 | 6 | 0 |
| Plain + deterministic fallback | 36 | 0 | 0 |
| Validation-assisted pipeline | 36 | 0 | 0 |

### Held-out, 24 cases (frozen, scored once)

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Terra plain | 15 | 0 | 9 |
| Plain + validator reject-on-disagreement | 21 | 3 | 0 |
| Plain + deterministic fallback | 18 | 0 | 6 |
| Pipeline / deterministic core | 18 | 0 | 6 |

### Expansion v2, 48 cases (frozen, scored once, 28 December 2026)

| Approach | Correct | Safe reject | Silent corruption |
|---|---:|---:|---:|
| Naive stdlib | 20 | 0 | 28 |
| Terra plain | 24 | 2 | 22 |
| Plain + validator reject-on-disagreement | 35 | 9 | 4 |
| Plain + 1 repair + validator | 38 | 3 | 7 |
| Plain + deterministic fallback | 25 | 0 | 23 |
| Deterministic core alone | 38 | 3 | 7 |

Repair is the honest negative result: all 9 triggered repairs converged
to exact validator agreement, inheriting validator errors. Paired, 6 cases
moved safe-reject to correct and 3 moved correct to silent corruption.
Validator-only silent corruption was 4, not 0: on 4 cases the LLM and
validator agreed on wrong rows, so agreement alone does not protect.
Full detail: `docs/expansion-v2-results.md`. These failures must not be
tuned on and re-reported as unseen; a new repair variant needs a fresh set.

## Held-out discipline

Development cases were used for inspection and tuning; held-out cases stayed
hidden during tuning and were scored once under a frozen protocol
(`docs/frozen-heldout-protocol.md`). The held-out set has now been scored, so
it must not be tuned on and re-reported as unseen. Future improvements need a
new held-out/expansion set. The harness refuses held-out prompt
generation/scoring without `--final-heldout`.

## Reproduction

Requires Python 3.10+ and pandas (see `requirements.txt`). From repo root:

```bash
pip install -r requirements.txt
python3 benchmark/generate_cases.py
python3 benchmark/generate_expansion_cases.py
python3 benchmark/generate_expansion_v2.py
python3 -m unittest discover -s tests -v
python3 src/evaluate.py --split development --approach naive
python3 src/evaluate.py --split development --approach pandas_heuristic
python3 src/evaluate.py --dataset expansion --approach pipeline
python3 src/llm_baseline.py score --split development --candidates candidates/plain_dev_candidates.jsonl
python3 src/llm_baseline.py score --split development --candidates candidates/contract_dev_candidates.jsonl
python3 src/llm_baseline.py score --split held_out --candidates candidates/plain_heldout_candidates.jsonl --final-heldout
```

Expected: naive development 20/48 correct, 27 silent corruption;
pandas/heuristic development 48/48, 0 silent corruption; pipeline expansion
36/36, 0 silent corruption; Terra plain development 36/48, 11 silent
corruption; Terra contract development 32/48, 1 silent corruption, 27
crashes; Terra plain held-out 15/24, 9 silent corruption.

Note on candidate execution: scoring executes the recorded LLM-generated code
in a subprocess with a timeout and an isolated temporary directory. That is a
reproducibility harness, not a complete security sandbox; review candidate
code before running it outside this context.

Regenerating prompts (development plain arm shown; prompts used for the
recorded runs are committed under `prompts/`):

```bash
python3 src/llm_baseline.py prompts --split development --arm plain --output /tmp/plain_dev_prompts.jsonl
```

## Repository layout

```text
benchmark/   manifests, split manifest, case generators (cases generated)
src/         evaluate.py, baselines.py (deterministic core), pipeline.py,
             llm_baseline.py (prompt generation + candidate scoring)
prompts/     exact prompts sent to the model, per arm/set
candidates/  recorded model outputs (code, tokens, latency, cost)
results/     score JSONs, development ablations, summary.json
docs/        technical report draft, protocols, results notes, limitations
tests/       integrity and stability tests
```

`src/baselines.py` is the deterministic core including the comment/title-row
rejection fix found via the expansion set; it is the same code the pipeline
uses as its safety authority, so pipeline and deterministic-core scores match
by construction. That equality is an architecture statement, not independent
generalisation evidence.

## Limitations

- Synthetic cases; expected outcomes encode a safety-first cleaning contract
  and have not had independent external review.
- One primary model, sample 0 only; no variance estimate, no second-model
  replication yet.
- Contract arm is development-only and truncation-affected.
- Deterministic core encodes the stated contract and was checked against
  development failures; its perfect development score did not generalise to
  held-out (6/24 silent corruption alone).
- Small held-out set (24 cases). Prompt preview truncation and hex-head
  clues are part of the measured protocol.
- Repair was measured only as one bounded round gated by agreement with
  the same fallible validator (expansion v2); it does not rule out repair
  with a stronger or independent gate. No schema-aware or generated-tests
  variant measured yet.

See `docs/limitations.md` and technical report v2 in
`docs/technical-report.md`.

## Licence and citation

MIT licence (`LICENSE`). Citation metadata in `CITATION.cff`.
