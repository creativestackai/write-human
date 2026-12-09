# write-human

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![SKILL.md](https://img.shields.io/badge/format-SKILL.md-blue)](https://agentskills.io)
[![Version](https://img.shields.io/badge/version-3.2.0-blue.svg)](CHANGELOG.md)

A skill that rewrites a draft so it reads like a person wrote it, not a model — in two tiers: a prompt-only **voice pass**, and a tool-backed **HALO pipeline** that regenerates prose through a locally-run base model, splices it with the author's own text, and gates it for factual fidelity.

Most "humanizers" hand you a list of banned words and call it done. That barely works. Swap "delve" for "explore" and you still have flat, evenly paced, opinion-free text, which still flags as AI and now reads worse too. This skill is built on a different premise.

## The idea

AI detectors do not really measure "a machine wrote this." The 2025-26 generation (Pangram 4, GigaCheck, RepreGuard, GECScore, agentic detectors) reads the fingerprints of *post-training* — the polish, the balance, the even rhythm, the hedging that models pick up from being tuned to be helpful assistants — plus local stylistic regularity. Not a word list.

So the fix has two layers:

- **Tier 1 — voice.** Rewrite so the text reads like a specific person continuing a thought: uneven rhythm, the author's own opinions, the concrete detail the draft already holds. Human-sounding and good are the same target.
- **Tier 2 — HALO.** Regenerate prose through a locally-run *base* model (no instruction-tuning artifacts), splice it with the author's own text at a high copy rate, and lock the facts. For when you control how the text gets made and need to go further than a style edit.

One rule sits above both: **the rewrite says only what the draft said.** No invented numbers, names, anecdotes, or narrator. Where a real detail would help, the skill asks you for it.

## What's inside

```
write-human/
├── SKILL.md                          the workflow, routing, and the core idea
├── references/
│   ├── why-detectors-flag-text.md    how detection works, incl. 2025-26 detectors
│   ├── ai-tells.md                   the pattern catalog with before/after fixes
│   ├── craft-levers.md               how to make the rewrite genuinely engaging
│   ├── voices.md                     voice profiles (insider columnist, MJ, SD, AA)
│   ├── voice-rules.md                Tier 1 voice/rhythm rules
│   ├── lrm-patterns.md               reasoning-model anti-patterns
│   ├── halo-prompting.md             Tier 2 orchestrator + pointer-manifest format
│   └── hip.md                        HIP base-model regeneration pass
├── tools/                            Tier 2 (HALO) backend — stdlib Python only
│   ├── router.py                     route + backend check
│   ├── base_sampler.py               raw base-model continuation sampler (N candidates)
│   ├── splice.py                     pointer-tag splicer + copy-rate p
│   ├── claim_gate.py                 lock facts before, verify fidelity after
│   ├── lrm_strip.py                  reasoning-model artifact stripper
│   ├── context_blend.py              mixed-authorship context extractor
│   └── evaluate.py                   fidelity + copy-rate + fluency harness
├── configs/
│   ├── halo_default.yaml             sampler/copy-rate defaults
│   └── hip_narrative.yaml            HIP routing config
├── scripts/
│   ├── check.py                      counts what can be counted: added facts, rhythm, voice match
│   ├── hip.py                        HIP base-model pass (narrative-only)
│   └── zerogpt_benchmark.py          runs drafts/rewrites through ZeroGPT's detector
├── evals/                            reproducible evidence, not marketing
│   ├── clever/ · zerogpt/            detector benchmarks
│   ├── voices/ · hip/ · halo/        voice, HIP, and HALO benchmark results
│   └── comparison/                   blind fidelity comparison (Parts 1-6)
└── tests/                            42 unit tests
```

The skill routes the draft first (factual / narrative / reasoning-model / mixed-authorship), then runs either the Tier 1 voice pass or the Tier 2 HALO pipeline, and always ends with the claim gate and an adversarial self-audit ("what still reads as AI?", "what did I add or drop?", "did any claim get stronger or weaker?"). See `CHANGELOG.md` for the full version history.

## Detector honesty

We benchmark against real detectors, and the result is not a promise. `evals/halo/replication/` scores the same 16 texts through two detectors and finds:

- **Detectors contradict each other.** Clever and ZeroGPT disagree on half the texts — including a real published columnist's paragraph that Clever scores 84% AI and ZeroGPT scores 0% human.
- **The base-model lever is real but narrow.** Regenerating through a base model lowers Clever's score, but ZeroGPT still flags most of it as AI — and **11 of 12 regenerated passages hallucinated** (fabricated names, dates, personas).
- **The only reliable signal is fidelity.** Did every fact survive? That is what `claim_gate.py` checks, and it is the one thing that is not detector-specific noise.

There is no "commonly detected as human" category worth targeting. The win
condition is instead: **(1) fidelity is 100%** — every fact survived, enforced
by `claim_gate.py` — and **(2) no detector confidently flags it** — the text
sits in the ambiguous zone where detectors disagree or score below their flag
threshold. Write plainly and specifically — that helps everywhere — and treat
every single-detector number as noise.

## What it does not do

Read this part. It matters.

This skill changes style: words, structure, rhythm, voice. It does **not** remove a cryptographic watermark like Google's SynthID, which is baked into generation itself and cannot be reliably edited out without wrecking the text. No tool can honestly promise a "0% AI" score — detectors are probabilistic, every one scores the same text differently, and our own cross-detector benchmark confirms they disagree on half of all texts.

It also will not plant grammar mistakes to look human, try to scramble a watermark, disguise where generated text was pasted into someone else's writing, or blur facts so they are harder to check.

The reason to use this is that AI detection is badly biased and gets real people in trouble. One Stanford study had seven detectors falsely flag 61% of TOEFL essays that humans actually wrote, because non-native English and tightly structured technical writing both look "too clean" to a scanner. Helping a real writer sound like themselves, so they are not falsely accused and so their work actually lands, is the point. Dressing up unread model output to pass it off where that is forbidden is not, and the skill will steer you away from that framing.

## Install

**Claude Code:** drop the `write-human/` folder into your skills directory (`~/.claude/skills/write-human/`), or package it and install:

```bash
zip -r write-human.skill write-human
```

Then double-click the `.skill` file, or point Claude Code at the folder.

**Claude Desktop / Cowork:** install the packaged `write-human.skill` file from the app.

The skill triggers on its own when you ask to humanize, de-slop, or fix the AI voice in a draft. You can also invoke it by name.

**Other agents:** the skill is a plain `SKILL.md` plus reference files, so it works with any tool that reads the [agentskills.io](https://agentskills.io) format (Cursor, Copilot CLI, OpenHands, and others). Drop the folder into that tool's skills directory.

**Tier 2 (optional):** the HALO tools are standard-library Python but need a locally-served base model. Pull one into [Ollama](https://ollama.com) (e.g. `qwen3-8b-base`) and set it in `configs/halo_default.yaml`. Tier 1 needs no model.

## How to use it

Give it a draft and ask:

> Humanize this. It sounds like ChatGPT wrote it.

> Rewrite this landing page copy so it doesn't read as AI.

> My essay keeps getting falsely flagged by a detector. Fix the voice without changing my argument.

You will get back a short diagnosis, a rewrite, an honest self-audit of what still reads synthetic, and a final version. Ask for "just the clean text" if you do not want the working.

## How this differs from a banned-word linter

There are good tools that hand you an exhaustive tiered list of AI words, a
severity score, and a flag-only mode. The `avoid-ai-writing` skill is one. This
is not that, on purpose. A blacklist tells you which words to delete; it cannot
tell you that the real problem is even rhythm, no point of view, and three
sentences in a row at the same length. `write-human` is the method: voice,
burstiness, concrete detail, and an adversarial self-audit, with a short word
list as a convenience rather than the main event. The two pair well. Rewrite
here for voice, then run a linter as a final pass if you want one.

## Feedback

Found a case where the skill fires when it shouldn't, or a rewrite that still
reads synthetic? Open an issue. See [CONTRIBUTING.md](CONTRIBUTING.md) for how
trigger tuning and new patterns get proposed.

## Credits

Built from six sources: a 2026 survey of third-generation detectors (RepreGuard, Exons-Detect, GigaCheck, GECScore, Pangram 4, agentic detection) read for what a style edit can and cannot honestly do, a deep research survey of the AI-detection and humanization literature (perplexity, burstiness, the base-model finding, watermarking, the false-positive studies), the base-model evasion research behind the HALO architecture (*Base Models Look Human To AI Detectors*; *Agents Can Use Base Models to Evade AI Detection*), the pattern catalog in [Wikipedia's "Signs of AI writing"](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) maintained by WikiProject AI Cleanup, a set of classic copywriting craft principles for the engagement layer, and the fidelity-first editing approach of [blader/humanizer](https://github.com/blader/humanizer) (MIT): keep every supported claim and invent nothing. See [NOTICE](NOTICE) and the comparison in [evals/comparison/REPORT.md](evals/comparison/REPORT.md).

## License

Apache License 2.0. See [LICENSE](LICENSE). Use it, fork it. Attribution and the license notice carry over per the terms.
