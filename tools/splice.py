#!/usr/bin/env python3
"""
Pointer-tag splicer (HALO).

Assembles a pointer manifest into final text and computes the copy rate p.

Manifest (JSON):
  {"spans": [
    {"src": "user", "start": 0, "end": 120},
    {"src": "base", "id": "c1.2"},
    {"src": "glue", "text": " but "}
  ]}

Pools:
  --user-file   the user's original text (for src:user spans)
  --base-file   JSON from base_sampler.py (for src:base spans)
  --manifest    the pointer manifest (default: read from stdin)

Output:
  assembled text -> stdout
  copy-rate report -> stderr

Exit codes: 0 = ok, 2 = p outside [p_min, p_max] (warning), 1 = error.
"""

import argparse
import json
import sys


def load_base_pool(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    pool = {}
    for c in data.get("candidates", []):
        pool[c["id"]] = c["text"]
    return pool


def resolve(span, user_text, base_pool):
    src = span.get("src")
    if src == "user":
        return user_text[span.get("start", 0):span.get("end", len(user_text))]
    if src == "base":
        # accept either a full candidate id, or sample+cand (c1 + 2 -> c1.2)
        key = span.get("id") or "{}.{}".format(span.get("sample"), span.get("cand", 1))
        return base_pool.get(key, "")
    if src == "glue":
        return span.get("text", "")
    raise ValueError("unknown span src {!r}".format(src))


def main():
    ap = argparse.ArgumentParser(description="HALO pointer-tag splicer")
    ap.add_argument("--manifest", help="pointer manifest JSON (default: stdin)")
    ap.add_argument("--user-file", help="the user's original text")
    ap.add_argument("--base-file", help="base_sampler.py output JSON")
    ap.add_argument("--p-min", type=float, default=0.75)
    ap.add_argument("--p-max", type=float, default=0.90)
    args = ap.parse_args()

    if args.manifest:
        with open(args.manifest, encoding="utf-8") as f:
            manifest = json.load(f)
    else:
        manifest = json.load(sys.stdin)

    user_text = ""
    if args.user_file:
        with open(args.user_file, encoding="utf-8") as f:
            user_text = f.read()

    base_pool = load_base_pool(args.base_file) if args.base_file else {}

    spans = manifest.get("spans", [])
    pieces = []
    copied = 0
    total = 0
    for span in spans:
        text = resolve(span, user_text, base_pool)
        pieces.append(text)
        n = len(text.split())
        total += n
        if span.get("src") in ("user", "base"):
            copied += n

    assembled = "".join(pieces)
    p = copied / total if total else 0.0

    sys.stderr.write("copy rate p = {:.3f}  (copied {}/{} tokens)\n".format(p, copied, total))
    if p < args.p_min:
        sys.stderr.write("WARNING: p {:.3f} below target {:.2f} (too much glue / orchestrator prose)\n".format(p, args.p_min))
        code = 2
    elif p > args.p_max:
        sys.stderr.write("WARNING: p {:.3f} above target {:.2f} (near-verbatim)\n".format(p, args.p_max))
        code = 2
    else:
        sys.stderr.write("OK: p in [{:.2f}, {:.2f}]\n".format(args.p_min, args.p_max))
        code = 0

    sys.stdout.write(assembled + "\n")
    sys.exit(code)


if __name__ == "__main__":
    main()
