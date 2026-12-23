# Changelog

## Benchmark addition, no code change

- New script `bench/team_synonyms.py` and list `bench/heldout/team_synonyms.csv`: how much a team's own synonym list helps. On the 15 everyday questions the list was written from, answers go from 0 to 7 and the right section comes first for 14, up from 8. On 15 everyday questions not seen, nothing changes. Other question types are unchanged. Written up in docs/benchmark.md.

## 1.1.0 (19 Dec 2026)

- Fix: "What depends on X?" was answered as "what feeds X", and some other phrasings also got the wrong direction. On the held-out set 1.0.0 gives a wrong account list for 5 of 20 dependency questions. 1.1.0 gives none (13 right, 7 not found).
- Fix: an account name is now matched on whole words. An account called Rent was found inside "current".
- Fix: references written in another case (`acct.REVENUE`) are the same account.
- Fix: `#` lines inside code blocks were read as headings. Files saved as Windows text no longer stop the load. A very small documentation folder could never be answered from.
- New: each quoted sentence carries the number of its source.
- New: built-in finance synonyms, team synonyms in `synonyms.csv`, and singular and plural forms match.
- Change: stricter not-found rule. 70% of the question's weighted words must be in the best section (was 50%). "Not found" now lists the closest sections.
- New: `--log` keeps the questions that were not found. `evaluate` scores the assistant on questions with known answers.
- New: `bench/` with three documentation sets and 300 questions, docs/benchmark.md, 54 tests, CI on Python 3.10, 3.12 and 3.13.

## 1.0.0 (16 Dec 2026)

- First release. Tested on the synthetic sample data in this repository. Not yet run on live data.
- Demo output saved in docs/demo.
