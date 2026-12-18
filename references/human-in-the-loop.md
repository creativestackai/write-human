# Human-in-the-loop rewrite workflow

The workflow for when the goal is the win condition itself — **fidelity 100%
and no detector confidently flags it** — and the author is willing to do the
final pass.

## Why this exists

The detector R&D that shipped with this skill is conclusive:

- Instruction-tuned rewriting scores ~100% on both Clever and ZeroGPT, no
  matter the voice (five voice profiles + three author-matched rewrites, all
  statistically identical).
- Base-model continuation lowers Clever (1–13%) but hallucinated in 11 of 12
  cases — it trades fidelity for the score.
- Real human text is itself inconsistently scored (real columnists landed
  anywhere from 0% to 84% AI depending on the detector).

There is no automated humanizer. The only text that reliably reads human is
text a human finished. So the workflow splits the job into the two things that
can each be guaranteed:

1. **The AI guarantees fidelity** — `claim_gate` locks every fact before and
   re-checks after.
2. **The human guarantees the voice** — the final pass is theirs, in their own
   words, which is the one lever that actually clears detectors.

## The workflow

### Step 1 — produce the base (the AI's part)

Run the normal rewrite (Tier 1 voice pass, or HALO when a base model is
available). Produce a faithful author-matched base plus two or three
structurally different variants of the opening. Do **not** chase a detector
score here; chase fidelity and voice.

### Step 2 — prepare the hand-off

```bash
python3 tools/hitl.py prepare \
  --draft draft.txt --base base.txt \
  --variant v1.txt --variant v2.txt \
  --sample sample.txt --out handoff.md
```

This writes `handoff.md`: the locked-claim checklist (numbers, years,
citations, quotes, hedges, entities the edit must not change), the base, the
variants, the original draft, and the two editing rules. The checklist is what
turns "don't change the facts" from a hope into a list the author can check.

### Step 3 — the human edits

The author rewrites the base in their own words. This is the only step in the
whole skill that reliably moves a detector, because the result is genuinely
human prose. The two rules stay the same: change how it sounds, never what it
says; and finish it yourself.

### Step 4 — verify

```bash
python3 tools/hitl.py check --draft draft.txt --edited edited.txt --base base.txt
```

Reports, as JSON (exit 0 = pass, 2 = fidelity below threshold):

- `fidelity` — the claim_gate report: did every locked claim survive?
- `edit_trail_stats` — how many words changed vs the draft, and the change ratio.
- `top_edits` — the largest insert/delete/replace spans, biggest first.
- `human_delta_from_base` — what the human changed on top of the AI base.

If `fidelity` fails, `fidelity.missing` names exactly which claim dropped. Fix
that claim and re-run. This closes the loop the R&D showed matters most:
fidelity is the detector-independent guarantee, and drift is the failure mode.

### Step 5 — detector diagnostic (optional, browser)

The only thing this tool deliberately does not do is call a detector. Detector
scores come from the free Clever/ZeroGPT web UIs (browser), and they are
**diagnostics, not targets** — the win condition is "no confident flag," not a
low number. Record them for the record; do not let them drive the edit.

## Why this is the honest path

The two halves of the win condition map onto the two halves of the workflow:

| win condition | who owns it | tool |
| --- | --- | --- |
| fidelity 100% | the AI | `claim_gate.py` (locked before, checked after) |
| no confident flag | the human | their own final edit |

Every alternative that promised both halves from one automated pass has been
tested and falsified (see `evals/halo/`). This workflow is the one that survives
that evidence, and it is defensible in exactly the way a "detector-beater"
claim is not: the human did write it.

## Worked example

`examples/hitl-run.md` is a complete end-to-end run on a realistic marketing
draft — draft in, base, hand-off, human edit, and the fidelity + edit-trail
report out.
