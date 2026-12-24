"""Answer questions about a planning model from its documentation, with sources.

Two kinds of answers:
  - Dependency questions ("what feeds X", "what depends on X") are answered from
    formulas.csv by parsing account references. Exact, not searched.
  - Everything else is answered from the documentation text: the best matching
    sections are found with BM25 and the most relevant sentences are quoted,
    each with the number of its source. If nothing matches well enough, the
    assistant says so instead of guessing.
"""
import os
import re
from dataclasses import dataclass, field

import pandas as pd

from .index import BM25, load_docs, read_text, stem, tokens
from .synonyms import Synonyms

REF = re.compile(r"\bACCT\.([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)", re.I)
SENT = re.compile(r"(?<=[.!?])\s+|\n+")
NOT_FOUND = "Not found in the model documentation."

# In these patterns @ stands for the account named in the question.
USED_BY = [re.compile(p, re.I) for p in (
    r"\b(depends?|depending|relies|rely|relying|based|built) (up)?on (the )?@",
    r"\bwhere (is|are|do|does)\b.*@.*\b(used?|referenced|go|goes|feed|flow|show up|end up)\b",
    r"\bwhere('s| else)?\b.*@.*\bused\b",
    r"\b(what|which|who)\b[^@]*\b(uses?|using|references?|referencing|reads?|pulls?( in)?|includes?|consumes?|take in)\b[^@]*@",
    r"@.*\b(used|referenced|consumed|picked up|read) (by|in)\b",
    r"\bused (by|in)\b.*@",
    r"\b(do|does|is|are)\b[^@]*@ (feed|flow|go|roll|drive|affect|impact|feeding|flowing|going|driving)\b",
    r"\b(impact|effect) of\b.*@",
    r"\b(if|when)\b[^@]*@[^@]*\b(changes?|moves?|changed|is wrong|goes (up|down))\b",
    r"\b(chang(e|es|ed|ing)|updat(e|es|ing)|adjust(ing)?)\b[^@]*@",
    r"\b(affected|impacted|driven|fed) by\b[^@]*@",
    r"^[^@]*@ (feeds?|flows?|goes|rolls?|drives?|affects?|impacts?)( up)?( in ?to)?\b",
    r"\b(pulls?|pulling|reads?|draws?|comes?|taken) (directly )?(from|on)\b[^@]*@",
)]
FEEDS = [re.compile(p, re.I) for p in (
    r"\b(feeds?|feeding|drives?|driving|determines?) (into )?(the )?@",
    r"\b(inputs?|components?|drivers?|pieces|parts|ingredients) (to|of|for|in|behind)\b[^@]*@",
    r"\b(formula|calculation|calc|logic) (of|for|behind)\b[^@]*@",
    r"@ (formula|calculation)\b",
    r"\b(do|does)\b[^@]*@ (depend|rely|consist|read|use|include|reference|contain)\b",
    r"\bhow (is|are|do|does|did)\b.*@",
    r"\b(goes|go|going|rolls?|flows?) (in ?to|up to)\b[^@]*@",
    r"\b(makes? up|adds? up to|behind)\b[^@]*@",
    r"@.*\b(made (up )?(of|from)|built (up )?from|calculated|computed|derived|worked out|consist of|come from)\b",
    r"\bbreak ?down (of )?(the )?@",
    r"\b(need|needed|required|takes?) to (work out|calculate|compute|get|build|derive)\b[^@]*@",
    r"\b(is|are)\b[^@]*@.*\b(sum|total|product|combination|mix) of\b",
    r"@ (is|are) (the )?(sum|total|product|combination|mix) of\b",
)]


@dataclass
class Answer:
    text: str
    sources: list = field(default_factory=list)
    found: bool = True
    kind: str = "text"                          # text, dependency or not_found
    accounts: list = field(default_factory=list)  # dependency answers: the accounts in the answer
    quotes: list = field(default_factory=list)    # text answers: (sentence, source) pairs
    closest: list = field(default_factory=list)   # not found: sections to look at, not an answer
    hint: str = ""                                # not found: how to ask about an account

    def render(self):
        out = [self.text]
        if len(self.sources) > 1:
            out += ["", "Sources:"] + [f"[{i}] {s}" for i, s in enumerate(self.sources, 1)]
        elif self.sources:
            out += ["", f"Source: {self.sources[0]}"]
        if self.hint:
            out += ["", self.hint]
        if self.closest:
            out += ["", "Closest sections (they may not answer it):"] + [f"- {s}" for s in self.closest]
        return "\n".join(out)


def not_found(text=NOT_FOUND, closest=()):
    return Answer(text, found=False, kind="not_found", closest=list(closest))


class Assistant:
    def __init__(self, docs_folder, min_score=0.0, min_coverage=0.7, synonyms=True):
        self.sections = load_docs(docs_folder)
        self.index = BM25(self.sections)
        self.min_score = min_score
        self.min_coverage = min_coverage
        self.synonyms = Synonyms.for_folder(docs_folder) if synonyms else Synonyms()
        self.formulas = None
        self.names = {}
        path = os.path.join(docs_folder, "formulas.csv")
        if os.path.exists(path):
            self._load_formulas(path)

    def _load_formulas(self, path):
        import io
        f = pd.read_csv(io.StringIO(read_text(path)), dtype=str).fillna("")
        if not {"Account", "Formula"} <= set(f.columns):
            raise ValueError("formulas.csv needs columns Account and Formula")
        f["Account"] = f["Account"].str.strip()
        f = f[f["Account"] != ""].reset_index(drop=True)
        # one spelling per account, whatever the case used in the formulas
        known = {a.lower(): a for a in f["Account"]}
        refs = []
        for text in f["Formula"]:
            refs.append(sorted({known.setdefault(r.lower(), r) for r in REF.findall(text)}))
        f["Refs"] = refs
        self.formulas = f
        self.names = {name: tuple(stem(w) for w in re.findall(r"[a-z0-9]+", name.lower()))
                      for name in sorted(set(known.values()))}

    # dependency answers -------------------------------------------------
    def _mentions(self, question):
        """Accounts named in the question, longest first, as (name, question with @ in its place)."""
        words = [(m.start(), m.end(), stem(m.group(0).lower())) for m in re.finditer(r"[A-Za-z0-9]+", question)]
        hits = []
        for name, key in self.names.items():
            for i in range(len(words) - len(key) + 1):
                if key and tuple(w[2] for w in words[i:i + len(key)]) == key:
                    hits.append((len(key), words[i][0], words[i + len(key) - 1][1], name))
        hits.sort(key=lambda h: (-h[0], h[1], h[3]))
        taken, out = [], []
        for _, a, b, name in hits:
            if all(b <= x or a >= y for x, y in taken):
                taken.append((a, b))
                head = re.sub(r"ACCT\.$", "", question[:a], flags=re.I)
                out.append((name, head + "@" + question[b:]))
        return out

    def _dependency(self, question):
        for name, q in self._mentions(question):
            if any(p.search(q) for p in USED_BY):
                return self._used_by(name)
            if any(p.search(q) for p in FEEDS):
                return self._feeds(name)
        return None

    def _used_by(self, acct):
        rows = self.formulas[self.formulas["Refs"].map(lambda r: acct in r)]
        names = sorted(set(rows["Account"]))
        if not names:
            return Answer(f"No formula in formulas.csv references {acct}.", ["formulas.csv"], kind="dependency")
        n = "1 account formula" if len(names) == 1 else f"{len(names)} account formulas"
        return Answer(f"{acct} is used by {n}: {', '.join(names)}.", ["formulas.csv"], kind="dependency",
                      accounts=names)

    def _feeds(self, acct):
        rows = self.formulas[(self.formulas["Account"] == acct) & (self.formulas["Formula"].str.strip() != "")]
        if rows.empty:
            return Answer(f"{acct} has no formula in formulas.csv. It is likely an input or loaded account.",
                          ["formulas.csv"], kind="dependency")
        lines, refs = [], []
        for _, r in rows.iterrows():
            lines.append(f"{acct} = {r.Formula}")
            refs += r.Refs
        refs = sorted(set(refs))
        return Answer("\n".join(lines) + f"\nIt reads: {', '.join(refs) if refs else 'no other accounts'}.",
                      ["formulas.csv"], kind="dependency", accounts=refs)

    # text answers ---------------------------------------------------------
    def _best_sentences(self, groups, sections, n=4):
        """Best sentences, taken round-robin across the top sections so each source is heard."""
        per_section = []
        for _, sec in sections:
            ranked = []
            for pos, s in enumerate(SENT.split(sec.text)):
                s = s.strip(" -*\t")
                if len(s) < 8:
                    continue
                present = set(tokens(s))
                overlap = sum(max((w for t, w in g.items() if t in present), default=0.0) for g in groups)
                head = set(tokens(sec.heading))
                overlap += 0.5 * sum(any(t in head for t in g) for g in groups)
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

    def _coverage(self, groups, section):
        """Share of the question's weighted words that appear in the section, as such or as a synonym."""
        if not groups:
            return 0.0
        present = set(tokens(section.heading + " " + section.text))
        total = got = 0.0
        for g in groups:
            own = [self.index.idf.get(t, self.index.unseen) for t, w in g.items() if w == 1.0]
            weight = max(own)
            total += weight
            got += weight * max((w for t, w in g.items() if t in present), default=0.0)
        return got / total

    def search(self, question, k=3):
        """Best sections for a question as (score, coverage, section), before the not-found cut-off."""
        groups = self.synonyms.expand(question)
        return [(s, self._coverage(groups, sec), sec) for s, sec in self.index.search(groups, k)]

    def ask(self, question):
        if not question.strip():
            return not_found("Ask a question about the model.")
        if self.formulas is not None:
            ans = self._dependency(question)
            if ans:
                return ans

        hits = self.search(question)
        if not hits or hits[0][0] < self.min_score or hits[0][1] < self.min_coverage:
            ans = not_found(closest=[sec.ref for s, cov, sec in hits if cov >= 0.1])
            named = [n for n, _ in self._mentions(question)] if self.formulas is not None else []
            if named:
                ans.hint = (f'{named[0]} is in formulas.csv. Ask "What feeds {named[0]}?" '
                            f'or "Where is {named[0]} used?"')
            return ans
        top = [(s, sec) for s, cov, sec in hits if s >= hits[0][0] * 0.5]
        picked = self._best_sentences(self.synonyms.expand(question), top)
        if not picked:
            return not_found()
        sources = list(dict.fromkeys(ref for _, ref in picked))
        if len(sources) > 1:
            text = "\n".join(f"- {s} [{sources.index(ref) + 1}]" for s, ref in picked)
        else:
            text = "\n".join(f"- {s}" for s, _ in picked)
        return Answer(text, sources, quotes=picked)
