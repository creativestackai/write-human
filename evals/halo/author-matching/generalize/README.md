# Generalization test — MJ voice (2026-12-04)

A single MJ-voiced rewrite of a British-decline draft scored 82–83% on Clever
(vs 99% for generic/Dasgupta), the first time a voice had appeared to move a
detector. This test asked whether that effect generalizes.

## Method

Four new MJ-voiced rewrites, faithful to four source drafts on different
topics (remote work, AI/writing, urban loneliness, decline of reading), all in
Manu Joseph's style. Scored on Clever and ZeroGPT.

## Result

| text | Clever AI% | ZeroGPT AI% |
| --- | --- | --- |
| mj_remote | 99 | 100 |
| mj_ai | 96 | 100 |
| mj_lonely | 99 | 100 |
| mj_reading | 96 | 100 |

None reproduced the 82–83% drop. All four landed at 96–99%, statistically
identical to generic and Dasgupta rewrites.

## Finding

The 82–83% was a **text-specific artifact**, not a generalizable voice effect.
The conclusion reverts to the original: instruction-tuned rewriting does not
beat either detector, regardless of voice.

**Lesson recorded:** single-sample detector scores are unreliable. A score drop
on one text must be reproduced across multiple texts before it can be claimed
as a lever. This is why the win condition insists on "no detector confidently
flags it" across detectors *and* samples.
