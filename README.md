# Planning Model Assistant

A planning model is documented once, then nobody reads the documentation. People ask the model owner the same questions every cycle: when do actuals load, what feeds this account, where is this dimension used, which version is open.

Planning Model Assistant answers questions about a model from its own documentation. Every answer quotes the documentation and names the file and heading it came from. If the documentation does not cover the question, it says so instead of guessing.

## How it answers

- Dependency questions ("What feeds Gross_Margin?", "Where is Base_Salary used?") are answered from `formulas.csv` by parsing `ACCT.` references. These answers are exact.
- Other questions are matched to documentation sections with BM25 search. The most relevant sentences are quoted, taken across the best matching sections, each with its source.
- A question is answered only when the best section scores high enough and covers at least half of the question's weighted terms. Otherwise the answer is "Not found in the model documentation."

No external service is used. Everything runs locally.

## Documentation folder

- Any number of `.md` or `.txt` files. Headings (`#`, `##`, ...) define the sections and appear in the source line.
- Optional `formulas.csv` with columns `Account, Formula`, where formulas reference accounts as `ACCT.Name`.

A model documentation export, such as the output of a model documentation tool, works as is when it is in this shape.

## Install

```
pip install -e .
```

## Run the demo

```
planning-model-assistant demo --out demo_docs
```

This writes a small sample documentation folder and asks six sample questions, including one it should refuse.

## Ask your own questions

```
planning-model-assistant ask --docs model_docs "When do GL actuals load?"
planning-model-assistant chat --docs model_docs
```

`ask` exits with code 1 when the answer is not found.

## Known limits

- It answers only from the documentation folder. If the documentation is old, the answers are old.
- Search is keyword based (BM25). A question phrased with words the documentation never uses can come back as not found.
- Formula answers read `ACCT.` references only. Other reference types in formulas are not traced.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest -q
```

## Notes

- Demo documentation describes a fictional company.
- Thresholds (`min_score`, `min_coverage`) are arguments of `Assistant` in `planning_model_assistant/assistant.py`.

## License

MIT

## Demo output

`docs/demo` holds the output of `planning-model-assistant demo --out docs/demo`: the synthetic input files, the reports, and `demo_output.txt` with what the command prints. All names and numbers are invented.

