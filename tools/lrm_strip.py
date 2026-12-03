#!/usr/bin/env python3
"""
Reasoning-model (LRM) artifact stripper (HALO Phase 4).

Reasoning models (DeepSeek-R1, o1/o3/o4) leave a detectable ghost: syllogistic
paragraph structure, epistemic deliberation markers, pathological symmetry, and
hyper-regularized pacing. This deterministic pre-processor strips the markers
and diagnoses the structure so the orchestrator can break it.

Usage:
  lrm_strip.py strip draft.txt > cleaned.txt     # remove epistemic markers
  lrm_strip.py diagnose draft.txt                # JSON report on LRM tells

Run strip BEFORE conditioning the base model; run diagnose to decide whether the
draft is LRM-origin at all.
"""

import argparse
import json
import re
import sys

MARKERS = [
    r"\bFrom a foundational standpoint,?\s*",
    r"\bUpon closer examination,?\s*",
    r"\bUnder this analytical framing,?\s*",
    r"\bTaken together,?\s*",
    r"\bIt is worth noting that\s*",
    r"\bIt is important to note that\s*",
    r"\bIt should be noted that\s*",
    r"\bOne could argue that\s*",
    r"\bNeedless to say,?\s*",
    r"\bIn light of the above,?\s*",
    r"\bTo summarize,?\s*",
    r"\bIn summary,?\s*",
    r"\bIn conclusion,?\s*",
    r"\bLet us now consider\s*",
    r"\bThis warrants consideration\s*",
]

SYLLOGISM_TRANSITIONS = [
    ("However", r"\bHowever\b"),
    ("Nevertheless", r"\bNevertheless\b"),
    ("Nonetheless", r"\bNonetheless\b"),
    ("Conversely", r"\bConversely\b"),
    ("On the one hand", r"\bOn the one hand\b"),
    ("On the other hand", r"\bOn the other hand\b"),
    ("In contrast", r"\bIn contrast\b"),
    ("Therefore", r"\bTherefore\b"),
    ("Thus", r"\bThus\b"),
    ("Hence", r"\bHence\b"),
    ("Consequently", r"\bConsequently\b"),
    ("This implies", r"\bThis implies\b"),
    ("It follows that", r"\bIt follows that\b"),
    ("Accordingly", r"\bAccordingly\b"),
]


def strip(text):
    out = text
    for m in MARKERS:
        out = re.sub(m, "", out)
    out = re.sub(r"[ \t]{2,}", " ", out)          # collapse double spaces
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)    # no space before punctuation
    out = re.sub(r"(^|[.!?]\s+)([a-z])",
                 lambda m: m.group(1) + m.group(2).upper(), out)
    return out.strip()


def diagnose(text):
    marker_hits = []
    for m in MARKERS:
        for match in re.finditer(m, text):
            marker_hits.append(match.group(0).strip())

    transitions = {}
    for name, pat in SYLLOGISM_TRANSITIONS:
        n = len(re.findall(pat, text))
        if n:
            transitions[name] = n

    on_one = len(re.findall(r"\bOn the one hand\b", text, re.IGNORECASE))
    on_other = len(re.findall(r"\bOn the other hand\b", text, re.IGNORECASE))

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    lens = [len(s.split()) for s in sentences]
    if lens:
        mean = sum(lens) / len(lens)
        var = sum((l - mean) ** 2 for l in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0.0
    else:
        cv = 0.0

    lrm_like = bool(marker_hits) or min(on_one, on_other) >= 1 or (cv and cv < 0.45)
    return {
        "epistemic_markers": marker_hits,
        "marker_count": len(marker_hits),
        "transition_words": transitions,
        "balanced_pair_count": min(on_one, on_other),
        "sentence_count": len(lens),
        "sentence_length_cv": round(cv, 3),
        "verdict": "lrm-like" if lrm_like else "not-lrm",
    }


def main():
    ap = argparse.ArgumentParser(description="LRM artifact stripper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("strip", help="remove epistemic markers")
    st.add_argument("input", help="input file, or '-' for stdin")
    dg = sub.add_parser("diagnose", help="report LRM tells")
    dg.add_argument("input", help="input file, or '-' for stdin")
    args = ap.parse_args()

    text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()

    if args.cmd == "strip":
        print(strip(text))
    else:
        print(json.dumps(diagnose(text), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
