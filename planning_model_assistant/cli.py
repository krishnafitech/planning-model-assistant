"""Command line entry point.

  planning-model-assistant demo --out demo_docs
  planning-model-assistant ask --docs model_docs "How do workers load?"
  planning-model-assistant chat --docs model_docs --log not_found.csv
  planning-model-assistant evaluate --docs model_docs --questions questions.csv
"""
import argparse
import csv
import datetime
import os
import sys

from .assistant import Assistant
from .demo import write_demo_docs
from .evaluate import load_questions, score, summary

DEMO_QUESTIONS = [
    "When do GL actuals load?",
    "What happens to unmapped accounts?",
    "How is benefits calculated?",
    "What feeds Gross_Margin?",
    "Where is Revenue_Total used?",
    "What depends on Base_Salary?",
    "What is the tax rate in Brazil?",
]


def log_not_found(path, question, answer):
    """Add an unanswered question to a CSV, to grow synonyms.csv or the documentation from."""
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["Date", "Question", "Closest_Sections"])
        w.writerow([datetime.date.today().isoformat(), question, " | ".join(answer.closest)])


def main(argv=None):
    p = argparse.ArgumentParser(prog="planning-model-assistant",
                                description="Answer questions about a planning model from its documentation, with sources.")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="write sample model documentation and ask sample questions")
    d.add_argument("--out", default="demo_docs")
    a1 = sub.add_parser("ask", help="ask one question")
    a1.add_argument("--docs", required=True, help="folder with .md/.txt documentation and optional formulas.csv")
    a1.add_argument("question")
    a1.add_argument("--log", help="add the question to this CSV when it is not found")
    c = sub.add_parser("chat", help="ask questions in a loop (blank line to exit)")
    c.add_argument("--docs", required=True)
    c.add_argument("--log", help="add questions that are not found to this CSV")
    e = sub.add_parser("evaluate", help="score the assistant on questions with known answers")
    e.add_argument("--docs", required=True)
    e.add_argument("--questions", required=True, help="CSV with columns Question, Type, Expected")
    e.add_argument("--out", help="write one row per question to this CSV")
    a = p.parse_args(argv)

    try:
        if a.cmd == "demo":
            assistant = Assistant(write_demo_docs(a.out))
            for q in DEMO_QUESTIONS:
                print(f"Q: {q}\n{assistant.ask(q).render()}\n")
            return 0
        assistant = Assistant(a.docs)
        if a.cmd == "evaluate":
            result = score(assistant, load_questions(a.questions, assistant.sections))
            print(summary(result))
            if a.out:
                result.to_csv(a.out, index=False)
            return 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if a.cmd == "ask":
        ans = assistant.ask(a.question)
        print(ans.render())
        if a.log and not ans.found:
            log_not_found(a.log, a.question, ans)
        return 0 if ans.found else 1
    while True:
        try:
            q = input("> ").strip()
        except EOFError:
            break
        if not q:
            break
        ans = assistant.ask(q)
        print(ans.render() + "\n")
        if a.log and not ans.found:
            log_not_found(a.log, q, ans)
    return 0


if __name__ == "__main__":
    sys.exit(main())
