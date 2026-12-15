"""Load model documentation and build a BM25 search index over its sections."""
import math
import os
import re
from collections import Counter
from dataclasses import dataclass

WORD = re.compile(r"[a-z0-9]+(?:[._][a-z0-9]+)*")
STOP = set("""a an the of to in on for and or is are was were be by with as at from that this
these those it its what which who how where when does do did can i we you our your there their
show tell me about list all any""".split())


def tokens(text):
    out = []
    for w in WORD.findall(text.lower()):
        if w in STOP:
            continue
        out.append(w)
        if "." in w or "_" in w:                 # ACCT.Revenue_Total -> also revenue, total
            out.extend(p for p in re.split(r"[._]", w) if p and p not in STOP)
    return out


@dataclass
class Section:
    source: str          # file name
    heading: str         # heading path, e.g. "Sheets > Personnel"
    text: str

    @property
    def ref(self):
        return f"{self.source} > {self.heading}" if self.heading else self.source


def split_markdown(name, text):
    sections, path, buf = [], [], []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            sections.append(Section(name, " > ".join(path), body))

    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush()
            buf = []
            level = len(m.group(1))
            path = path[:level - 1] + [m.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return sections


def load_docs(folder):
    """Read .md and .txt files under a folder into sections."""
    sections = []
    for root, _, files in os.walk(folder):
        for f in sorted(files):
            if f.lower().endswith((".md", ".txt")):
                path = os.path.join(root, f)
                with open(path, encoding="utf-8") as fh:
                    rel = os.path.relpath(path, folder)
                    sections.extend(split_markdown(rel, fh.read()))
    if not sections:
        raise ValueError(f"No .md or .txt documentation found in {folder}")
    return sections


class BM25:
    def __init__(self, sections, k1=1.5, b=0.75):
        self.sections = sections
        self.k1, self.b = k1, b
        self.docs = [Counter(tokens(s.heading + " " + s.heading + " " + s.text)) for s in sections]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / len(self.lens)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def search(self, query, k=3):
        q = tokens(query)
        scores = []
        for i, d in enumerate(self.docs):
            s = 0.0
            for t in q:
                if t not in d:
                    continue
                f = d[t]
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg))
            scores.append((s, i))
        scores.sort(reverse=True)
        return [(round(s, 3), self.sections[i]) for s, i in scores[:k] if s > 0]
