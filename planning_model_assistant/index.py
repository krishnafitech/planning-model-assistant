"""Load model documentation and build a BM25 search index over its sections."""
import math
import os
import re
from collections import Counter
from dataclasses import dataclass

WORD = re.compile(r"[a-z0-9]+(?:[._][a-z0-9]+)*")
STOP = set("""a an the of to in on for and or is are was were be by with as at from that this
these those it its what which who how where when does do did can i we you our your there their
show tell me about list all any get gets got go goes going much many long often far us will would
should could have has had been being am so if then than there here some why happen happens need
needs want please put""".split())


def stem(w):
    """Light plural stem, so "rates" matches "rate". Nothing else is cut."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def tokens(text):
    out = []
    for w in WORD.findall(text.lower()):
        if w in STOP:
            continue
        out.append(stem(w))
        if "." in w or "_" in w:                 # ACCT.Revenue_Total -> also revenue, total
            out.extend(stem(p) for p in re.split(r"[._]", w) if p and p not in STOP)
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
    sections, path, buf, fenced = [], [], [], False

    def flush():
        body = "\n".join(buf).strip()
        if body:
            sections.append(Section(name, " > ".join(path), body))

    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        m = None if fenced else re.match(r"^(#{1,6})\s+(.*?)\s*#*$", line)
        if m:
            flush()
            buf = []
            level = len(m.group(1))
            path = path[:level - 1] + [m.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return sections


def read_text(path):
    """Read a file as UTF-8, or as Windows text when it is not valid UTF-8."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def load_docs(folder):
    """Read .md and .txt files under a folder into sections."""
    if not os.path.isdir(folder):
        raise ValueError(f"Documentation folder not found: {folder}")
    sections = []
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        for f in sorted(files):
            if f.lower().endswith((".md", ".txt")):
                path = os.path.join(root, f)
                rel = os.path.relpath(path, folder).replace(os.sep, "/")
                sections.extend(split_markdown(rel, read_text(path)))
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
        self.unseen = math.log(1 + (n + 0.5) / 0.5)   # a word the documentation never uses

    def _term(self, t, i):
        f = self.docs[i].get(t, 0)
        if not f:
            return 0.0
        return self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg))

    def search(self, groups, k=3):
        """groups: a question string, or a list of {term: weight} from Synonyms.expand.

        Each question word counts once per section: the best of the word itself and its synonyms.
        """
        if isinstance(groups, str):
            groups = [{t: 1.0} for t in dict.fromkeys(tokens(groups))]
        scores = []
        for i in range(len(self.docs)):
            s = sum(max((w * self._term(t, i) for t, w in g.items()), default=0.0) for g in groups)
            scores.append((s, i))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [(round(s, 3), self.sections[i]) for s, i in scores[:k] if s > 0]
