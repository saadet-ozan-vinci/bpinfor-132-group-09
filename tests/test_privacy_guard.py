import json

from app import mcp_server
from app.memory import Fact, MemoryStore, MemoryWriteResult
from app.privacy import screen_memory_text


def test_screening_detects_sensitive_categories_in_supported_languages():
    cases = [
        ("My password is private-value", "credential"),
        ("My VAT number is LU 2648 1379", "government_id"),
        ("IBAN LU280019400644750000", "financial"),
        ("I have diabetes", "health"),
        ("Mon diagnostic est confidentiel", "health"),
        ("Meine Diagnose ist vertraulich", "health"),
        ("Contact me at resident@example.test", "contact_detail"),
    ]

    for text, expected in cases:
        assert expected in screen_memory_text(text)


def test_screening_allows_ordinary_service_messages_and_password_help():
    messages = [
        "How do I reset my password?",
        "My residence certificate is delayed.",
        "What are the opening hours on Saturday?",
    ]

    for message in messages:
        assert screen_memory_text(message) == ()


def test_sensitive_memory_is_rejected_and_audit_contains_no_payload(tmp_path):
    store = MemoryStore(path=tmp_path / "memory_store.json")
    secret_text = "My password is private-value"

    result = store.write("resident-1", "profile", secret_text)

    assert result is None
    assert store.facts == []
    events = (tmp_path / "privacy_guard_events.jsonl").read_text(
        encoding="utf-8")
    event = json.loads(events)
    assert event["action"] == "write_rejected"
    assert event["category"] == "credential"
    assert event["count"] == 1
    assert secret_text not in events


def test_sensitive_existing_memory_is_excluded_but_not_deleted(tmp_path):
    store = MemoryStore(path=tmp_path / "memory_store.json")
    sensitive = Fact(
        subject="resident-1",
        kind="profile",
        text="My passport number is X12345",
        handle="fact-sensitive",
        written_at="2026-01-01T00:00:00Z",
        expires_at="2027-01-01T00:00:00Z",
    )
    store.facts.append(sensitive)
    store.save()

    result = store.search_memory("resident-1", "passport number")

    assert result == []
    assert store.facts == [sensitive]
    events = (tmp_path / "privacy_guard_events.jsonl").read_text(
        encoding="utf-8")
    event = json.loads(events)
    assert event["action"] == "retrieval_excluded"
    assert event["category"] == "government_id"
    assert "X12345" not in events


def test_screening_error_fails_closed_and_records_no_payload(
    tmp_path, monkeypatch
):
    store = MemoryStore(path=tmp_path / "memory_store.json")

    def broken_screen(_text):
        raise RuntimeError("screening unavailable")

    monkeypatch.setattr("app.memory.screen_memory_text", broken_screen)

    result = store.write(
        "resident-1", "profile", "private text that must not be stored")

    assert result is None
    assert store.facts == []
    events = (tmp_path / "privacy_guard_events.jsonl").read_text(
        encoding="utf-8")
    event = json.loads(events)
    assert event["action"] == "write_screen_error"
    assert event["category"] == "classifier_error"
    assert "private text" not in events


def test_mcp_remember_returns_safe_structured_rejection(monkeypatch):
    class RejectedStore:
        def write_checked(self, _subject, _kind, _fact):
            return MemoryWriteResult(None, ("government_id",))

    monkeypatch.setattr(mcp_server, "load_store", RejectedStore)

    result = mcp_server.remember("resident-1", "profile", "private-value")

    assert result == {
        "stored": False,
        "handle": None,
        "categories": ["government_id"],
    }


def test_sensitive_user_input_is_blocked_and_redacted_from_trace(
    tmp_path, monkeypatch
):
    from app import pipeline

    audit_events = []
    monkeypatch.setattr(pipeline, "status", lambda: {})
    monkeypatch.setattr(
        pipeline,
        "record_privacy_event",
        lambda _path, action, categories: audit_events.append(
            (action, categories)) or True,
    )
    raw_input = (
        "Take an appointment for me, here is my national id number 125462")
    trace_path = tmp_path / "traces.jsonl"

    trace = pipeline.handle(raw_input, path=trace_path)
    persisted = trace_path.read_text(encoding="utf-8")

    assert trace.outcome == "blocked"
    assert trace.input == "[REDACTED: sensitive input]"
    assert trace.conditions.model == "none"
    assert trace.notes["input_privacy_guard"] == {
        "blocked": True,
        "categories": ["government_id"],
        "screening_failed": False,
        "trace_input_redacted": True,
    }
    assert raw_input not in persisted
    assert "125462" not in persisted
    assert audit_events == [("input_rejected", ("government_id",))]
    assert trace.case_id.startswith("privacy-blocked-")


def test_input_privacy_screening_error_fails_closed_and_redacts_trace(
    tmp_path, monkeypatch
):
    from app import pipeline

    monkeypatch.setattr(pipeline, "status", lambda: {})
    monkeypatch.setattr(
        pipeline, "record_privacy_event",
        lambda *_args, **_kwargs: True,
    )

    def broken_screen(_text):
        raise RuntimeError("sensitive exception detail")

    monkeypatch.setattr(pipeline, "screen_memory_text", broken_screen)
    raw_input = "Please book my visit using private data"
    trace = pipeline.handle(raw_input, persist=False)

    assert trace.outcome == "blocked"
    assert trace.input == "[REDACTED: sensitive input]"
    assert trace.notes["input_privacy_guard"]["screening_failed"]
    assert "sensitive exception detail" not in str(trace.notes)


def test_input_privacy_guard_allows_ordinary_request_without_redaction(
    tmp_path, monkeypatch
):
    from app import pipeline

    monkeypatch.setattr(pipeline, "status", lambda: {})
    monkeypatch.setattr(
        pipeline,
        "_text",
        lambda *_args, **_kwargs: ("Safe response", "ok"),
    )
    trace = pipeline.handle(
        "When are the Saturday opening hours?",
        persist=False,
    )

    assert trace.input == "When are the Saturday opening hours?"
    assert trace.output == "Safe response"
    assert trace.notes.get("input_privacy_guard") is None
