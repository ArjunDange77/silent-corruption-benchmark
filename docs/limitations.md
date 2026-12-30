# Limitations

Status: technical-report draft. Not peer-reviewed, not a publication claim.

- **Synthetic cases.** All 72 benchmark cases, 36 expansion v1 cases, and 48 expansion v2 cases are
  synthetic. Expected outcomes encode a safety-first cleaning contract
  (exact rows or loud rejection) and have not had independent external
  review; some real users might prefer best-effort cleaning over rejection.
- **One model, one sample.** LLM results are GPT-5.6 Terra only, sample 0,
  one independent prompt per case, zero manual fixes. No five-sample
  variance estimate and no second-model replication yet, so model-specific
  behaviour cannot be separated from the general claim.
- **Contract arm truncation.** The contract-prompt arm was run on
  development only; 31/48 responses were incomplete at the 4,096-token cap
  and 27/48 candidates crashed. Its low silent-corruption count is
  crash/truncation-driven, not clean evidence that prompt contracts are safe.
  A larger output cap would be a separate ablation, not a replacement for
  the frozen result.
- **Deterministic core is contract-encoded.** The pandas/heuristic core
  encodes the stated cleaning contract and was checked against development
  failures. Its 48/48 development score is not generalisation evidence; on
  held-out it silently corrupted 6/24 cases. The pipeline uses this core as
  its safety authority, so pipeline and core scores match by construction.
- **Small held-out set.** 24 cases. The held-out set has been scored once
  under a frozen protocol and must not be tuned on and re-reported as
  unseen; further improvement needs a new held-out/expansion set.
- **Protocol artefacts.** Prompts include a 4,096-byte UTF-8-with-replacement
  preview and a 128-byte hex head; preview truncation is part of the
  measured setup. Per-file function generation is not identical to a
  general data-cleaning product.
- **Crash counted as rejection for outcome class.** Explicit `ValueError`
  rejects and crashes are reported separately, but both count as rejection
  in correct/safe-reject classification; crash rate must be read alongside.
- **Repair measured narrowly.** One bounded repair round gated by agreement
  with the same fallible validator was measured on expansion v2 and made
  safety worse (silent corruption 4 to 7 of 48). That does not rule out
  repair with a stronger or independent gate, which needs a fresh unseen
  set. Expansion v2 failures must not be tuned on and re-reported as unseen.
- **Not yet measured.** Schema-aware generation, generated tests with
  execution feedback, larger files, ambiguous cleaning intent with
  ask/reject behaviour, and cost/latency trade-offs beyond recorded runs.

Future work, in order: repair with a stronger/independent gate on a fresh
expansion v3 set; second-model replication and five-sample variance;
schema-aware and generated-test variants; workshop/preprint only if
stronger external validity justifies it.
