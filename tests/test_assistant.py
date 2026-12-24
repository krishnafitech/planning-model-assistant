import pytest

from planning_model_assistant.assistant import Assistant
from planning_model_assistant.cli import main
from planning_model_assistant.demo import write_demo_docs
from planning_model_assistant.index import split_markdown, tokens


@pytest.fixture(scope="module")
def assistant(tmp_path_factory):
    return Assistant(write_demo_docs(str(tmp_path_factory.mktemp("docs"))))


def test_split_markdown_keeps_heading_path():
    secs = split_markdown("a.md", "# Top\nintro text\n## Child\nchild text\n")
    assert [s.heading for s in secs] == ["Top", "Top > Child"]


def test_tokens_split_account_names():
    assert {"acct.revenue_total", "revenue", "total"} <= set(tokens("ACCT.Revenue_Total"))


@pytest.mark.parametrize("question, source, phrase", [
    ("When do GL actuals load?", "03_versions.md > Versions > Actuals", "business day 3"),
    ("What happens to unmapped accounts?", "04_integration.md > Integration > GL actuals", "Suspense"),
    ("What is the benefits rate?", "02_sheets.md > Sheets > Personnel", "22 percent"),
    ("Is the 9+3 Forecast locked?", "03_versions.md > Versions > 9+3 Forecast", "locked"),
    ("Where is Spend Category used?", "01_overview.md > Model overview > Dimensions", "Operating Expenses"),
])
def test_text_answers_cite_the_right_section(assistant, question, source, phrase):
    ans = assistant.ask(question)
    assert ans.found
    assert source in ans.sources
    assert phrase in ans.text


def test_feeds_question_uses_formulas(assistant):
    ans = assistant.ask("What feeds Gross_Margin?")
    assert ans.sources == ["formulas.csv"]
    assert "Revenue_Total" in ans.text and "Cost_of_Revenue" in ans.text


def test_used_by_question_uses_formulas(assistant):
    ans = assistant.ask("Where is Base_Salary used?")
    assert "Benefits" in ans.text and "Total_Personnel_Cost" in ans.text


def test_input_account_has_no_formula(assistant):
    assert "input or loaded" in assistant.ask("What feeds Bookings?").text


def test_unknown_topic_is_not_guessed(assistant):
    ans = assistant.ask("What is the tax rate in Brazil?")
    assert not ans.found and ans.sources == []


def test_empty_folder(tmp_path):
    with pytest.raises(ValueError):
        Assistant(str(tmp_path))


def test_cli(tmp_path, capsys):
    assert main(["demo", "--out", str(tmp_path)]) == 0
    assert main(["ask", "--docs", str(tmp_path), "How do workers load?"]) == 0
    assert "Monday" in capsys.readouterr().out
    assert main(["ask", "--docs", str(tmp_path), "What is the weather?"]) == 1
