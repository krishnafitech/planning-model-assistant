# Benchmark

How often does the assistant give the right section, and how often does it say "not found" when it should? The script is `bench/benchmark.py`, and its full output is in [benchmark_run.md](benchmark_run.md). Everything is synthetic: three fictional companies, with documentation, formulas and questions written for this test.

## The three sets

| Set | Sections | Questions | Used for |
|---|---|---|---|
| tuning | 25 | 90 | The built-in synonyms and the dependency patterns |
| second | 32 | 105 | Held-out test of the first settings, then used to set the cut-off |
| heldout | 32 | 105 | Final test. Written separately, after the settings were fixed |

Each set has questions in the documentation's own words, questions in everyday words, questions the documentation does not cover, and questions about account dependencies.

## The first held-out result changed the design

With the first settings (cut-off at 40%), the tuning set looked good: 92% of everyday questions answered from the right section, and 18 of 20 uncovered questions refused. On the second set, written separately, the same settings answered 10% of everyday questions and refused only 14 of 25 uncovered ones.

Two things follow. The synonyms fitted my own way of asking, not other people's. And a low cut-off answers questions the documentation does not cover.

So the cut-off went up to 70%, the lowest of the values tried that refuses at least 90% of uncovered questions on both sets. Everyday questions are mostly refused at that level, so a refusal now lists the closest sections.

## Final result, heldout set

| Version | Own words, right section | Everyday words, right section | Not covered, refused | Dependency right | Dependency wrong |
|---|---|---|---|---|---|
| 1.0.0 | 30 of 30 | 1 of 30 | 22 of 25 | 5 of 20 | 5 of 20 |
| 1.1.0 | 29 of 30 | 0 of 30 | 23 of 25 | 13 of 20 | 0 of 20 |

- Dependency questions are the clear gain. 1.0.0 gave a wrong account list for 5 of 20, as if it were exact. 1.1.0 gives none. The other 7 are not found.
- On text questions 1.1.0 is no better than 1.0.0 at answering. The difference is that a refusal now points somewhere: for everyday questions the right section is in the closest list, or cited, for 70%.
- The built-in synonyms move the right section into first place for 53% of everyday questions, against 47% without them. That is a small gain.
- One everyday question was answered from a wrong section, and 2 uncovered questions were answered.
- All 98 quoted sentences are word for word in the section they name.

## What this means in use

Use it for questions in the model's own vocabulary and for formula dependencies. For everyday wording, collect the not-found questions with `--log` and add the team's words to `synonyms.csv`. The next section measures how far that goes.

## A team's own synonym list

The heldout set has 30 questions in everyday words. Every second one, 15 questions, plays the part of a team's not-found log. I wrote `bench/heldout/team_synonyms.csv` (33 entries) from those 15 questions and the sections they belong to, without looking at the other 15. The script is `bench/team_synonyms.py` and its output is in [team_synonyms_run.md](team_synonyms_run.md).

| Everyday questions | Answered before | Answered with the team list | Right section first, before | With the team list |
|---|---|---|---|---|
| The 15 the list was written from | 0 | 7 | 8 | 14 |
| The 15 not seen | 0 | 0 | 8 | 8 |

- The list fixes the questions it was written from: 7 of 15 are now answered from the right section, and the right section comes first for 14.
- It does nothing for questions nobody has logged yet. Each new everyday question brings its own new words.
- It does no harm. Questions in the documentation's own words stay at 29 of 30, uncovered questions refused stay at 23 of 25, and dependency questions stay at 13 of 20. No new wrong answers.
- So the list is worth keeping for the questions people really repeat, and the not-found log is the way to find those. It will not make the assistant understand everyday language in general.
- This is one split of 15 and 15 synthetic questions, and I wrote the list myself. One question is 7 points.

## Limits

- The documentation is short, clean and consistent. Real documentation is longer and partly out of date.
- The sets are small. One question is 3 to 5 points.
- The 1.0.0 numbers come from running the 1.0.0 code (commit 94d1d77) on the same files.
