#!/usr/bin/env python3
"""
Base-model raw-completion sampler (HALO).

Samples raw continuations from a locally-served BASE model — no chat template,
no system prompt. The orchestrator feeds a continuation prefix; the base model
continues it. N candidate continuations are returned with deterministic span IDs.

Backends:
  ollama  (default) — POST {host}/api/generate  with raw:true
  openai  — POST {host}/completions  (OpenAI-compatible, e.g. vLLM)

Usage:
  base_sampler.py --prompt "The office opened in" --n 4
  base_sampler.py --prompt-file prefix.txt --n 4 --call 3
  echo "The office opened in" | base_sampler.py --stdin --n 4

Output (JSON to stdout):
  {"call": 1, "model": "qwen3-8b-base",
   "candidates": [{"id": "c1.1", "text": "..."}, ...]}

The orchestrator references candidates by id in the splice manifest. Continuation
prefixes only — do NOT send instruction prompts ("Rewrite this ..."); feed
preceding text and let the base model continue.
"""

import argparse
import json
import sys
import urllib.request

DEFAULTS = {
    "host": "http://localhost:11434",   # Ollama base; for openai, include /v1
    "model": "qwen3-8b-base",
    "temperature": 1.05,
    "top_p": 0.95,
    "top_k": 40,
    "max_tokens": 256,
    "n": 4,
}


def _ollama_generate(prompt, host, model, temp, top_p, top_k, max_tokens):
    payload = {
        "model": model,
        "prompt": prompt,
        "raw": True,          # send the prompt verbatim, no chat template
        "stream": False,
        "options": {
            "temperature": temp,
            "top_p": top_p,
            "top_k": top_k,
            "num_predict": max_tokens,
        },
    }
    req = urllib.request.Request(
        host.rstrip("/") + "/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data.get("response", "").strip()


def _openai_complete(prompt, host, model, temp, top_p, n, max_tokens):
    payload = {
        "model": model,
        "prompt": prompt,
        "temperature": temp,
        "top_p": top_p,
        "max_tokens": max_tokens,
        "n": n,
    }
    req = urllib.request.Request(
        host.rstrip("/") + "/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    return [c.get("text", "").strip() for c in data.get("choices", [])]


def main():
    ap = argparse.ArgumentParser(description="HALO base-model raw-completion sampler")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--prompt", help="continuation prefix (inline)")
    src.add_argument("--prompt-file", help="continuation prefix (file)")
    src.add_argument("--stdin", action="store_true", help="continuation prefix (stdin)")
    ap.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--host", default=DEFAULTS["host"])
    ap.add_argument("--model", default=DEFAULTS["model"])
    ap.add_argument("--n", type=int, default=DEFAULTS["n"])
    ap.add_argument("--temp", type=float, default=DEFAULTS["temperature"])
    ap.add_argument("--top-p", type=float, default=DEFAULTS["top_p"])
    ap.add_argument("--top-k", type=int, default=DEFAULTS["top_k"])
    ap.add_argument("--max-tokens", type=int, default=DEFAULTS["max_tokens"])
    ap.add_argument("--call", type=int, default=1, help="call number, used in span IDs")
    args = ap.parse_args()

    if args.prompt:
        prompt = args.prompt
    elif args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            prompt = f.read()
    else:
        prompt = sys.stdin.read()

    if args.backend == "ollama":
        texts = [
            _ollama_generate(prompt, args.host, args.model,
                             args.temp, args.top_p, args.top_k, args.max_tokens)
            for _ in range(args.n)
        ]
    else:
        texts = _openai_complete(prompt, args.host, args.model,
                                 args.temp, args.top_p, args.n, args.max_tokens)

    candidates = [
        {"id": "c{}.{}".format(args.call, i + 1), "text": t}
        for i, t in enumerate(texts) if t
    ]
    sys.stdout.write(json.dumps(
        {"call": args.call, "model": args.model, "candidates": candidates},
        ensure_ascii=False,
    ) + "\n")


if __name__ == "__main__":
    main()
