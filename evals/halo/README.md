# HALO end-to-end benchmark vs Clever AI Detector (2026-12-04)

> ⚠️ **Superseded.** The controlled replication in `replication/README.md`
> (3 anchors × 2 models) showed the "8-16% human" headline below was an
> artifact: 2 of 3 real human anchors scored 69% and 84% AI, so the detector's
> human baseline is style-biased, not authorship-based. Read `replication/`
> for the corrected conclusion.

The first full run of the tool-backed HALO pipeline (router → base_sampler →
splice → claim_gate → evaluate), scored on Clever alongside a human control.

## Results

| text | AI score | verdict | words |
| --- | --- | --- | --- |
| human anchor (Manu Joseph, control) | **14** | human | 137 |
| base continuation c1.1 (rambly) | **16** | human | 154 |
| base continuation c1.2 (coherent) | **8** | human | 140 |
| splice (anchor + c1.2) | **11** | human | 276 |

## The headline

For the first time in this repo, model-generated text scored **human** on Clever:
base-model continuations scored 8–16% AI, statistically indistinguishable from
the human control (14%). This contrasts sharply with everything instruction-tuned
(97–99% AI) and with base-model *paraphrase* of an AI draft (97% AI, the earlier
HIP test).

The distinction that matters is **continuation vs paraphrase**:

- **Continuation** — feed the base model a human-written opening and let it
  *continue*: Clever reads the output as human (8–16% AI). ✓
- **Paraphrase** — ask the base model to *rewrite* an AI draft (HIP): Clever
  reads the output as AI (97%). ✗

This reproduces the HALO paper's central finding ("when continuing a
human-written opening, a pre-trained base model was rated human") — and it
reproduces on Clever, not just Pangram/GPTZero.

## The fidelity problem — this is not usable as-is

The same continuations hallucinate freely:

- an invented book title: "The Long Weekend: Autumn in Paris by James Miller (2023)"
- a wrong novel title: "Digging for America" (the real title is *Digging to America*)
- an absurd claim: "there was no such place as 'Tehran' for centuries"

They beat the detector *because* they are unconstrained — and unconstrained
output violates rule zero (every fact, name, number, and claim must come from the
draft or the user). The detector win and the fidelity failure are two sides of
the same coin.

That is exactly what the HALO architecture is for: `claim_gate.py` locks the
facts, the splice keeps the copy rate high, and a human reviews the seams. The
detector score alone does not make this publishable — the fidelity gate does.

## Caveats

- **Single runs, one anchor, one topic, one model.** Not statistically controlled.
- Scores vary run-to-run: the human control scored 3% on 2026-11-25 (a different
  excerpt) and 14% today. Treat these as probability, not verdict.
- The anchor topic (Iran / activism / Anne Tyler) is specific; a generic
  corporate topic may behave differently.
- A different base model or temperature may score differently.

## Next step (controlled replication)

N human anchors × N base models × multiple runs each, scored alongside
known-human and known-AI controls, plus a manual fact-check pass on every
continuation. Until that runs, this is a promising single observation, not a
reproduced capability.
