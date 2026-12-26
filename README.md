# Planning Model Assistant

A planning model is documented once, then nobody reads the documentation. People ask the model owner the same questions every cycle: when do actuals load, what feeds this account, where is this dimension used, which version is open.

Planning Model Assistant answers questions about a model from its own documentation. Every answer quotes the documentation and names the file and heading it came from. If the documentation does not cover the question, it says so instead of guessing.

## How it answers

- Dependency questions ("What feeds Gross_Margin?", "What depends on Base_Salary?") are answered from `formulas.csv` by parsing `ACCT.` references. Both directions are handled, and only direct references are listed.
- Other questions are matched to documentation sections with BM25 search. The most relevant sentences are quoted word for word, and each carries the number of its source.
- A question is answered only when at least 70% of its weighted words appear in the best section, as such or through a synonym. Otherwise the answer is "Not found in the model documentation", followed by the closest sections as a place to look. Those are pointers, not an answer.
- A built-in list of common finance synonyms (outlook for forecast, leaver for terminated) helps with everyday words. Add your own in `synonyms.csv`.

No external service is used. Everything runs locally.

## How well it works

Three documentation sets with questions and known answers are in `bench/`. The settings were chosen on the first two. The third was written separately after that, and these are its results (105 questions, 32 sections):

| Question type | Number | Result |
|---|---|---|
| In the documentation's own words | 30 | 29 answered from the right section, 1 not found |
| In everyday words | 30 | 0 answered from the right section, 1 from a wrong one, 29 not found. The right section is in the closest list for 70% |
| Not covered by the documentation | 25 | 23 not found, 2 answered by mistake |
| What feeds an account, where it is used | 20 | 13 right, 7 not found, none wrong |

So it works when people use the documentation's words, and for everyday words it is a pointer to the right page. A team's own synonym list fixes the wordings it was written from (7 of 15 answered, up from 0) and does not carry over to new wordings (0 of 15). Details are in [docs/benchmark.md](docs/benchmark.md).

## Documentation folder

- Any number of `.md` or `.txt` files. Headings (`#`, `##`, ...) define the sections and appear in the source line.
- Optional `formulas.csv` with columns `Account, Formula`, where formulas reference accounts as `ACCT.Name`.
- Optional `synonyms.csv` with columns `Term, Means`, for example `run rate, trailing average`.

## Install

```
pip install -e .
```

## Run the demo

```
planning-model-assistant demo --out demo_docs
```

This writes a small sample documentation folder and asks seven sample questions, including one it should refuse.

## Ask your own questions

```
planning-model-assistant ask --docs model_docs "When do GL actuals load?"
planning-model-assistant chat --docs model_docs
```

`ask` exits with code 1 when the answer is not found.

Add `--log not_found.csv` to collect the questions it cannot answer, with the closest sections. That list shows which synonyms to add and which topics the documentation misses.

## Test it on your own documentation

```
planning-model-assistant evaluate --docs model_docs --questions questions.csv
```

`questions.csv` has the columns `Question, Type, Expected`. For a normal question, `Expected` is the section (`file.md > Heading > Subheading`). With `Type` set to `uncovered`, the right answer is "not found". With `Type` set to `dependency`, `Expected` is the account names joined with `;`.

## Known limits

- It answers only from the documentation folder. If the documentation is old, the answers are old.
- Search is keyword based. Everyday wording usually comes back as not found, with the closest sections.
- "Not found" is not certain. A question that shares most of its words with a section can still get an answer that does not fit, so read the quoted source.
- Formula answers read `ACCT.` references only. Other reference types in formulas are not traced.
- Dependency questions in unusual wording come back as not found. "What feeds X?" and "Where is X used?" always work.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest -q
```

## Notes

- Demo documentation describes a fictional company.
- Thresholds (`min_coverage`, `min_score`) are arguments of `Assistant` in `planning_model_assistant/assistant.py`.

## License

Copyright (c) 2026 krishnafitech. All rights reserved.

You may read this code and run it for your own learning and evaluation. You may not redistribute it, sell it or reuse it in other software without written permission. See [LICENSE](LICENSE).

## Demo output

`docs/demo` holds the output of `planning-model-assistant demo --out docs/demo`: the synthetic input files, the reports, and `demo_output.txt` with what the command prints. All names and numbers are invented.

