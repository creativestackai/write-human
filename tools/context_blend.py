#!/usr/bin/env python3
"""
Mixed-authorship context extractor (HALO Phase 4).

When editing one AI-drafted section inside a larger human document, GigaCheck-
style detectors localize the authorship boundary as a sharp transition. To
blend it, the orchestrator feeds the surrounding HUMAN text to the base model
as its continuation prefix, so the spliced section emerges from the author's own
voice instead of a clean cut.

This tool extracts that context. The target span is given as character offsets.

Usage:
  context_blend.py --doc doc.txt --start 500 --end 900 --words 300

Output (JSON):
  {"lead": "...", "target": "...", "tail": "..."}
  lead  = ~words before the target  -> use as the base-model prefix
  tail  = ~words after the target   -> use to check the trailing boundary
"""

import argparse
import json


def words_before(text, char_start, n):
    toks = text[:char_start].split()
    return " ".join(toks[-n:]) if toks else ""


def words_after(text, char_end, n):
    toks = text[char_end:].split()
    return " ".join(toks[:n]) if toks else ""


def main():
    ap = argparse.ArgumentParser(description="mixed-authorship context extractor")
    ap.add_argument("--doc", required=True, help="full document file")
    ap.add_argument("--start", type=int, required=True, help="target span start (char offset)")
    ap.add_argument("--end", type=int, required=True, help="target span end (char offset)")
    ap.add_argument("--words", type=int, default=300, help="context words on each side")
    args = ap.parse_args()

    with open(args.doc, encoding="utf-8") as f:
        doc = f.read()

    print(json.dumps({
        "lead": words_before(doc, args.start, args.words),
        "target": doc[args.start:args.end],
        "tail": words_after(doc, args.end, args.words),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
