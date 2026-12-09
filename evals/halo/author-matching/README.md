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
| author-matched rewrite | 99 | 100 |

All three are statistically identical. Author-sample matching did **not** move
either detector a single point.

## Finding

The detector reads **who generated the text**, not **whose voice it imitates**.
An instruction-tuned model rewriting in the author's exact style still carries
the generator's fingerprints, which is what Clever and ZeroGPT flag. This is
the same result as the earlier five-voice catalog (all 97-99%).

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
