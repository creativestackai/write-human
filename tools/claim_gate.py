#!/usr/bin/env python3
"""
Automated factual & semantic preservation gate (HALO Phase 3).

Extracts the high-signal content that must survive a rewrite — numbers, years,
citations, quotes, hedges, and named entities — then verifies it survived a
transform (HALO splice or HIP paraphrase). A deterministic stdlib gate: no LLM
judge, no network.

Flow (orchestrator):
  1. claim_gate.py extract source.txt > claims.json   (BEFORE rewriting)
  2. ... run HALO splice or HIP paraphrase ...
  3. claim_gate.py check transformed.txt --claims claims.json
     (exit 0 = pass, 2 = fidelity below threshold -> re-sample the chunk)

This is a token-level lock, not a full semantic judge. It catches the drift that
matters most — dropped numbers, vanished citations, stripped hedges — not every
possible paraphrase. For clinical/legal/high-stakes content, use --strict, which
also requires 100% survival of numbers and citations.

Exit codes: 0 = pass, 2 = fidelity below threshold, 1 = usage/IO error.
"""

import argparse
import json
import re
import sys

# --- extraction regexes -------------------------------------------------

YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
NUMBER_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s?(?:%|percent|k|m|b|million|billion|thousand|cr|crore|lakh)?\b",
    re.IGNORECASE,
)
CITATION_BRACKET = re.compile(r"\[\d+(?:[,\-\s]\d+)*\]")
CITATION_PAREN = re.compile(r"\([A-Z][A-Za-z\u00C0-\u017F' -]+,\s*\d{4}\)")
QUOTE_RE = re.compile(r"[\u201C\u201D\"']([^\u201C\u201D\"']{6,})[\u201C\u201D\"']")
HEDGE_RE = re.compile(
    r"\b(?:may|might|could|perhaps|possibly|likely|unlikely|suggests?|appears?|seems?|"
    r"about|approximately|roughly|nearly|almost|provided that|provided|unless|"
    r"allegedly|reportedly)\b",
    re.IGNORECASE,
)
ENTITY_RE = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}\b")

STOP = {
    "The", "A", "An", "This", "That", "These", "Those", "It", "Its", "He",
    "His", "She", "Her", "We", "Our", "They", "Their", "There", "Here", "But",
    "And", "Or", "So", "Yet", "Nor", "For", "If", "When", "While", "Where",
    "Which", "Who", "Whom", "In", "On", "At", "By", "To", "Of", "From", "With",
    "As", "Is", "Are", "Was", "Were", "Be", "Been", "Being", "Not", "No", "All",
    "Each", "Every", "Both", "Some", "Any", "Most", "Many", "Much", "More",
    "Few", "Less", "Also", "However", "Therefore", "Thus", "Because",
    "Although", "Though", "Despite", "Between", "During", "Since", "Until",
    "After", "Before", "Once", "Often", "Always", "Never", "Sometimes",
    "Usually", "Now", "Then", "Still", "Just", "Only", "Even", "Very", "Such",
    "Other", "Another", "Same", "Different", "New", "Old", "First", "Second",
    "Last", "Next", "One", "Two", "Three",
    "According", "Roughly", "Approximately", "Notably", "Interestingly",
    "Importantly", "Moreover", "Furthermore", "Unfortunately", "Thankfully",
    "Perhaps", "Indeed", "Clearly", "Obviously", "Certainly",
}


def _uniq(seq):
    seen = []
    for x in seq:
        if x not in seen:
            seen.append(x)
    return seen


def extract(text):
    entities = []
    for m in ENTITY_RE.finditer(text):
        words = m.group(0).split()
        while words and words[0] in STOP:
            words = words[1:]
        if not words:
            continue
        if len(words) == 1 and words[0] in STOP:
            continue
        entities.append(" ".join(words))

    numbers = _uniq(m.group(0).strip() for m in NUMBER_RE.finditer(text))
    years = _uniq(m.group(0) for m in YEAR_RE.finditer(text))
    citations = _uniq(m.group(0).strip() for m in CITATION_BRACKET.finditer(text))
    citations += _uniq(m.group(0).strip() for m in CITATION_PAREN.finditer(text))
    citations = _uniq(citations)
    quotes = _uniq(m.group(1).strip() for m in QUOTE_RE.finditer(text))
    hedges = _uniq(m.group(0).lower() for m in HEDGE_RE.finditer(text))

    return {
        "word_count": len(text.split()),
        "sentence_count": len(re.findall(r"[.!?]+(?:\s|$)", text)),
        "numbers": numbers,
        "years": years,
        "citations": citations,
        "quotes": quotes,
        "hedges": hedges,
        "entities": _uniq(entities),
    }


# --- checking -----------------------------------------------------------

WEIGHTS = {"numbers": 0.30, "citations": 0.25, "quotes": 0.15,
           "entities": 0.15, "hedges": 0.15}
CASE_SENSITIVE = {"quotes", "citations"}


def _survive(items, text, cs):
    if not items:
        return 1.0, []
    present = []
    missing = []
    for it in items:
        hit = (it in text) if cs else (it.lower() in text.lower())
        (present if hit else missing).append(it)
    return len(present) / len(items), missing


def check(transformed, claims, threshold=0.90, strict=False):
    scores, missing = {}, {}
    for cat in WEIGHTS:
        r, miss = _survive(claims.get(cat, []), transformed, cat in CASE_SENSITIVE)
        scores[cat] = r
        missing[cat] = miss

    fidelity = sum(WEIGHTS[c] * scores[c] for c in WEIGHTS)

    src_wc = claims.get("word_count") or 1
    dst_wc = len(transformed.split())
    ratio = dst_wc / src_wc

    passed = fidelity >= threshold
    if strict:
        passed = passed and scores["numbers"] == 1.0 and scores["citations"] == 1.0

    report = {
        "fidelity": round(fidelity, 3),
        "category_scores": {c: round(scores[c], 3) for c in WEIGHTS},
        "missing": {c: missing[c] for c in WEIGHTS if missing[c]},
        "length": {"source_words": src_wc, "transformed_words": dst_wc,
                   "ratio": round(ratio, 2)},
        "threshold": threshold,
        "strict": strict,
        "passed": passed,
    }
    return report, passed


def main():
    ap = argparse.ArgumentParser(description="HALO claim/fact preservation gate")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ex = sub.add_parser("extract", help="extract locked claims from source text")
    ex.add_argument("source", help="source text file, or '-' for stdin")

    chk = sub.add_parser("check", help="verify a transform preserved the claims")
    chk.add_argument("transformed", help="transformed text file, or '-' for stdin")
    chk.add_argument("--claims", required=True, help="claims JSON from 'extract'")
    chk.add_argument("--threshold", type=float, default=0.90)
    chk.add_argument("--strict", action="store_true",
                     help="also require 100% survival of numbers and citations")
    args = ap.parse_args()

    if args.cmd == "extract":
        text = sys.stdin.read() if args.source == "-" else open(args.source, encoding="utf-8").read()
        print(json.dumps(extract(text), ensure_ascii=False, indent=2))
        return

    text = sys.stdin.read() if args.transformed == "-" else open(args.transformed, encoding="utf-8").read()
    claims = json.load(open(args.claims, encoding="utf-8"))
    report, passed = check(text, claims, args.threshold, args.strict)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if passed else 2)


if __name__ == "__main__":
    main()
