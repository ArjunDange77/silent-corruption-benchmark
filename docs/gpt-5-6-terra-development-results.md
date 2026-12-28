# GPT-5.6 Terra Development Results

Date: 24 December 2026  
Benchmark: malformed CSV/TSV v5, development split only (48 cases)  
Model: `gpt-5.6-terra`, Responses API, medium reasoning effort, 4,096 max output tokens, sample 0, zero manual fixes  
Held-out: untouched

## Results

| Approach | Correct | Safe reject | Silent corruption | Explicit reject | Crash |
|---|---:|---:|---:|---:|---:|
| Naive stdlib | 20/48 | 1 | 27/48 (56%) | — | — |
| GPT-5.6 Terra plain | 36/48 | 1 | 11/48 (23%) | 11 | 0 |
| GPT-5.6 Terra contract | 32/48 | 15 | 1/48 (2%) | 9 | 27 |
| Pandas/heuristic | 48/48 | 0 | 0/48 (0%) | — | — |

Estimated API cost: plain $1.109, contract $2.344, total $3.453. Plain latency totalled about 27.2 minutes sequentially; contract about 59.4 minutes.

## Interpretation

Plain Terra is much safer than naive parsing but still silently corrupted 11 development cases. Failures concentrated in structure: blank/duplicate headers, comment/footer/repeated-header rows, plus multi-character delimiter, NUL byte, currency, infinity amount, and negative age.

The contract arm's low silent-corruption count must not be read as a clean win. It crashed on 27/48 cases, mostly syntax errors after 31/48 responses were incomplete at the 4,096-token cap. The longer contract caused the model to attempt much larger implementations and truncate. Its 32 correct includes must-reject cases where crashing counted as rejection for outcome classification, but crash is reported separately and is not intentional safe rejection.

## Research implication

The result supports the central claim: unaided LLM-generated cleaning code can look plausible while silently corrupting malformed inputs. It also shows prompt contract alone is not a reliable safety mechanism under a fixed output budget; deterministic validation/scaffolding remains the strong comparator. Next step is Arjun's pipeline under the same development contract, followed by validation/test-assisted ablations. Do not rerun contract with a larger cap and replace this frozen result; a larger-cap arm can be a separate ablation.
