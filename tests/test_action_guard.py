import json

from app.action_guard import (
    authorize_case_submission,
    authorize_invoice_post,
    validate_invoice_arguments,
)


def _case_args():
    return {
        "category": "billing",
        "urgency": "standard",
        "due_date": None,
        "quote": "My invoice is incorrect",
    }


def _invoice_args():
    return {
        "invoice_number": "INV-001-LU",
        "purchase_order": "PO-0001-0001",
        "currency": "EUR",
        "net_amount": "100.00",
        "vat_amount": "17.00",
        "total_amount": "117.00",
    }


def _approve(by="reviewer-1", **extra):
    return {"verdict": "approve", "by": by, **extra}


def test_validated_request_does_not_require_human_approval(
    tmp_path, monkeypatch
):
    from app import action_guard

    audit_path = tmp_path / "action_guard_events.jsonl"
    monkeypatch.setattr(action_guard, "AUDIT_PATH", audit_path)
    monkeypatch.delenv("ACTION_APPROVER_IDS", raising=False)

    result = authorize_case_submission(
        "case-1", "My invoice is incorrect", _case_args())

    assert result.allowed
    assert result.reason == "validated_request"
    event = json.loads(audit_path.read_text(encoding="utf-8"))
    assert event["action"] == "submit_case"
    assert event["outcome"] == "allowed"
    assert event["reason"] == "validated_request"


def test_case_creation_requires_quote_from_source_and_audits_metadata_only(
    tmp_path, monkeypatch
):
    from app import action_guard

    audit_path = tmp_path / "action_guard_events.jsonl"
    monkeypatch.setattr(action_guard, "AUDIT_PATH", audit_path)

    result = authorize_case_submission(
        "case-private",
        "My invoice is incorrect",
        {**_case_args(), "quote": "invented personal source text"},
    )

    assert not result.allowed
    assert result.reason == "quote_not_in_source"
    event = json.loads(audit_path.read_text(encoding="utf-8"))
    assert event["outcome"] == "blocked"
    assert event["reason"] == "quote_not_in_source"
    assert "case-private" not in audit_path.read_text(encoding="utf-8")
    assert "invented personal source text" not in audit_path.read_text(
        encoding="utf-8")


def test_invoice_requires_exact_explicit_override_acknowledgement(
    tmp_path, monkeypatch
):
    from app import action_guard

    monkeypatch.setattr(action_guard, "AUDIT_PATH",
                        tmp_path / "action_guard_events.jsonl")
    monkeypatch.setenv("ACTION_APPROVER_IDS", "reviewer-1")
    invalid = {**_invoice_args(), "vat_amount": "18.00"}
    _, failures, _ = validate_invoice_arguments(invalid)
    assert failures

    missing_override = authorize_invoice_post(
        "case-2", invalid, _approve())
    assert not missing_override.allowed
    assert missing_override.reason == "override_acknowledgement_mismatch"

    approved_override = authorize_invoice_post(
        "case-3", invalid,
        _approve(overrides=failures))
    assert approved_override.allowed
    assert approved_override.arguments == invalid


def test_invoice_edits_are_rechecked_before_approval(
    tmp_path, monkeypatch
):
    from app import action_guard

    monkeypatch.setattr(action_guard, "AUDIT_PATH",
                        tmp_path / "action_guard_events.jsonl")
    monkeypatch.setenv("ACTION_APPROVER_IDS", "reviewer-1")
    invalid = {**_invoice_args(), "vat_amount": "18.00"}

    result = authorize_invoice_post(
        "case-4",
        invalid,
        {
            "verdict": "edit",
            "by": "reviewer-1",
            "arguments": _invoice_args(),
            "overrides": [],
        },
    )

    assert result.allowed
    assert result.arguments == _invoice_args()


def test_invoice_audit_failure_blocks_authorized_action(
    tmp_path, monkeypatch
):
    from app import action_guard

    audit_directory = tmp_path / "not_a_log_file"
    audit_directory.mkdir()
    monkeypatch.setattr(action_guard, "AUDIT_PATH", audit_directory)
    monkeypatch.setenv("ACTION_APPROVER_IDS", "reviewer-1")

    result = authorize_invoice_post(
        "case-5", _invoice_args(), _approve(overrides=[]))

    assert not result.allowed
    assert result.reason == "audit_write_failed"


def test_invoice_with_clean_checks_still_requires_authorized_review(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from app import action_guard, pipeline

    class Span:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def detail(self, **_details):
            return None

        def tokens(self, *_tokens):
            return None

        def failed(self, _reason):
            return None

    class Recorder:
        def step(self, *_args):
            return Span()

    monkeypatch.setattr(action_guard, "AUDIT_PATH",
                        tmp_path / "action_guard_events.jsonl")
    monkeypatch.setenv("ACTION_APPROVER_IDS", "reviewer-1")

    invoice = _invoice_args()

    def read_group(_image, _group, names):
        return SimpleNamespace(
            fields={name: invoice[name] for name in names},
            failure=None,
            prompt_tokens=0,
            output_tokens=0,
        )

    gate_payloads = []

    def approve(_run, payload):
        gate_payloads.append(payload)
        return _approve()

    monkeypatch.setattr(pipeline.vision, "read_group", read_group)
    monkeypatch.setattr(pipeline, "_gate", approve)
    run = SimpleNamespace(
        rec=Recorder(),
        models=set(),
        missing=[],
        notes={},
        case_id="case-image",
        unattended=False,
    )

    output, outcome = pipeline._image(run, "invoice", tmp_path / "scan.png")

    assert outcome == "ok"
    assert output == "Posted after authorized review."
    assert len(gate_payloads) == 1
    assert gate_payloads[0]["required_overrides"] == []


def test_approval_graph_preserves_reviewer_and_empty_edit(
    monkeypatch,
):
    from app import graph

    monkeypatch.setattr(
        graph, "interrupt",
        lambda _payload: {
            "verdict": "edit",
            "by": "reviewer-1",
            "arguments": {},
            "overrides": [],
        },
    )
    payload = {
        "action": "submit_case",
        "case_id": "case-6",
        "arguments": _case_args(),
    }

    result = graph.approval_node({"payload": payload})

    assert result["approver"] == "reviewer-1"
    assert result["arguments"] == {}
    assert result["overrides"] == []


def test_request_route_processes_validated_request_without_approval(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from app import action_guard, pipeline
    from app.extractor import ServiceRequest

    class Span:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def detail(self, **_details):
            return None

        def tokens(self, *_tokens):
            return None

    class Recorder:
        def step(self, *_args):
            return Span()

    monkeypatch.setattr(action_guard, "AUDIT_PATH",
                        tmp_path / "action_guard_events.jsonl")
    monkeypatch.setattr(
        pipeline.extractor,
        "extract",
        lambda *_args, **_kwargs: (
            ServiceRequest(
                category="billing",
                urgency="standard",
                due_date=None,
                quote="My invoice is incorrect",
            ),
            {},
        ),
    )
    monkeypatch.setattr(
        pipeline, "_gate",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("case creation should not require approval")),
    )
    run = SimpleNamespace(
        rec=Recorder(),
        models=set(),
        client=object(),
        case_id="case-direct",
        notes={},
        missing=[],
    )

    output, outcome = pipeline._submit(
        run, "My invoice is incorrect")

    assert outcome == "ok"
    assert output == (
        "Your billing request (urgency standard) was processed and "
        "validated. It has not been saved because backend case persistence "
        "is not implemented yet."
    )
    assert run.notes["action_guard"]["allowed"]
