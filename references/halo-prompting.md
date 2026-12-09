# HALO — orchestrator instructions (Tier 2)

The tool-backed path. The orchestrator does **not** emit the final prose. It
plans, prompts a local base model to *continue* text, selects spans, and emits a
pointer manifest that `tools/splice.py` assembles.

## Roles

- **Orchestrator (you):** structure, logic, factual accuracy, span selection,
  pointer manifest. You write only the glue.
- **Base model (`tools/base_sampler.py`):** emits raw continuations — locally
  generated, unwatermarked, no instruction-tuning artifacts.
- **`tools/splice.py`:** assembles the manifest into final text, computes the
  copy rate `p`, flags bad seams.

## Procedure

1. **Route** — `tools/router.py` classifies the draft (factual/creative/mixed/LRM)
   and checks the backend. Factual/technical → HALO only. Narrative/creative →
   HALO (or HIP, which is narrative-only — see `configs/hip_narrative.yaml`).
2. **Plan** the target structure from the draft's claims. Lock the facts
   (numbers, names, dates, quotes) before touching anything.
3. **Sample per segment** — write a *continuation prefix* (the preceding human
   or context text, or a natural lead-in), call `base_sampler.py` with `N=4`.
   **Do not** write instruction prompts ("Rewrite this …"). Feed a prefix and
   let the base model continue.
4. **Select** the best candidate per segment, or reuse a verbatim span of the
   user's own text.
5. **Emit the manifest** — pointers to base samples + user spans + minimal glue.
6. **Splice** (`splice.py`) and confirm `p ∈ [0.75, 0.90]`. Re-sample if a seam
   is bad or `p` is out of range.
7. **Claim gate** — before returning, run `tools/claim_gate.py extract` on the
   draft (at step 2), then `tools/claim_gate.py check` on the spliced output.
   If fidelity is below threshold (exit 2), re-sample the drifted chunk. Use
   `--strict` for factual, legal, or clinical content.

## Supporting modules

- **LRM drafts** — if `router.py` returns `pre: strip_lrm`, run
  `tools/lrm_strip.py strip` before sampling to purge epistemic markers;
  `diagnose` confirms whether the draft is LRM-origin at all.
- **Mixed authorship** — editing a section inside a human document?
  `tools/context_blend.py --doc … --start … --end …` returns the surrounding
  `lead`/`tail`; use the `lead` as the base model's continuation prefix so the
  splice emerges from the author's own voice instead of a clean cut.
- **Post-hoc evaluation** — `tools/evaluate.py --draft … --output … --claims …
  [--manifest … --base … --user …]` reports fidelity, copy rate, fluency issues,
  and length ratio in one pass.

## Pointer manifest (JSON)

```json
{"spans": [
  {"src": "user", "start": 0, "end": 120},
  {"src": "base", "sample": "c1", "cand": 2},
  {"src": "glue", "text": " but "}
]}
```

- `src: user` — a verbatim character slice of the user's input text.
- `src: base` — a candidate from the sampler pool (sample id + candidate index).
- `src: glue` — the only prose you write, kept minimal.

## Copy rate p

`p = (tokens from user spans + base spans) / total tokens`. High `p` dilutes the
frontier model's watermark and instruction-tuning artifacts, because the bulk of
the prose is base-model output or the user's own words. Target 0.75–0.90; going
above risks near-verbatim reuse, going below means you wrote too much yourself.

## Honest limits

HALO's reported gains are against Pangram 4 (AI score 0.774 → 0.245 at p=0.90).
This repo's Clever replication (`evals/halo/replication/`) shows base-model
*continuation* scores low (mostly 1-13%), but so does plain human prose — while
2 of 3 polished human anchors scored 69-84% AI. The detector scores style, not
authorship. Continuations also hallucinate heavily (11/12). Run claim_gate,
prefer human review of spliced seams, and do not promise detector evasion.
**Win condition: fidelity 100% (claim_gate passes) AND no detector confidently
flags it — the ambiguous zone, not a 0% score.**
