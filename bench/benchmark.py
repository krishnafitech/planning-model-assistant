"""Score the assistant on the three question sets in bench/.

  python bench/benchmark.py                 all sets, with and without synonyms
  python bench/benchmark.py --out docs/benchmark_run.md

tuning/   documentation and questions used to choose the built-in synonyms
second/   a different model, written separately; used once as held-out, then to set the cut-off
heldout/  a third model, written separately after the settings were fixed
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from planning_model_assistant.assistant import Assistant  # noqa: E402
from planning_model_assistant.evaluate import load_questions, score, summary  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out")
    p.add_argument("--details", help="write one row per question to this CSV")
    a = p.parse_args()
    out, rows = [], []
    for name in ("tuning", "second", "heldout"):
        folder = os.path.join(HERE, name)
        for syn in (False, True):
            bot = Assistant(os.path.join(folder, "docs"), synonyms=syn)
            res = score(bot, load_questions(os.path.join(folder, "questions.csv"), bot.sections))
            label = f"{name}, {'with' if syn else 'without'} built-in synonyms"
            out += [f"## {label}", "", f"{len(bot.sections)} sections, {len(res)} questions.", "", summary(res), ""]
            rows.append(res.assign(Run=label))
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    if a.details:
        import pandas as pd
        pd.concat(rows).to_csv(a.details, index=False)


if __name__ == "__main__":
    main()
