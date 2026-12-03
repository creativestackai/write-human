#!/usr/bin/env python3
"""
HALO router.

Checks local base-model backend availability and prints the routing decision.

Usage:
  router.py check                  # exit 0 if backend ready, 1 if not
  router.py route --draft f.txt    # auto-classify + route (JSON)
  router.py route --type factual   # route with explicit type (JSON)

The orchestrator reads the decision and follows it; auto-classification is a
heuristic and may be overridden with --type.
"""

import argparse
import json
import re
import sys
import urllib.request

NARRATIVE = {"narrative", "creative", "personal_essay"}
FACTUAL = {"factual", "technical", "academic", "citation_heavy",
           "instruction_following", "legal", "clinical"}


def check_backend(host="http://localhost:11434", model="qwen3-8b-base"):
    try:
        req = urllib.request.Request(host.rstrip("/") + "/api/tags")
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))
        names = [m.get("name", "") for m in data.get("models", [])]
        has_model = any(n.split(":")[0] == model or n == model for n in names)
        return has_model, names
    except Exception:
        return False, []


def classify(text):
    lrm = len(re.findall(
        r"(foundational standpoint|upon closer examination|analytical framing|"
        r"taken together|on the one hand)", text, re.IGNORECASE))
    citations = len(re.findall(
        r"\[\d+\]|\(\d{4}\)|according to|\bstudy\b|\bpaper\b|\bet al\b", text, re.IGNORECASE))
    numbers = len(re.findall(r"\b\d{4}\b|\b\d+(\.\d+)?%", text))
    first_person = bool(re.search(r"\bI (remember|spoke|went|saw|think|felt|was)\b", text, re.IGNORECASE))
    if lrm >= 2:
        return "lrm"
    if citations >= 3 or numbers >= 4:
        return "factual"
    if first_person:
        return "narrative"
    return "mixed"


def route(draft_type, backend_ok):
    if not backend_ok:
        return {"tier": 1, "reason": "no local base-model backend", "hip_allowed": False}
    if draft_type in NARRATIVE:
        return {"tier": 2, "path": "halo_or_hip", "hip_allowed": True}
    if draft_type == "lrm":
        return {"tier": 2, "path": "halo", "pre": "strip_lrm", "hip_allowed": False}
    return {"tier": 2, "path": "halo", "hip_allowed": False}  # factual / technical / mixed


def main():
    ap = argparse.ArgumentParser(description="HALO router")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="check backend availability")
    rt = sub.add_parser("route", help="print routing decision")
    rt.add_argument("--draft", help="draft file to auto-classify")
    rt.add_argument("--type", help="explicit draft type")
    rt.add_argument("--host", default="http://localhost:11434")
    rt.add_argument("--model", default="qwen3-8b-base")
    args = ap.parse_args()

    if args.cmd == "check":
        ok, names = check_backend()
        print(json.dumps({"backend_ok": ok, "models": names}))
        sys.exit(0 if ok else 1)

    backend_ok, names = check_backend(args.host, args.model)
    draft_type = args.type
    if draft_type is None and args.draft:
        with open(args.draft, encoding="utf-8") as f:
            draft_type = classify(f.read())
    if draft_type is None:
        draft_type = "mixed"

    decision = route(draft_type, backend_ok)
    decision["draft_type"] = draft_type
    decision["models"] = names
    print(json.dumps(decision, indent=2))
    sys.exit(0 if decision["tier"] == 2 else 1)


if __name__ == "__main__":
    main()
