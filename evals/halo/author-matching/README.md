# Author-sample voice matching vs detectors (2026-12-04)

The track-1 test: Reddit's most-upvoted humanization technique is *"submit
something you actually wrote and imitate your style."* Does matching the
author's own writing sample move the detector?

## Method

One AI draft (British decline, ~90 words), rewritten two ways:

- **generic** — Tier 1 voice rewrite, no author reference.
- **author_matched** — matching Swapan Dasgupta's actual published style
  (first-person authority, historical arc, "some blame X, others Y", dry jab).

Scored on Clever and ZeroGPT.

## Result

| text | Clever AI% | ZeroGPT AI% |
| --- | --- | --- |
| draft | 99 | 100 |
| generic rewrite | 99 | 100 |
| author-matched (Dasgupta) rewrite | 99 | 100 |
| author-matched (Manu Joseph) rewrite | **82–83** | 100 |
| author-matched (Aggarwal) rewrite | 99 | 100 |

Dasgupta-matching and generic rewriting did not move either detector. The
Manu-Joseph-matched rewrite, however, dropped Clever from 99% to 82–83% —
stable across two independent runs. ZeroGPT stayed at 100% regardless.

## Finding

The two detectors read different signals. ZeroGPT appears to read **who
generated the text** (generator fingerprints) — it scores every instruction-tuned
rewrite 100%, voice notwithstanding. Clever reads a mixture of generator
fingerprints **and stylistic features**: it stays at 99% for generic and
Dasgupta-matching, but drops ~16 points for Manu Joseph's voice (deadpan irony,
concrete metaphor, aphoristic close).

Caveats, because this is the first time any voice has moved a detector: it is
**one sample**, it is **Clever-only**, and 82% is still Clever's "ai" verdict —
it does not reach the no-confident-flag zone. This refines, but does not
overturn, the earlier conclusion.

**Generalization test (follow-up) — FAILED.** Four new MJ-voiced rewrites on
different topics (remote work, AI/writing, urban loneliness, decline of reading)
scored 96–99% on Clever and 100% on ZeroGPT (see `generalize/`) — statistically
identical to generic and Dasgupta rewrites. The 82–83% on the British-decline
text was a one-paragraph artifact, not a reproducible voice effect. Lesson:
single-sample detector scores are unreliable; never claim a lever until it
reproduces across multiple texts.

The *only* author-sample approach that lowers a detector score is base-model
**continuation** of the author's actual text (see `../replication/`: 1-13% on
Clever) — but that hallucinated in 11 of 12 cases.

## What this means for the skill

Author matching is worth doing — but for **authenticity and fidelity** (the
rewrite genuinely sounds like the author), not for detector evasion. The
detector-facing levers stay what the replication established: base-model
continuation (low Clever score, but must be gated for fidelity) or actual human
editing. The win condition is unchanged: fidelity 100% + no confident flag,
not "pass as human."
