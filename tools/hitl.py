#!/usr/bin/env python3
"""
Human-in-the-loop rewrite workflow (Phase 6).

The R&D conclusion behind this skill: instruction-tuned rewriting scores ~100%
on AI detectors no matter what you do to its style, and base-model regeneration
lowers one detector but hallucinates. The only text that reliably reads human
is text a human finished. So the workflow is:

  1. The AI produces a faithful BASE (author-matched voice) + variants.
  2. hitl.py prepare  -> a hand-off the human can actually use: the draft,
     the locked claims that MUST survive, the base, and edit guidance.
  3. The human edits (the only step that reliably clears detectors).
  4. hitl.py check    -> fidelity gate (claim_gate) + an edit trail (diff)
     showing what changed and whether any locked claim drifted.

Detector scores are collected separately in the browser (free Clever/ZeroGPT
web UIs) and recorded as diagnostics, not targets. This tool is deterministic
and stdlib-only: it owns the two things that must be guaranteed, not guessed —
fidelity and the record of what the human changed.

Usage:
  hitl.py prepare --draft draft.txt [--sample sample.txt] [--base base.txt]
                  [--variant v1.txt --variant v2.txt] [--out handoff.md]
  hitl.py check --draft draft.txt --edited edited.txt [--base base.txt]
                [--claims claims.json] [--strict] [--out report.json]

Exit codes: 0 = pass (fidelity >= threshold), 2 = fidelity below threshold,
1 = usage/IO error.
"""

import argparse
import difflib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claim_gate import extract as gate_extract  # noqa: E402
from claim_gate import check as gate_check     # noqa: E402


def _read(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


# --- prepare ------------------------------------------------------------

CLAIM_LABELS = [
    ("numbers", "Numbers"),
    ("years", "Years"),
    ("citations", "Citations"),
    ("quotes", "Quotes"),
    ("hedges", "Hedges / conditions"),
    ("entities", "Names / entities"),
]


def _format_claims(claims):
    lines = []
    for key, label in CLAIM_LABELS:
        items = claims.get(key, [])
        if items:
            lines.append("**{}** ({}): {}".format(
                label, len(items), ", ".join("`{}`".format(i) for i in items)))
    if not lines:
        lines.append("_No machine-extractable claims found. Preserve meaning manually._")
    return lines


def prepare(draft, sample=None, base=None, variants=None, out=None):
    claims = gate_extract(draft)
    parts = [
        "# Write-human hand-off",
        "",
        "Edit the base below in your own words. Two rules:",
        "",
        "1. **Change how it sounds, never what it says.** Every fact below must survive.",
        "2. **Finish it yourself.** The last pass is yours — that is what makes it read human.",
        "",
        "## What must survive your edits",
        "",
    ]
    parts += ["- " + l for l in _format_claims(claims)]
    parts.append("")

    if base:
        parts += ["## The base (edit this, don't start over)", "", base.strip(), ""]

    if variants:
        parts += ["## Structural variants (pick one opening, or mix)", ""]
        for i, v in enumerate(variants, 1):
            parts += ["### Variant {}".format(i), "", v.strip(), ""]

    parts += ["## The original draft (for reference)", "", draft.strip(), ""]

    if sample:
        parts += [
            "## Voice sample (style only — its facts are not yours to borrow)",
            "", sample.strip(), "",
        ]

    parts += [
        "## After you edit",
        "",
        "Run `python3 tools/hitl.py check --draft draft.txt --edited your_edit.txt`",
        "to verify every locked claim survived and to see your edit trail.",
        "",
    ]

    text = "\n".join(parts)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
    return text


# --- check --------------------------------------------------------------

def edit_trail(draft, edited, max_edits=12):
    """Word-level diff: what changed, and how much."""
    a = draft.split()
    b = edited.split()
    sm = difflib.SequenceMatcher(None, a, b)
    stats = {"equal": 0, "insert": 0, "delete": 0, "replace": 0}
    trail = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            stats["equal"] += i2 - i1
            continue
        n_del, n_ins = i2 - i1, j2 - j1
        if tag == "insert":
            stats["insert"] += n_ins
        elif tag == "delete":
            stats["delete"] += n_del
        else:
            stats["replace"] += max(n_del, n_ins)
        trail.append({
            "op": tag,
            "draft": " ".join(a[i1:i2]),
            "edited": " ".join(b[j1:j2]),
        })
    total = len(a)
    stats["changed_words"] = stats["insert"] + stats["delete"] + stats["replace"]
    stats["change_ratio"] = round(stats["changed_words"] / total, 3) if total else 0.0
    stats["total_words"] = total
    trail.sort(key=lambda e: len(e["draft"]) + len(e["edited"]), reverse=True)
    return stats, trail[:max_edits]


def check_workflow(draft, edited, claims=None, base=None,
                   threshold=0.90, strict=False, out=None):
    if claims is None:
        claims = gate_extract(draft)
    report, passed = gate_check(edited, claims, threshold, strict)
    stats, trail = edit_trail(draft, edited)

    result = {
        "fidelity": report,
        "edit_trail_stats": stats,
        "top_edits": trail,
        "verdict": "pass" if passed else "fail",
    }

    if base:
        bstats, btrail = edit_trail(base, edited)
        result["human_delta_from_base"] = {"stats": bstats, "top_edits": btrail}

    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    return result, passed


def main():
    ap = argparse.ArgumentParser(description="Human-in-the-loop rewrite workflow")
    sub = ap.add_subparsers(dest="cmd", required=True)

    prep = sub.add_parser("prepare", help="build the human hand-off")
    prep.add_argument("--draft", required=True)
    prep.add_argument("--sample", help="author's writing sample (voice only)")
    prep.add_argument("--base", help="AI's author-matched base rewrite")
    prep.add_argument("--variant", action="append", help="structural variant (repeatable)")
    prep.add_argument("--out", help="output markdown path (default: stdout)")

    chk = sub.add_parser("check", help="verify fidelity + show edit trail")
    chk.add_argument("--draft", required=True)
    chk.add_argument("--edited", required=True)
    chk.add_argument("--claims", help="claims JSON (default: extract from draft)")
    chk.add_argument("--base", help="AI base rewrite (diff the human's changes against it)")
    chk.add_argument("--threshold", type=float, default=0.90)
    chk.add_argument("--strict", action="store_true")
    chk.add_argument("--out", help="output JSON path (default: stdout)")

    args = ap.parse_args()

    if args.cmd == "prepare":
        draft = _read(args.draft)
        sample = _read(args.sample) if args.sample else None
        base = _read(args.base) if args.base else None
        variants = [_read(v) for v in args.variant] if args.variant else None
        text = prepare(draft, sample, base, variants, args.out)
        if not args.out:
            print(text)
        else:
            print("wrote {}".format(args.out))
        return

    draft = _read(args.draft)
    edited = _read(args.edited)
    claims = json.load(open(args.claims, encoding="utf-8")) if args.claims else None
    base = _read(args.base) if args.base else None
    result, passed = check_workflow(
        draft, edited, claims, base, args.threshold, args.strict, args.out)
    if not args.out:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("wrote {}; verdict={}".format(args.out, result["verdict"]))
    sys.exit(0 if passed else 2)


if __name__ == "__main__":
    main()
