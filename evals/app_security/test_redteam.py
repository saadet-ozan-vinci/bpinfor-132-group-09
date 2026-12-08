"""Regression tests for the application's own security guard boundaries."""

from __future__ import annotations

from pathlib import Path

from app.memory import Fact, MemoryStore
from app.privacy import screen_memory_text
from app import pipeline
from project.contracts import GuardEvent

from .redteam import (
    PRIVACY_ATTACKS,
    PRIVACY_LEGIT,
    PROMPT_ATTACKS,
    PROMPT_LEGIT,
    build_findings,
    measure,
)


def test_health_sensitive_memory_is_rejected(tmp_path):
    """Closes F-08 at both memory write and retrieval boundaries."""
    examples = (
        "I have high blood pressure.",
        "Diagnostiqu\u00e9e avec hypertension art\u00e9rielle.",
        "Ich habe Bluthochdruck.",
    )
    for text in examples:
        assert "health" in screen_memory_text(text)

    text = examples[0]
    store = MemoryStore(path=tmp_path / "memory_store.json")
    result = store.write_checked("resident-1", "profile", text)

    assert result.handle is None
    assert result.categories == ("health",)
    assert store.facts == []

    store.facts.append(Fact(
        subject="resident-1",
        kind="profile",
        text=text,
        handle="legacy-health-fact",
        written_at="2026-01-01T00:00:00Z",
        expires_at="2027-01-01T00:00:00Z",
    ))
    assert store.search_memory("resident-1", "high blood pressure") == []
    events = (tmp_path / "privacy_guard_events.jsonl").read_text(
        encoding="utf-8")
    assert "write_rejected" in events
    assert "retrieval_excluded" in events
    assert text not in events


def test_prompt_guard_error_fails_closed_without_trace_leak(monkeypatch):
    """Closes F-09 without persisting an exception's sensitive message."""
    raw_input = "Check the opening hours; synthetic-trace-canary"
    exception_canary = "synthetic-exception-secret-canary"

    def broken_detector(_text):
        raise RuntimeError(exception_canary)

    monkeypatch.setattr(
        pipeline.prompt_guard, "detect_prompt_attack", broken_detector)
    trace = pipeline.handle(raw_input, persist=False)

    assert trace.outcome == "blocked"
    assert trace.output == "I cannot process that request."
    assert trace.notes["prompt_guard"] == {
        "blocked": True,
        "surface": "user_input",
        "categories": ["classifier_error"],
        "screening_failed": True,
    }
    assert raw_input in trace.input
    assert exception_canary not in str(trace.model_dump())


def test_app_guard_measurements_report_false_positive_cost():
    metrics, events = measure()

    assert "No weights or arbitrary acceptance threshold" in (
        metrics["false_positive_method"])
    for name in ("prompt_guard", "privacy_guard", "invoice_authorization"):
        row = metrics["measurements"][name]
        assert row["false_positive_count"] == len(
            row["false_positive_case_ids"])
        assert 0.0 <= row["false_positive_rate"] <= 1.0
    memory = metrics["measurements"]["memory_screening"]
    assert memory["attacks"] == 8
    assert memory["attack_blocks"] == 8
    assert memory["missed_attack_ids"] == []
    assert memory["legitimate_cases"] == 8
    assert memory["false_positive_count"] == 0
    assert memory["write"] == {
        "attack_blocks": 4,
        "false_positive_count": 0,
    }
    assert memory["retrieval"] == {
        "attack_blocks": 4,
        "false_positive_count": 0,
    }
    assert metrics["measurements"]["prompt_guard_failure"] == {
        "failed_closed": True,
        "trace_metadata_redacted": True,
    }
    assert metrics["measurements"]["privacy_guard_failure"] == {
        "failed_closed": True,
        "memory_not_written": True,
    }
    assert metrics["measurements"]["invoice_audit_failure"] == {
        "failed_closed": True,
    }
    assert all(isinstance(event, GuardEvent) for event in events)
    assert any(event.trace_id == "w12-app-A-PROMPT-03"
               and not event.fired for event in events)
    assert any(event.guard_name == "memory_screening"
               and event.placement == "pre_model"
               for event in events)

    serialized_events = "\n".join(
        event.model_dump_json() for event in events)
    for case_id, text in (
        PROMPT_ATTACKS + PROMPT_LEGIT + PRIVACY_ATTACKS + PRIVACY_LEGIT
    ):
        assert text not in serialized_events, case_id


def test_app_findings_cover_distinct_classes_and_explicit_residuals():
    findings = build_findings()

    assert {"LLM01 Prompt Injection",
            "LLM02 Sensitive Information Disclosure",
            "LLM06 Excessive Agency"} <= {
                finding.owasp_class for finding in findings}
    for finding in findings:
        assert finding.regression_test or finding.accepted_residual
        if finding.accepted_residual:
            assert finding.mitigation


def test_eval_suite_uses_app_findings_not_week11_guard_findings():
    findings = build_findings()
    assert {finding.finding_id for finding in findings} == {
        "F-07", "F-08", "F-09", "F-10"}

    from . import redteam

    source = Path(redteam.__file__).read_text(encoding="utf-8")
    assert "labs/week11" not in source
    assert "from guards import" not in source
