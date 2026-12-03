# Reasoning-model (LRM) anti-patterns

Load this when the draft came from a reasoning model (DeepSeek-R1, OpenAI
o1/o3/o4) or shows reasoning tells. LRMs do hidden chain-of-thought then a
visible synthesis, which leaves a detectable "ghost": unusually high perplexity
but hyper-regularized pacing (burstiness CV ~0.38–0.42).

## The five signatures

1. **Syllogistic paragraph proof structure** — every paragraph runs
   Premise → Conditionality → Counter-Evaluation → Synthesis.
2. **Epistemic deliberation markers** — "From a foundational standpoint",
   "Upon closer examination", "Under this analytical framing".
3. **Pathological rhetorical symmetry** — pro and con arguments cut to matching
   lengths (GRPO reward pressure penalizes unverified claims).
4. **Latent self-correction artifacts** — traces of a discarded hypothesis left
   in the final prose.
5. **Hyper-regularized syntactic pacing** — unbroken runs of mid-length
   sentences, no structural variation.

## Treatment (before re-voicing)

1. Break the proof structure: restate the point as a claim + evidence, not a
   deduction. Keep the draft's order of commitment (assert / suggest / conclude).
2. Purge the epistemic markers — they carry no content.
3. Disrupt symmetry: give the stronger side more room, the weaker a clipped
   aside. Do not pick a side the draft did not pick.
4. Vary the pacing: fragments, connectors, a digression.

Full replacement tables and before/after: `references/ai-tells.md` §11
(reasoning-model tells).
