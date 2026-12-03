#!/usr/bin/env python3
"""
HALO evaluation harness (Phase 5).

Measures, for one draft -> transformed pair:
  - fidelity      (claim_gate: did numbers/citations/quotes/entities/hedges survive)
  - copy rate p   (splice logic: what fraction of tokens came from base/user spans)
  - fluency       (deterministic seam/typo heuristics on the assembled text)
  - length ratio  (compression/expansion vs the source)

Usage:
  evaluate.py --draft draft.txt --output out.txt --claims claims.json
  evaluate.py --draft draft.txt --output out.txt --claims claims.json \
              --manifest m.json --base b.json --user u.txt

Exit 0 if fidelity >= threshold, else 2 (re-sample).
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claim_gate import check as gate_check  # noqa: E402


def fluency_issues(text):
    issues = []
    if re.search(r" {2,}", text):
        issues.append("double space")
    if re.search(r"\s+[,.;:!?]", text):
        issues.append("space before punctuation")
    dup = set(re.findall(r"\b(\w+)\s+\1\b", text, re.IGNORECASE))
    if dup:
        issues.append("repeated word: " + ", ".join(sorted(dup)))
    for q in ['"', "'"]:
        if text.count(q) % 2 != 0:
            issues.append("unmatched " + q)
    for o, c in (("(", ")"), ("[", "]")):
        if text.count(o) != text.count(c):
            issues.append("unbalanced " + o + c)
    return issues


def copy_rate(manifest, base_pool, user_text):
    total = copied = 0
    for span in manifest.get("spans", []):
        src = span.get("src")
        if src == "user":
            t = user_text[span.get("start", 0):span.get("end", len(user_text))]
        elif src == "base":
            key = span.get("id") or "{}.{}".format(span.get("sample"), span.get("cand", 1))
            t = base_pool.get(key, "")
        else:
            t = span.get("text", "")
        n = len(t.split())
        total += n
        if src in ("user", "base"):
            copied += n
    return {"p": round(copied / total, 3) if total else 0.0,
            "copied_tokens": copied, "total_tokens": total}


def main():
    ap = argparse.ArgumentParser(description="HALO evaluation harness")
    ap.add_argument("--draft", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--manifest", help="pointer manifest JSON (for copy rate)")
    ap.add_argument("--base", help="base_sampler output JSON (for copy rate)")
    ap.add_argument("--user", help="user source text (for copy rate)")
    ap.add_argument("--threshold", type=float, default=0.90)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    draft = open(args.draft, encoding="utf-8").read()
    out = open(args.output, encoding="utf-8").read()
    claims = json.load(open(args.claims, encoding="utf-8"))

    report, passed = gate_check(out, claims, args.threshold, args.strict)
    report["fluency_issues"] = fluency_issues(out)
    report["length_ratio"] = round(len(out.split()) / (len(draft.split()) or 1), 2)

    if args.manifest and args.base:
        base_pool = {}
        data = json.load(open(args.base, encoding="utf-8"))
        for c in data.get("candidates", []):
            base_pool[c["id"]] = c["text"]
        user_text = open(args.user, encoding="utf-8").read() if args.user else ""
        report["copy_rate"] = copy_rate(
            json.load(open(args.manifest, encoding="utf-8")), base_pool, user_text)
    else:
        report["copy_rate"] = None

    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if passed else 2)


if __name__ == "__main__":
    main()
