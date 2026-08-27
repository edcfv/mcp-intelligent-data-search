#!/usr/bin/env python3
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.router import route

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); args = parser.parse_args()
    questions = json.loads((args.dataset / "questions.json").read_text(encoding="utf-8"))
    wrong = [(item["q"], item["tool"], route(item["q"]).tool) for item in questions if item["tool"] != route(item["q"]).tool]
    print(f"total={len(questions)} correct={len(questions)-len(wrong)} accuracy={(len(questions)-len(wrong))/len(questions):.1%}")
    for question, expected, actual in wrong: print(f"WRONG expected={expected} actual={actual} question={question}")
    raise SystemExit(1 if wrong else 0)
