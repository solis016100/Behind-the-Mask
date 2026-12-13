from __future__ import annotations

import argparse
import json
import sys
from .engine import Engine


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Behind the Mask AI v0.2 CLI")
    parser.add_argument("question", nargs="*", help="ask once; omit for interactive mode")
    parser.add_argument("--json", action="store_true", help="emit structured JSON")
    args = parser.parse_args()
    engine = Engine()
    if args.question:
        result = engine.ask(" ".join(args.question))
        print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else result["answer"])
        return
    print("Behind the Mask AI v0.2 — type /quit to exit")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question in {"/quit", "/exit"}:
            break
        result = engine.ask(question)
        print(f"AI: {result['answer']}")
        print(f"    confidence={result['confidence']:.2f} method={result['method']} provenance={len(result['provenance'])}")


if __name__ == "__main__":
    main()

