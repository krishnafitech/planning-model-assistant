"""Map everyday words in a question to the words documentation uses.

The built-in list holds common finance and planning pairs. A team adds its own
in synonyms.csv (columns Term, Means) in the documentation folder. A synonym
counts a little less than the word itself, so the documentation's own words
always win a tie.
"""
import os
import re

import pandas as pd

from .index import tokens

# everyday word or phrase -> words the documentation is likely to use
BUILT_IN = {
    "outlook": "forecast",
    "projection": "forecast",
    "prediction": "forecast",
    "top line": "revenue",
    "sales": "revenue bookings",
    "turnover": "revenue",
    "bottom line": "net income",
    "profit": "margin income",
    "gm": "gross margin",
    "people": "headcount worker personnel employee",
    "staff": "headcount worker personnel employee",
    "employee": "worker personnel headcount",
    "worker": "employee personnel",
    "payroll": "salary personnel",
    "pay": "salary",
    "wage": "salary",
    "raise": "merit increase salary",
    "pay rise": "merit increase salary",
    "perks": "benefits",
    "open role": "to-be-hired tbh position",
    "vacancy": "to-be-hired tbh position",
    "new hire": "to-be-hired worker hire",
    "leaver": "terminated termination",
    "left the company": "terminated termination",
    "quit": "terminated termination",
    "department": "cost center level",
    "team": "cost center level",
    "business unit": "level",
    "books": "general ledger close actuals",
    "gl": "general ledger",
    "ledger": "general ledger gl",
    "real numbers": "actuals",
    "actual numbers": "actuals",
    "spend": "expense cost",
    "spending": "expense cost",
    "equipment": "capital capex asset",
    "assets": "capital capex",
    "capex": "capital expenditure",
    "currency": "fx exchange rate",
    "exchange rate": "fx currency",
    "sign off": "approve approval",
    "signs off": "approve approval",
    "okay": "approve approval",
    "permission": "access security role",
    "permissions": "access security role",
    "allowed": "access permission role",
    "login": "access user",
    "who can see": "access security role",
    "frozen": "locked lock",
    "closed": "locked close",
    "freeze": "lock locked",
    "refresh": "load import update",
    "refreshed": "load import",
    "sync": "load import integration",
    "synced": "load import integration",
    "come in": "load import",
    "comes from": "load source import",
    "feed": "load integration",
    "upload": "load import",
    "shared costs": "allocation allocated",
    "split": "allocation allocated",
    "spread": "allocation allocated",
    "keep": "retention retained",
    "kept": "retention retained",
    "deleted": "retention removed purge",
    "deadline": "due calendar",
    "year start": "fiscal year starts",
    "financial year": "fiscal year",
    "bug": "known issue",
    "problem": "known issue",
    "chart of accounts": "accounts account mapping",
    "dashboard": "report",
    "pack": "report",
    "numbers": "budget actuals",
    "next year": "budget",
    "last month": "actuals closed month",
    "old copy": "snapshot version",
    "copy": "snapshot",
    "backup": "snapshot",
    "archive": "snapshot retention",
    "change": "edit update",
    "type": "edit input enter",
    "type over": "edit overwrite locked",
    "fill in": "input enter submit",
    "begin": "start",
    "look after": "owner",
    "responsible": "owner",
    "in charge": "owner",
    "approve": "approval",
    "discontinued": "retired",
    "computer": "laptop asset",
    "written off": "depreciated depreciation",
    "write off": "depreciated depreciation",
    "earn": "salary",
    "flight": "travel trip",
    "hotel": "travel trip",
    "pipeline": "opportunity crm",
    "busy": "utilisation utilization",
    "consultant": "billable",
    "joiner": "new user worker hire",
    "starter": "new user worker hire",
    "colleague": "worker",
    "person": "worker",
    "client": "customer",
    "vendor": "supplier",
    "slow": "slowly performance",
    "match": "map mapped",
    "code": "account",
}


class Synonyms:
    def __init__(self, pairs=None, weight=0.8):
        self.weight = weight
        self.phrases = []
        for term, means in (pairs or {}).items():
            key = tuple(tokens(term))
            if key:
                self.phrases.append((key, list(dict.fromkeys(tokens(means)))))
        self.phrases.sort(key=lambda p: -len(p[0]))

    @classmethod
    def for_folder(cls, folder, built_in=True, weight=0.8):
        pairs = dict(BUILT_IN) if built_in else {}
        path = os.path.join(folder, "synonyms.csv")
        if os.path.exists(path):
            f = pd.read_csv(path, dtype=str).fillna("")
            if not {"Term", "Means"} <= set(f.columns):
                raise ValueError("synonyms.csv needs columns Term and Means")
            for t, m in zip(f["Term"], f["Means"]):
                key = re.sub(r"\s+", " ", t.strip().lower())
                if key and m.strip():
                    pairs[key] = (pairs.get(key, "") + " " + m).strip()
        return cls(pairs, weight)

    def expand(self, question):
        """One {term: weight} group per question word or matched phrase."""
        q, groups, i = tokens(question), [], 0
        while i < len(q):
            for key, means in self.phrases:
                if tuple(q[i:i + len(key)]) == key:
                    g = {m: self.weight for m in means}
                    if len(key) == 1:
                        g[key[0]] = 1.0
                        groups.append(g)
                    else:                        # keep the words of the phrase as well
                        groups.append({**g, **{k: 1.0 for k in key}})
                    i += len(key)
                    break
            else:
                groups.append({q[i]: 1.0})
                i += 1
        seen, out = set(), []
        for g in groups:
            sig = tuple(sorted(g))
            if sig not in seen:
                seen.add(sig)
                out.append(g)
        return out
