# Expansion v2 freeze record — plain + validator + one repair

Frozen in writing 28 December 2026, before any expansion-v2 candidate
generation or scoring. Arjun topped up $5 OpenAI API credit on 2026-12-28.

## Set
- Expansion v2, 48 cases (`xv2_01`–`xv2_48`), 24 accept / 24 must-reject.
- Manifest SHA-256 verified before run:
  `ccb544185fd1ff6409da49f1cc02bbf38d62ef53e16f83f20d7b765790359392`
- Integrity tests: 5/5 passed before run. Repair-loop tests: 13/13 passed.

## Arms (paired, same plain candidates)
- A: GPT-5.6 Terra (`gpt-5.6-terra`) plain, one independent call per case,
  sample 0, reasoning effort medium, max output tokens 4,096, store false,
  no tools, no system prompt, zero manual fixes. Prompt is the frozen plain
  prompt: generic `input.csv`, byte size, 4,096-byte UTF-8-replacement
  preview, 128-byte hex head. No expected rows, category, domain, rationale,
  descriptive filename, or contract in the prompt.
- B: A + deterministic validator, reject on disagreement. Validator is
  `pandas_heuristic_clean` identical to repo `src/baselines.py`
  (SHA-256 `75333a717fb2e4993e56ad46c475ee6e34ffee6a3b991d8540e530ad788568e2`,
  includes the comment/title-row fix from expansion v1).
- C (primary): A + at most one triggered repair + validator agreement.
  Trigger only when validator accepts and candidate crashes, explicitly
  rejects, or returns different rows. Structured feedback only: trigger,
  candidate status, validator/candidate shapes, first-difference coordinates
  + coarse kind + cell lengths, sanitized candidate error. Validator cell
  values are never shown. Repair prompt is the frozen template in
  `repair_loop.py` (SHA-256
  `b0c110315b5264a0cc77e25785d9f96c770dfb0a9ed4f7de1f7e3bffe9bbb910`).
  Same model/settings as A. Accept iff repaired rows exactly equal validator
  rows; otherwise safe reject. No fallback in arm C.
- Context arms derived locally at no API cost: naive stdlib,
  deterministic core alone, plain + deterministic fallback.

## Scoring
- Score once. Per arm: correct / safe reject / silent corruption counts,
  explicit-reject vs crash separately, category and domain breakdowns.
- Headline: silent-corruption count, C vs B, paired per case.
- Execution: isolated subprocess, 5-second timeout, code fences stripped
  only. Explicit `ValueError` = explicit reject; any other failure = crash.
- Retries: none for refusal/truncation/syntax/runtime failure. Helper stops
  on first non-200; no silent model switch.
- No tuning on expansion-v2 failures and re-reporting as unseen.
  Improvements afterwards need expansion v3.

## Budget
- Estimate $1.30–$2.10 total (plain + triggered repairs).
- Hard guard $2.50 estimated token cost for this run, enforced in the
  batch helper before each call with headroom for one in-flight call.
- Pricing used for estimates: $2 / 1M input tokens, $12 / 1M output tokens.
- Whole-research API cap remains $50 unless results justify $100.
