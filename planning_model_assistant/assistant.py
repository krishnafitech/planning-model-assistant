"""Answer questions about a planning model from its documentation, with sources.

Two kinds of answers:
  - Dependency questions ("what feeds X", "where is X used") are answered from
    formulas.csv by parsing account references. Exact, not searched.
  - Everything else is answered from the documentation text: the best matching
    sections are found with BM25 and the most relevant sentences are quoted,
    each with its file and heading. If nothing matches well enough, the
    assistant says so instead of guessing.
"""
import os
import re
from dataclasses import dataclass, field

import pandas as pd

from .index import BM25, load_docs, tokens

REF = re.compile(r"\b(?:ACCT|acct)\.([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)")
USED_BY = re.compile(r"\b(where is|where's|what uses|which accounts use|used by|used in|impact of changing)\b", re.I)
FEEDS = re.compile(r"\b(what feeds|what drives|inputs? (to|of|for)|depends? on|formula (of|for)|how is .* calculated)\b",
                   re.I)
SENT = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass
class Answer:
    text: str
    sources: list = field(default_factory=list)
    found: bool = True

    def render(self):
        out = [self.text]
        if self.sources:
            out += ["", "Sources:"] + [f"- {s}" for s in self.sources]
        return "\n".join(out)


class Assistant:
    def __init__(self, docs_folder, min_score=1.0, min_coverage=0.5):
        self.sections = load_docs(docs_folder)
        self.index = BM25(self.sections)
        self.min_score = min_score
        self.min_coverage = min_coverage
        self.formulas = None
        path = os.path.join(docs_folder, "formulas.csv")
        if os.path.exists(path):
            f = pd.read_csv(path, dtype=str).fillna("")
            if not {"Account", "Formula"} <= set(f.columns):
                raise ValueError("formulas.csv needs columns Account and Formula")
            f["Refs"] = f["Formula"].map(lambda x: sorted(set(REF.findall(x))))
            self.formulas = f

    # dependency answers -------------------------------------------------
    def _account_in(self, question):
        if self.formulas is None:
            return None
        names = set(self.formulas["Account"]) | {r for refs in self.formulas["Refs"] for r in refs}
        q = question.lower()
        hits = [n for n in names if n.lower() in q or n.lower().replace("_", " ") in q]
        return max(hits, key=len) if hits else None

    def _used_by(self, acct):
        rows = self.formulas[self.formulas["Refs"].map(lambda r: acct in r)]
        if rows.empty:
            return Answer(f"No formula in formulas.csv references {acct}.", ["formulas.csv"])
        names = ", ".join(rows["Account"])
        return Answer(f"{acct} is used by {len(rows)} formula account(s): {names}.", ["formulas.csv"])

    def _feeds(self, acct):
        rows = self.formulas[self.formulas["Account"] == acct]
        if rows.empty:
            return Answer(f"{acct} has no formula in formulas.csv. It is likely an input or loaded account.",
                          ["formulas.csv"])
        r = rows.iloc[0]
        refs = ", ".join(r.Refs) if r.Refs else "no other accounts"
        return Answer(f"{acct} = {r.Formula}\nIt reads: {refs}.", ["formulas.csv"])

    # text answers ---------------------------------------------------------
    def _best_sentences(self, question, sections, n=4):
        """Best sentences, taken round-robin across the top sections so each source is heard."""
        q = set(tokens(question))
        per_section = []
        for _, sec in sections:
            ranked = []
            for pos, s in enumerate(SENT.split(sec.text)):
                s = s.strip(" -*\t")
                if len(s) < 8:
                    continue
                overlap = len(q & set(tokens(sec.heading + " " + s)))
                if overlap:
                    ranked.append((-overlap, pos, s, sec.ref))
            per_section.append(sorted(ranked))
        picked, seen = [], set()
        for rank in range(max((len(x) for x in per_section), default=0)):
            for ranked in per_section:
                if rank < len(ranked) and len(picked) < n and ranked[rank][2] not in seen:
                    picked.append((ranked[rank][2], ranked[rank][3]))
                    seen.add(ranked[rank][2])
        return picked

    def _coverage(self, question, section):
        """Share of the question's weighted terms that appear in the section."""
        q = set(tokens(question))
        if not q:
            return 0.0
        present = set(tokens(section.heading + " " + section.text))
        total = sum(self.index.idf.get(t, 3.0) for t in q)
        return sum(self.index.idf.get(t, 3.0) for t in q if t in present) / total

    def ask(self, question):
        if not question.strip():
            return Answer("Ask a question about the model.", found=False)
        acct = self._account_in(question)
        if acct and USED_BY.search(question):
            return self._used_by(acct)
        if acct and FEEDS.search(question):
            return self._feeds(acct)

        hits = self.index.search(question, k=3)
        if not hits or hits[0][0] < self.min_score or self._coverage(question, hits[0][1]) < self.min_coverage:
            return Answer("Not found in the model documentation.", found=False)
        top = [h for h in hits if h[0] >= hits[0][0] * 0.5]
        picked = self._best_sentences(question, top)
        if not picked:
            return Answer("Not found in the model documentation.", found=False)
        text = "\n".join(f"- {s}" for s, _ in picked)
        sources = list(dict.fromkeys(ref for _, ref in picked))
        return Answer(text, sources)
