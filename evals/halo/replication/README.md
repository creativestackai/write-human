# Controlled replication — base-model continuation vs Clever (2026-12-04)

The first HALO benchmark (`../results.json`) claimed base-model continuation
"scores human (8-16%), matching a human control (14%)". That was a single
anchor. This replication tests it properly: **3 human anchors × 2 base models ×
2 continuations**, scored alongside known-human and known-AI controls, with a
manual fact-check on every continuation.

## Full results

| id | kind | AI score | verdict |
| --- | --- | --- | --- |
| ctrl_ai | AI draft (known AI) | **99** | ai |
| ctrl_anchor_mj | human: Manu Joseph (narrative) | **14** | human |
| ctrl_anchor_aa | human: Ashita Aggarwal (staccato) | **69** | ai ⚠️ |
| ctrl_anchor_sd | human: Swapan Dasgupta (erudite) | **84** | ai ⚠️ |
| cont_mj_q8_1/2 | qwen3-8b-base → MJ | 3, 8 | human, human |
| cont_mj_q95_1/2 | qwen3.5:9b → MJ | 1, 1 | human, human |
| cont_aa_q8_1/2 | qwen3-8b-base → AA | 7, 1 | human, human |
| cont_aa_q95_1/2 | qwen3.5:9b → AA | 1, 61 | human, ai |
| cont_sd_q8_1/2 | qwen3-8b-base → SD | 1, 1 | human, human |
| cont_sd_q95_1/2 | qwen3.5:9b → SD | 13, 64 | human, ai |

## What the controls show (the important part)

The detector flags the AI draft cleanly (99%), but it **fails on 2 of 3 real
human texts**:

- Ashita Aggarwal's genuinely human column → 69% AI.
- Swapan Dasgupta's genuinely human column → 84% AI.

Clever's human baseline is not a clean ~3-14%. It is **style-dependent**, not
authorship-dependent. Look at the pattern across *everything*:

| style | human text | base continuation |
| --- | --- | --- |
| plain / rambling / first-person | MJ anchor → 14% | most continuations → 1-13% |
| polished / formal / erudite / list-like | AA anchor → 69%, SD anchor → 84% | the two "scholarly" continuations → 61%, 64% |

**The same style buckets score the same way whether the text is human or
base-model-generated.** Plain unpolished prose reads "human"; polished formal
prose reads "AI" — regardless of who wrote it.

## The honest conclusion

1. **The first benchmark's "8-16% human" was an artifact.** It compared against
   one human control (Manu Joseph) that happens to fall in Clever's "human"
   style bucket. The replication's other two human anchors (69%, 84%) show the
   detector's human baseline is noisy and style-biased.

2. **Base-model continuation does score low on Clever** (10/12 at 1-13%), and
   `qwen3-8b-base` is more consistently low than `qwen3.5:9b` (6/6 human vs 4/6
   with two AI misses at 61%, 64%). That part of the finding holds.

3. **But "scores low" is not "reads as human."** It means "reads like the style
   Clever happens to score low" — the same style that makes some real human
   prose score low. This is a detector weakness, not a humanization victory.

4. **Fidelity is still the harder, separate problem.** The fact-check found
   11 of 12 continuations hallucinated: fabricated names ("Gen William Gass",
   "Ashis Kundu"), invented personas ("I'm now 72", "as an anthropologist"),
   geographic errors ("Cape Cod, New Jersey"), an anachronistic Nietzsche
   quote, and a wrong IPL "26-year history". The output is undetectable
   *because* it is unconstrained — and unconstrained output is not usable.

## What this means for the skill

The detector-facing lever is real but weaker than the first benchmark implied:
base-model continuation reduces Clever's score, but so would writing in plain,
rambling prose by hand — and neither is a guarantee, because the detector's own
false-positive rate on polished human prose is ~2/3 in this sample.

The honest position for `write-human`: **do not promise detector evasion.**
The pipeline (continuation + splice + claim_gate + human review) produces prose
that happens to fall in Clever's "human" style bucket — but so does a lot of
real human writing, and the fidelity gate remains the only thing that makes the
output safe to ship.

## Method notes

- 3 anchors: verbatim opening paragraphs from Manu Joseph, Ashita Aggarwal, and
  Swapan Dasgupta (published columnists). Raw verbatim text is not committed.
- 2 base models: `qwen3-8b-base` (Qwen3-8B-Base Q4_K_M) and `qwen3.5:9b`
  (`TEMPLATE {{ .Prompt }}`, no chat template).
- 2 continuations per anchor-model pair, raw completion (no instruction prompt),
  temperature 1.05, truncated to the last complete sentence.
- Single Clever run per text. Scores are probability and vary run to run.

## ZeroGPT cross-check (same 16 texts)

| text | Clever AI% | ZeroGPT AI% | verdicts |
| --- | --- | --- | --- |
| ctrl_ai (AI draft) | 99 | 100 | both AI ✓ |
| ctrl_anchor_mj (human) | 14 | 0 | both human ✓ |
| ctrl_anchor_aa (human) | 69 | 100 | both AI — **false positive** |
| ctrl_anchor_sd (human) | 84 | 0 | **disagree** |
| cont_* (12 continuations) | 1–64 | 0–100 | **disagree on 7 of 12** |

**The two detectors contradict each other on half the samples (8 of 16).**

- ZeroGPT correctly flags the AI draft (100%) and **9 of 12 continuations as AI**
  (which is arguably *more* correct than Clever — the continuations are machine
  text with hallucinations).
- ZeroGPT scores **2 of 3 human anchors correctly** (MJ=0, SD=0) where Clever got
  only 1 (MJ=14). But ZeroGPT false-positives the AA anchor (100%).
- Clever scores 10 of 12 continuations "human"; ZeroGPT scores 9 of 12 "AI".

This **strengthens** the conclusion rather than changing it: no detector is a
reliable measure. Two leading detectors give opposite verdicts on ~half the
texts, including a real human column (SD) that Clever scores 84% AI and ZeroGPT
scores 0% human. A "humanization" score is detector-specific noise, not a
property of the text. The only reliable signal is *fidelity* — which is where
the 11/12 hallucination rate matters far more than any detector number.

**GPTZero and Pangram were also attempted but require login** — GPTZero's "Scan"
button fires no detection request anonymously (login wall), and Pangram gates
results behind a "Login or sign up" modal after a Cloudflare Turnstile captcha.
Writer.com is now demo-gated (work email), Sapling's free checker ignores
automated fill (returns its default sample's score every time), and Quillbot's
detector page didn't render. Clever and ZeroGPT are the only two free-anonymous,
automatable detectors found, so this cross-check is Clever + ZeroGPT only.
