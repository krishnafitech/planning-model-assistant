"""How much does a team's own synonym list help on questions the team has not seen?

  python bench/team_synonyms.py
  python bench/team_synonyms.py --out docs/team_synonyms_run.md

The heldout set has 30 questions in everyday words. Every second one (15 questions)
plays the part of the not-found log a team would collect. bench/heldout/team_synonyms.csv
was written from those 15 questions and the sections they belong to, without looking at
the other 15. The script scores both halves, and the other question types, with and
without that list. Everything is synthetic.
"""
import argparse
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from planning_model_assistant.assistant import Assistant  # noqa: E402
from planning_model_assistant.evaluate import load_questions, score  # noqa: E402


def run():
    folder = os.path.join(HERE, "heldout")
    with tempfile.TemporaryDirectory() as tmp:
        docs = os.path.join(tmp, "docs")
        shutil.copytree(os.path.join(folder, "docs"), docs)
        base = Assistant(docs, synonyms=True)
        questions = load_questions(os.path.join(folder, "questions.csv"), base.sections)
        before = score(base, questions)
        shutil.copy(os.path.join(folder, "team_synonyms.csv"), os.path.join(docs, "synonyms.csv"))
        after = score(Assistant(docs, synonyms=True), questions)
    everyday = [i for i in before.index if before.Type[i] == "everyday"]
    groups = {
        "Everyday words, the 15 the list was written from": everyday[0::2],
        "Everyday words, the 15 not seen": everyday[1::2],
        "Documentation's own words": [i for i in before.index if before.Type[i] == "documentation"],
    }
    rows = []
    for name, idx in groups.items():
        for label, res in (("built-in list only", before), ("with the team list", after)):
            g = res.loc[idx]
            rows.append((name, label, len(g), int((g.Answered & g.Right).sum()), int((g.Answered & ~g.Right).sum()),
                         int((~g.Answered).sum()), int(g.First.sum())))
    unc = [i for i in before.index if before.Type[i] == "uncovered"]
    refused = (int((~before.Answered[unc]).sum()), int((~after.Answered[unc]).sum()), len(unc))
    dep = [i for i in before.index if before.Type[i] == "dependency"]
    dep_right = (int(before.Right[dep].sum()), int(after.Right[dep].sum()), len(dep))
    return rows, refused, dep_right


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out")
    a = p.parse_args()
    rows, refused, dep = run()
    out = ["| Questions | Synonyms | Number | Answered, right section | Answered, wrong section | Not found | Right section first |",
           "|---|---|---|---|---|---|---|"]
    out += [f"| {n} | {s} | {k} | {r} | {w} | {nf} | {f} |" for n, s, k, r, w, nf, f in rows]
    out += ["", f"Not covered by the documentation, refused: {refused[0]} of {refused[2]} before, {refused[1]} of {refused[2]} with the team list.",
            f"Dependency questions, right accounts: {dep[0]} of {dep[2]} before, {dep[1]} of {dep[2]} with the team list."]
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
