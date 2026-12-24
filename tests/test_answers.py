"""Tests written from the README: what it promises, on files unlike the demo."""
import csv
import os

import pytest

from planning_model_assistant.assistant import Assistant
from planning_model_assistant.cli import main
from planning_model_assistant.demo import write_demo_docs
from planning_model_assistant.evaluate import load_questions, score
from planning_model_assistant.index import split_markdown, tokens
from planning_model_assistant.synonyms import Synonyms

BENCH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench")


def folder(tmp_path, docs=None, formulas=None, synonyms=None):
    for name, text in (docs or {"a.md": "# Notes\nNothing about accounts here.\n"}).items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    if formulas:
        (tmp_path / "formulas.csv").write_text("Account,Formula\n" + formulas, encoding="utf-8")
    if synonyms:
        (tmp_path / "synonyms.csv").write_text("Term,Means\n" + synonyms, encoding="utf-8")
    return str(tmp_path)


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    return Assistant(write_demo_docs(str(tmp_path_factory.mktemp("docs"))))


# direction of dependency questions --------------------------------------
@pytest.mark.parametrize("q", [
    "What depends on Base_Salary?", "Which accounts use Base Salary?", "Where is base_salary used?",
    "What is affected by Base_Salary?", "If Base_Salary changes, what else changes?",
    "What does Base_Salary feed into?", "What is the impact of changing ACCT.Base_Salary?",
])
def test_questions_about_where_an_account_goes(demo, q):
    ans = demo.ask(q)
    assert ans.kind == "dependency" and ans.accounts == ["Benefits", "Total_Personnel_Cost"]


@pytest.mark.parametrize("q", [
    "What feeds Gross_Margin?", "What does Gross Margin depend on?", "How is gross margin calculated?",
    "What goes into Gross_Margin?", "What is the formula for ACCT.Gross_Margin?", "What makes up Gross Margin?",
    "What is Gross Margin made of?", "How do we get to Gross_Margin?",
])
def test_questions_about_what_an_account_reads(demo, q):
    ans = demo.ask(q)
    assert ans.kind == "dependency" and ans.accounts == ["Cost_of_Revenue", "Revenue_Total"]


def test_account_name_is_matched_on_whole_words(tmp_path):
    a = Assistant(folder(tmp_path, {"a.md": "# Rates\nThe current parent rate is used for transfers.\n"},
                         "Rent,ACCT.Area * ACCT.Price\n"))
    assert a.ask("How is the current parent rate used?").kind != "dependency"
    assert a.ask("How is rent calculated?").accounts == ["Area", "Price"]


def test_longest_account_name_wins(tmp_path):
    a = Assistant(folder(tmp_path, None, "Revenue,ACCT.Units\nRevenue_Total,ACCT.Revenue + ACCT.Other\n"))
    assert a.ask("What feeds Revenue_Total?").accounts == ["Other", "Revenue"]
    assert a.ask("What feeds Revenue?").accounts == ["Units"]


def test_references_in_another_case_are_the_same_account(tmp_path):
    a = Assistant(folder(tmp_path, None, "Margin,acct.REVENUE - ACCT.Cost\nRevenue,ACCT.Units * ACCT.Price\n"))
    assert a.ask("Where is Revenue used?").accounts == ["Margin"]


def test_account_without_formula_and_account_nobody_uses(demo, tmp_path):
    assert "input or loaded" in demo.ask("What feeds Bookings?").text
    assert "No formula" in demo.ask("Where is Operating_Income used?").text
    a = Assistant(folder(tmp_path, None, "Cash,\nTotal,ACCT.Cash\n"))
    assert "input or loaded" in a.ask("What feeds Cash?").text


# quotes and sources -------------------------------------------------------
def test_every_quote_is_in_the_section_it_names(demo):
    texts = {s.ref: " ".join(s.text.split()) for s in demo.sections}
    for q in ["When do GL actuals load?", "How do workers load?", "Is the 9+3 Forecast locked?"]:
        ans = demo.ask(q)
        assert ans.quotes
        for sentence, ref in ans.quotes:
            assert " ".join(sentence.split()) in texts[ref]
            assert ref in ans.sources


def test_each_sentence_carries_its_source_number(demo):
    out = demo.ask("When do GL actuals load?").render()
    assert "business day 3. [2]" in out and "[2] 03_versions.md > Versions > Actuals" in out


# not found ------------------------------------------------------------------
def test_not_found_gives_no_answer_but_names_the_closest_sections(demo):
    ans = demo.ask("What is the travel budget of the Paris office?")
    assert not ans.found and ans.sources == [] and ans.quotes == []
    assert ans.closest and "may not answer" in ans.render()


@pytest.mark.parametrize("q", ["", "   ", "?", "What is the?", "12345"])
def test_empty_questions_do_not_crash(demo, q):
    assert not demo.ask(q).found


def test_not_found_question_that_names_an_account_gets_a_hint(demo):
    ans = demo.ask("Please audit Gross_Margin against the Brazilian subsidiary")
    assert not ans.found and 'Ask "What feeds Gross_Margin?"' in ans.render()


# words ------------------------------------------------------------------------
def test_plural_and_singular_match(demo):
    assert "22 percent" in demo.ask("What is the benefit rate?").text
    assert tokens("rates policies status") == tokens("rate policy status")


def test_team_synonyms_are_used(tmp_path):
    docs = {"a.md": "# Model\n## Travel\nTravel is entered by trip.\n## Rent\nRent is fixed for the year.\n"}
    assert not Assistant(folder(tmp_path, docs)).ask("How are jollies entered?").found
    ans = Assistant(folder(tmp_path, docs, synonyms="jollies,travel trip\n")).ask("How are jollies entered?")
    assert ans.found and ans.sources == ["a.md > Model > Travel"]


def test_team_synonym_adds_to_the_built_in_list(tmp_path):
    s = Synonyms.for_folder(folder(tmp_path, synonyms="outlook,horizon\n"))
    assert {"outlook", "forecast", "horizon"} <= set(s.expand("outlook")[0])


def test_synonym_file_with_wrong_columns(tmp_path):
    f = folder(tmp_path)
    (tmp_path / "synonyms.csv").write_text("From,To\na,b\n")
    with pytest.raises(ValueError):
        Assistant(f)


# reading files ------------------------------------------------------------------
def test_comment_lines_in_code_blocks_are_not_headings():
    secs = split_markdown("a.md", "# Load\nRun this:\n```\n# not a heading\nrun load\n```\nThen check.\n")
    assert [s.heading for s in secs] == ["Load"] and "not a heading" in secs[0].text


def test_windows_text_and_subfolders(tmp_path):
    a = Assistant(folder(tmp_path, {"sub/b.txt": "Opening balances load in caf\xe9 month.".encode("cp1252")}))
    ans = a.ask("When do opening balances load?")
    assert ans.sources == ["sub/b.txt"] and "caf\xe9" in ans.text


def test_missing_folder_is_a_clear_error(tmp_path, capsys):
    assert main(["ask", "--docs", str(tmp_path / "none"), "Anything?"]) == 2
    assert "not found" in capsys.readouterr().err


# log and evaluate -----------------------------------------------------------------
def test_not_found_questions_are_logged(tmp_path):
    docs, log = write_demo_docs(str(tmp_path / "d")), str(tmp_path / "log.csv")
    main(["ask", "--docs", docs, "--log", log, "What is the weather in Pune?"])
    main(["ask", "--docs", docs, "--log", log, "When do GL actuals load?"])
    rows = list(csv.DictReader(open(log, encoding="utf-8")))
    assert [r["Question"] for r in rows] == ["What is the weather in Pune?"]


def test_evaluate_command(tmp_path, capsys):
    docs, q = write_demo_docs(str(tmp_path / "d")), tmp_path / "q.csv"
    q.write_text("Question,Type,Expected\n"
                 "When do GL actuals load?,documentation,03_versions.md > Versions > Actuals\n"
                 "What is the tax rate in Brazil?,uncovered,\n"
                 "What feeds Gross_Margin?,dependency,Cost_of_Revenue;Revenue_Total\n")
    assert main(["evaluate", "--docs", docs, "--questions", str(q)]) == 0
    out = capsys.readouterr().out
    assert "not found on 1 of 1" in out and "right accounts on 1 of 1" in out


def test_evaluate_rejects_a_section_that_does_not_exist(tmp_path):
    a = Assistant(write_demo_docs(str(tmp_path / "d")))
    (tmp_path / "q.csv").write_text("Question,Type,Expected\nX?,documentation,nofile.md > No\n")
    with pytest.raises(ValueError):
        load_questions(str(tmp_path / "q.csv"), a.sections)


@pytest.mark.parametrize("name", ["tuning", "second", "heldout"])
def test_floor_on_the_question_sets(name):
    a = Assistant(os.path.join(BENCH, name, "docs"))
    r = score(a, load_questions(os.path.join(BENCH, name, "questions.csv"), a.sections))
    right = r.groupby("Type").Right.mean()
    assert right["documentation"] >= 0.9 and right["uncovered"] >= 0.9 and right["dependency"] >= 0.6
    dep = r[r.Type == "dependency"]
    assert (dep.Right.astype(bool) | ~dep.Answered).all()      # no wrong account list
    assert (r.Quotes == r.Quotes_OK).all()
