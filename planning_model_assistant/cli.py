"""Command line entry point.

  planning-model-assistant demo --out demo_docs
  planning-model-assistant ask --docs model_docs "How do workers load?"
  planning-model-assistant chat --docs model_docs
"""
import argparse
import sys

from .assistant import Assistant
from .demo import write_demo_docs

DEMO_QUESTIONS = [
    "When do GL actuals load?",
    "What happens to unmapped accounts?",
    "How is benefits calculated?",
    "What feeds Gross_Margin?",
    "Where is Revenue_Total used?",
    "What is the tax rate in Brazil?",
]


def main(argv=None):
    p = argparse.ArgumentParser(prog="planning-model-assistant",
                                description="Answer questions about a planning model from its documentation, with sources.")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="write sample model documentation and ask sample questions")
    d.add_argument("--out", default="demo_docs")
    a1 = sub.add_parser("ask", help="ask one question")
    a1.add_argument("--docs", required=True, help="folder with .md/.txt documentation and optional formulas.csv")
    a1.add_argument("question")
    c = sub.add_parser("chat", help="ask questions in a loop (blank line to exit)")
    c.add_argument("--docs", required=True)
    a = p.parse_args(argv)

    try:
        if a.cmd == "demo":
            assistant = Assistant(write_demo_docs(a.out))
            for q in DEMO_QUESTIONS:
                print(f"Q: {q}\n{assistant.ask(q).render()}\n")
            return 0
        assistant = Assistant(a.docs)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if a.cmd == "ask":
        ans = assistant.ask(a.question)
        print(ans.render())
        return 0 if ans.found else 1
    while True:
        try:
            q = input("> ").strip()
        except EOFError:
            break
        if not q:
            break
        print(assistant.ask(q).render() + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
