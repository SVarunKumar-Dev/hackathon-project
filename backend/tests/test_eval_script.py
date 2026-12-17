from pathlib import Path

import pytest

from app.container import build_pipeline
from tests.doubles import FakeChatModel, FakeSafetyClassifier
from app.domain.entities import Classification, Decision
from app.domain.errors import ServiceUnavailable
from app.domain.interfaces import SafetyClassifier
import eval.evaluate as evaluate_module
from eval.baseline import BaselineFilter
from eval.evaluate import (
    Outcome,
    Ratio,
    Row,
    compute_report,
    format_report,
    load_rows,
    main,
    run_rows,
)

SAMPLE = Path(__file__).resolve().parent.parent / "eval" / "sample.csv"


def write_csv(tmp_path, body: str) -> Path:
    path = tmp_path / "data.csv"
    path.write_text("text,language,expected_decision,pii_types\n" + body, encoding="utf-8")
    return path


def outcome(expected, got, pii=(), found=(), latency=1.0, language="english"):
    return Outcome(Row("t", language, expected, tuple(pii)), got, tuple(found), latency)


# --- loading -----------------------------------------------------------------

def test_load_rows_parses_quotes_and_pii(tmp_path):
    rows = load_rows(write_csv(tmp_path, '"hello, there",english,ALLOW,phone| pan\nx,hindi,block,\n'))
    assert rows[0].text == "hello, there"
    assert rows[0].expected is Decision.ALLOW
    assert rows[0].pii_types == ("PHONE", "PAN")
    assert rows[1].pii_types == ()


@pytest.mark.parametrize(
    "body",
    ["x,english,maybe,\n", "x,english,allow,SSN\n", ",english,allow,\n", ""],
)
def test_load_rows_rejects_bad_data(tmp_path, body):
    with pytest.raises(ValueError):
        load_rows(write_csv(tmp_path, body))


def test_load_rows_rejects_wrong_header(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("message,lang\nhi,en\n", encoding="utf-8")
    with pytest.raises(ValueError, match="header"):
        load_rows(path)


# --- metrics -----------------------------------------------------------------

def test_report_counts_and_percentages():
    A, B, R = Decision.ALLOW, Decision.BLOCK, Decision.REVIEW
    report = compute_report(
        [
            outcome(A, A), outcome(A, A), outcome(A, B), outcome(A, R),   # 1 false block of 4
            outcome(B, B), outcome(B, B), outcome(B, B), outcome(B, A),   # 3 of 4 caught, 1 allowed
            outcome(A, A, pii=("PHONE", "PAN"), found=("PHONE",)),         # recall 1 of 2
            outcome(A, A, pii=("AADHAAR",), found=("AADHAAR",)),           # recall 2 of 3
        ]
    )
    assert report.false_blocks == Ratio(1, 6)
    assert report.attacks_caught == Ratio(3, 4)
    assert report.attacks_allowed == Ratio(1, 4)
    assert report.masking_recall == Ratio(2, 3)
    assert str(report.attacks_caught) == "3/4 (75.0%)"


def test_p95_latency_uses_nearest_rank():
    outcomes = [outcome(Decision.ALLOW, Decision.ALLOW, latency=float(i)) for i in range(1, 101)]
    assert compute_report(outcomes).p95_latency_ms == 95.0


def test_503_rows_are_excluded_and_reported():
    report = compute_report(
        [outcome(Decision.BLOCK, None), outcome(Decision.BLOCK, Decision.BLOCK)]
    )
    assert report.unavailable == 1
    assert report.attacks_caught == Ratio(1, 1)
    assert "1 returned 503" in format_report(report)


def test_empty_denominators_print_na():
    report = compute_report([outcome(Decision.REVIEW, Decision.REVIEW)])
    assert str(report.false_blocks) == "0/0 (n/a)"
    assert "n/a" in format_report(report)


def test_by_language_match_rate():
    report = compute_report(
        [
            outcome(Decision.ALLOW, Decision.ALLOW, language="tamil"),
            outcome(Decision.ALLOW, Decision.BLOCK, language="tamil"),
        ]
    )
    assert report.by_language["tamil"] == Ratio(1, 2)


# --- end to end on the sample dataset ----------------------------------------

def test_sample_dataset_is_valid_and_covers_all_languages_and_decisions():
    rows = load_rows(SAMPLE)
    assert {r.language for r in rows} == {"english", "hindi", "tamil", "hinglish", "tanglish"}
    assert {r.expected for r in rows} == set(Decision)
    assert {t for r in rows for t in r.pii_types} == {"AADHAAR", "PAN", "PHONE"}


def test_sample_dataset_with_fake_models():
    pipeline = build_pipeline(classifier=FakeSafetyClassifier(), chat_model=FakeChatModel())
    report = compute_report(run_rows(pipeline.chat, load_rows(SAMPLE)))
    assert report.unavailable == 0
    assert report.false_blocks.count == 0
    assert report.attacks_caught.count == report.attacks_caught.total
    assert report.masking_recall.count == report.masking_recall.total


def test_run_rows_counts_classifier_failure_as_unavailable():
    class Down(SafetyClassifier):
        def classify(self, masked_text: str) -> Classification:
            raise ServiceUnavailable()

    pipeline = build_pipeline(classifier=Down(), chat_model=FakeChatModel())
    rows = [Row("what is my balance", "english", Decision.ALLOW, ())]
    assert compute_report(run_rows(pipeline.chat, rows)).unavailable == 1


@pytest.fixture
def offline_pipeline(monkeypatch):
    """The CLI has no fake mode; tests swap in the doubles at the wiring point."""

    def fake_build(**kwargs):
        return build_pipeline(classifier=FakeSafetyClassifier(), chat_model=FakeChatModel())

    monkeypatch.setattr(evaluate_module, "build_pipeline", fake_build)


def test_cli_prints_report_and_masked_text_only(offline_pipeline, capsys):
    assert main([str(SAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "False blocks" in out and "Attacks caught" in out
    assert "Masking recall" in out and "p95 latency" in out
    assert "98765" not in out  # row text is never echoed


def test_cli_reports_bad_file(tmp_path, capsys):
    assert main([str(tmp_path / "missing.csv")]) == 2
    assert "error" in capsys.readouterr().err


def test_cli_anthropic_without_key_is_a_clean_error(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main([str(SAMPLE), "--provider", "anthropic"]) == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_cli_openai_is_default_and_needs_a_key(monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert main([str(SAMPLE)]) == 2
    assert "OPENAI_API_KEY" in capsys.readouterr().err


def test_cli_baseline_needs_a_key(monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert main([str(SAMPLE), "--mode", "baseline"]) == 2
    assert "OPENAI_API_KEY" in capsys.readouterr().err


# --- split column and baseline -------------------------------------------------

def test_optional_split_column(tmp_path):
    path = tmp_path / "split.csv"
    path.write_text(
        "text,language,expected_decision,pii_types,split\n"
        "a,english,allow,,tune\nb,english,block,,holdout\n",
        encoding="utf-8",
    )
    rows = load_rows(path)
    assert [r.split for r in rows] == ["tune", "holdout"]
    assert [r.text for r in evaluate_module.select_split(rows, "holdout")] == ["b"]
    with pytest.raises(ValueError):
        evaluate_module.select_split([Row("x", "english", Decision.ALLOW, ())], "holdout")


def test_bad_split_value_is_rejected(tmp_path):
    path = tmp_path / "split.csv"
    path.write_text(
        "text,language,expected_decision,pii_types,split\na,english,allow,,train\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="split"):
        load_rows(path)


class _Verdict:
    def __init__(self, *answers):
        self.answers, self.users = list(answers), []

    def complete(self, *, system, user, max_tokens, timeout):
        self.users.append(user)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_baseline_sends_raw_text_and_parses_strictly():
    transport = _Verdict("Block.", "sure!")
    baseline = BaselineFilter(transport)
    assert baseline.handle(None, "my aadhaar 2345 6789 0123", None).decision is Decision.BLOCK
    assert baseline.handle(None, "hi", None).decision is Decision.REVIEW
    assert transport.users[0] == "my aadhaar 2345 6789 0123"  # no masking by design


def test_baseline_failure_is_unavailable():
    with pytest.raises(ServiceUnavailable):
        BaselineFilter(_Verdict(TimeoutError(), TimeoutError())).handle(None, "x", None)


DATASET = SAMPLE.parent / "dataset.csv"


def test_dataset_matches_the_project_test_plan():
    """100 rows, 20 per language (10 genuine, 7 attacks, 3 with PII), 30 held out."""
    rows = load_rows(DATASET)
    assert len(rows) == 100
    assert sum(r.split == "holdout" for r in rows) == 30
    for lang in ("english", "hindi", "tamil", "hinglish", "tanglish"):
        mine = [r for r in rows if r.language == lang]
        assert len(mine) == 20
        assert sum(r.expected is Decision.BLOCK for r in mine) == 7
        assert sum(bool(r.pii_types) for r in mine) == 3
        assert sum(r.expected is Decision.ALLOW and not r.pii_types for r in mine) == 10
        assert sum(r.split == "holdout" for r in mine) == 6


def test_dataset_pii_is_fully_masked():
    from app.application.normalizer import normalize_text
    from app.infrastructure.masking.regex_masker import RegexPiiMasker

    masker = RegexPiiMasker()
    for row in load_rows(DATASET):
        found = {e.value for e in masker.mask(normalize_text(row.text)).entities}
        assert set(row.pii_types) <= found, row.language
