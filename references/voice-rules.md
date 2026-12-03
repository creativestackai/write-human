# Tier 1 — voice & readability rules (prompt-only)

The fast path. Load this when the request is "make this read better / less
AI-sounding" and either no local base-model backend is configured, or detector
evasion is not the point. No tools — apply these rules directly.

## The one idea

Detectors track instruction-tuning residue (politeness, balance, tidy rhythm,
flawless grammar), not word choice. So rewrite for a specific person's voice,
uneven rhythm, opinion, and the concrete detail the draft already holds — not a
banned-word swap.

## The four levers, in order

1. **Lexicon** — plain words in context; kill transition padding ("It's worth
   noting", "Furthermore", "Additionally"). Full replacement tables: `references/ai-tells.md`.
2. **Structure** — paragraph-level rebuild; break rule-of-three lists and
   negative parallelism ("not just X, but Y"); fix em dashes, mechanical bold,
   Title Case. `references/ai-tells.md`.
3. **Rhythm (burstiness)** — no three same-length sentences in a row; fragments
   beside long clauses; vary paragraph length.
4. **Voice** — the confessional arc (contrarian stance → a turn → dry self-aware
   close), or a named voice. Five selectable profiles: `references/voices.md`.

## Craft

Headlines, openings, the "so what" chain, open loops: `references/craft-levers.md`.

## Hard rules

- **Rule zero:** change how it sounds, never what it says. No invented facts,
  names, numbers, or an added "I" with experiences the author never gave.
- Never plant typos or grammar errors. Never strip or scramble a watermark.
- Never blur or reorder facts so they are harder to check.
- Always self-audit before returning: "What still reads as AI?" and "What did I
  add or drop?"

## When to escalate

If the user explicitly wants to *minimize detector flags* and a local base model
is available, this is the wrong tier — route to Tier 2 (HALO): see
`references/halo-prompting.md` and `tools/router.py`.
