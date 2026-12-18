# Worked run — human-in-the-loop workflow

A complete end-to-end run of `tools/hitl.py` on a realistic marketing draft
(the kind of AI-assisted copy that gets flagged and needs to read human). The
draft is a managed-office piece; the workflow is the same for any draft.

## The draft (before)

> In today's fast-paced business landscape, choosing the right office space has become a pivotal decision for growing organizations in Gurgaon. It's important to note that traditional coworking spaces often fail to meet the needs of teams of 20 seats or more, due to limited privacy and scalability concerns. Furthermore, managed office solutions provide a compelling alternative by offering fully furnished, customized workspaces tailored to each organization's specific requirements. Companies increasingly recognize that build-to-suit offices deliver enhanced operational efficiency and a professional environment that reflects their brand identity. Ultimately, the shift towards managed offices represents a fundamental transformation in how modern enterprises approach their workspace strategy.

Every classic tell is present: the sweeping "In today's fast-paced business
landscape" opener, "pivotal," "It's important to note that," "Furthermore,"
"compelling alternative," "Ultimately," rule-of-three lists, and a tidy
summary closer that adds nothing.

## Step 1 — the AI base (voice pass, all facts kept)

> Teams in Gurgaon usually outgrow coworking before they admit it. Once you're past 20 seats, you need rooms that close and a floor that's yours, and no shared-desk operator gives you that. A managed office does: the space arrives furnished and built to your requirements, not the operator's inventory. Build-to-suit goes further — the office ends up looking like your company, not like a brand you're renting by the hour. None of this is a trend. It's just what happens when a team stops renting desks and starts working in a space that was actually made for it.

## Step 2 — prepare the hand-off

```bash
python3 tools/hitl.py prepare \
  --draft draft.txt --base base.txt \
  --variant v1.txt --variant v2.txt --out handoff.md
```

The hand-off locks the facts that must survive:

- **Numbers**: `20`
- **Entities**: `Gurgaon`, `Companies`, `Ultimately`

and bundles two structural variants of the opening (a direct question, and a
cost/scale angle) plus the original draft for reference.

## Step 3 — the human edit

> Most Gurgaon teams outgrow coworking long before they'll admit it. Pass 20 seats and you need doors that shut and a floor that's yours — and no shared-desk operator is going to give you either. A managed office does: it arrives furnished, built to your requirements instead of the operator's inventory. Build-to-suit takes it one step further, so the office looks like your company, not a brand you're renting by the hour. This isn't a trend. It's what happens when a team stops renting desks and starts working somewhere made for it.

This is the step that actually clears detectors, because human-finished text is
human text. In this example the edit is a stand-in written to demonstrate the
machinery; in real use it is the author's own pass.

## Step 4 — verify

```bash
python3 tools/hitl.py check --draft draft.txt --edited human_edit.txt --base base.txt
```

| check | result |
| --- | --- |
| verdict | **pass** (exit 0) |
| fidelity | 0.90 (threshold 0.90) |
| numbers | 1.0 — `20` survived |
| entities | 0.33 — `Gurgaon` survived; `Companies` + `Ultimately` dropped |
| draft → edited | 137 word-edits (heavy restructure) |
| human delta from base | 47 words changed (48% of the base) |

## Reading the result honestly

- The `Companies` and `Ultimately` flags are **scaffolding, not facts** —
  capitalized sentence-starters the token-level gate mistook for entities.
  Cutting them is correct humanization. This is the gate flagging and the human
  judging, which is the point of the loop.
- Fidelity 0.90 is borderline-pass because of those two flags; a stricter
  run (`--strict`) would surface them more loudly.
- The edit trail (`report.json`) records every changed span, biggest first, and
  separately isolates the human's changes on top of the AI base.
