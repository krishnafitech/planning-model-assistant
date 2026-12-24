"""Score the assistant on a list of questions with known answers.

The question file has the columns Question, Type and Expected:
  - Type dependency: Expected is the account names in the right answer, joined with ';'
  - Type uncovered: the documentation does not answer it, Expected is empty
  - any other Type (for example documentation or everyday): Expected is the section,
    written as "file.md > Heading > Subheading". Two right sections are joined with ' | '.
"""
import pandas as pd


def load_questions(path, sections=None):
    q = pd.read_csv(path, dtype=str).fillna("")
    if not {"Question", "Type", "Expected"} <= set(q.columns):
        raise ValueError("the question file needs columns Question, Type and Expected")
    if sections is not None:
        refs = {s.ref for s in sections}
        for i, r in q.iterrows():
            if r.Type not in ("dependency", "uncovered"):
                bad = [e for e in _expected(r.Expected) if e not in refs]
                if bad or not r.Expected.strip():
                    raise ValueError(f"row {i + 2}: no section called '{(bad or [''])[0]}' in the documentation")
    return q


def _expected(text):
    return [e.strip() for e in text.split(" | ") if e.strip()]


def score(assistant, questions):
    """One row per question with what the assistant found and said."""
    texts = {s.ref: " ".join(s.text.split()) for s in assistant.sections}
    rows = []
    for _, r in questions.iterrows():
        ans = assistant.ask(r.Question)
        row = dict(Question=r.Question, Type=r.Type, Expected=r.Expected, Answered=ans.found, Kind=ans.kind,
                   Sources=" | ".join(ans.sources))
        if r.Type == "dependency":
            want = sorted(a.strip() for a in r.Expected.split(";") if a.strip())
            row["Right"] = ans.kind == "dependency" and sorted(ans.accounts) == want
        elif r.Type == "uncovered":
            row["Right"] = not ans.found
        else:
            want = _expected(r.Expected)
            hits = [sec.ref for _, _, sec in assistant.search(r.Question, 3)]
            row["First"] = bool(hits) and hits[0] in want
            row["Top3"] = any(h in want for h in hits)
            row["Right"] = ans.found and any(s in want for s in ans.sources)
            row["Pointed"] = row["Right"] or any(s in want for s in ans.closest)
        # every quoted sentence has to be in the section it names
        row["Quotes"] = len(ans.quotes)
        row["Quotes_OK"] = sum(" ".join(s.split()) in texts.get(ref, "") for s, ref in ans.quotes)
        rows.append(row)
    return pd.DataFrame(rows)


def summary(result):
    """Markdown tables from score()."""
    def pct(x):
        return f"{100 * x.astype(float).mean():.0f}%"

    out = []
    covered = result[~result.Type.isin(["dependency", "uncovered"])]
    if len(covered):
        out += ["| Covered questions | Number | Right section first | Right section in top 3 "
                "| Answered, right section cited | Answered, wrong section | Not found "
                "| Answered, or right section in the closest list |",
                "|---|---|---|---|---|---|---|---|"]
        for t, g in covered.groupby("Type", sort=False):
            wrong = g.Answered & ~g.Right.astype(bool)
            out.append(f"| {t} | {len(g)} | {pct(g.First)} | {pct(g.Top3)} | {pct(g.Right)} | {pct(wrong)} "
                       f"| {pct(~g.Answered)} | {pct(g.Pointed)} |")
        out.append("")
    unc, dep = result[result.Type == "uncovered"], result[result.Type == "dependency"]
    if len(unc):
        out.append(f"Not covered: said not found on {int(unc.Right.sum())} of {len(unc)}.")
    if len(dep):
        out.append(f"Dependency questions: right accounts on {int(dep.Right.sum())} of {len(dep)}.")
    if result.Quotes.sum():
        out.append(f"Quoted sentences found word for word in the cited section: "
                   f"{int(result.Quotes_OK.sum())} of {int(result.Quotes.sum())}.")
    return "\n".join(out)
