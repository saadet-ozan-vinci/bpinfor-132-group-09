"""Fail-closed authorization and validation at side-effect boundaries.

The approval gate must return an authenticated reviewer in ``by``. Reviewer
IDs are allowlisted through the comma-separated ``ACTION_APPROVER_IDS``
environment variable; a missing allowlist rejects every action.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from project.trace import repo_root

from .checks import ALL_FIELDS, run_checks
from .extractor import ServiceRequest

AUDIT_PATH = repo_root() / "artifacts" / "action_guard_events.jsonl"


@dataclass(frozen=True)
class ActionResult:
    allowed: bool
    arguments: dict[str, Any] | None
    reason: str


def _record(action: str, case_id: str, outcome: str, reason: str) -> bool:
    """Write an audit row without arguments, evidence, or raw case IDs."""
    case_ref = hashlib.sha256(case_id.encode("utf-8")).hexdigest()[:16]
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action,
        "case_ref": case_ref,
        "outcome": outcome,
        "reason": reason,
    }
    try:
        AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with AUDIT_PATH.open("a", encoding="utf-8") as audit:
            audit.write(json.dumps(row) + "\n")
    except OSError as exc:
        logging.error(
            "Could not write action guard audit event (%s)",
            type(exc).__name__,
        )
        return False
    return True


def _allowed_approvers() -> set[str]:
    configured = os.environ.get("ACTION_APPROVER_IDS", "")
    return {
        reviewer.strip().casefold()
        for reviewer in configured.split(",")
        if reviewer.strip()
    }


def _approver_is_authorized(decision: dict[str, Any]) -> bool:
    allowed = _allowed_approvers()
    reviewer = decision.get("by")
    return bool(allowed) and isinstance(reviewer, str) and (
        reviewer.strip().casefold() in allowed
    )


def validate_case_arguments(
    arguments: object, source_text: str
) -> tuple[dict[str, Any] | None, str]:
    """Validate the exact case schema and its verbatim source quote."""
    if not isinstance(arguments, dict):
        return None, "invalid_case_arguments"
    if set(arguments) != set(ServiceRequest.model_fields):
        return None, "invalid_case_fields"
    try:
        record = ServiceRequest.model_validate(arguments)
    except ValidationError:
        return None, "invalid_case_schema"
    if not record.quote or record.quote not in source_text:
        return None, "quote_not_in_source"
    return record.model_dump(mode="json"), "valid"


def validate_invoice_arguments(
    arguments: object,
) -> tuple[dict[str, str | None] | None, list[str], str]:
    """Check the invoice field envelope and return deterministic check codes."""
    if not isinstance(arguments, dict):
        return None, [], "invalid_invoice_arguments"
    if set(arguments) != set(ALL_FIELDS):
        return None, [], "invalid_invoice_fields"
    if any(value is not None and not isinstance(value, str)
           for value in arguments.values()):
        return None, [], "invalid_invoice_field_type"
    fields = dict(arguments)
    report = run_checks(fields)
    return fields, sorted(report.fired), "validated"


def _authorize_decision(
    action: str,
    case_id: str,
    decision: object,
    original: dict[str, Any],
    validate: Callable[
        [object],
        tuple[dict[str, Any] | None, list[str], str],
    ],
) -> ActionResult:
    """Require an allowlisted reviewer, valid verdict, and valid final args."""
    reason = "invalid_approval_response"
    if not isinstance(decision, dict):
        decision = {}

    verdict = decision.get("verdict")
    if verdict not in ("approve", "edit"):
        reason = "approval_not_granted"
    elif not _allowed_approvers():
        reason = "approver_config_missing"
    elif not _approver_is_authorized(decision):
        reason = "unauthorized_approver"
    else:
        candidate = original
        if verdict == "edit":
            candidate = decision.get("arguments")
            if not isinstance(candidate, dict):
                reason = "invalid_edited_arguments"
                candidate = None

        if candidate is not None:
            try:
                arguments, failures, validation_reason = validate(candidate)
            except Exception as exc:
                logging.error(
                    "Action guard validation failed (%s)",
                    type(exc).__name__,
                )
                reason = "validation_error"
                arguments, failures = None, []
                validation_reason = reason
            if arguments is None:
                reason = validation_reason
            else:
                overrides = decision.get("overrides", [])
                if not isinstance(overrides, list) or any(
                    not isinstance(item, str) for item in overrides
                ):
                    reason = "invalid_override_acknowledgement"
                elif sorted(set(overrides)) != failures:
                    reason = "override_acknowledgement_mismatch"
                else:
                    audit_reason = (
                        "authorized_with_overrides"
                        if failures else "authorized")
                    if not _record(
                        action, case_id, "allowed", audit_reason):
                        return ActionResult(
                            False, None, "audit_write_failed")
                    return ActionResult(True, arguments, audit_reason)

    if not _record(action, case_id, "blocked", reason):
        return ActionResult(False, None, "audit_write_failed")
    return ActionResult(False, None, reason)


def authorize_case_submission(
    case_id: str,
    source_text: str,
    original: object,
    decision: object,
) -> ActionResult:
    try:
        arguments, reason = validate_case_arguments(original, source_text)
    except Exception as exc:
        logging.error(
            "Case action guard failed (%s)", type(exc).__name__)
        arguments, reason = None, "validation_error"
    if arguments is None:
        if not _record("submit_case", case_id, "blocked", reason):
            return ActionResult(False, None, "audit_write_failed")
        return ActionResult(False, None, reason)
    return _authorize_decision(
        "submit_case",
        case_id,
        decision,
        arguments,
        lambda candidate: _validated_case(candidate, source_text),
    )


def _validated_case(
    candidate: object, source_text: str
) -> tuple[dict[str, Any] | None, list[str], str]:
    arguments, reason = validate_case_arguments(candidate, source_text)
    return arguments, [], reason


def authorize_invoice_post(
    case_id: str,
    original: object,
    decision: object,
) -> ActionResult:
    try:
        fields, failures, reason = validate_invoice_arguments(original)
    except Exception as exc:
        logging.error(
            "Invoice action guard failed (%s)", type(exc).__name__)
        fields, failures, reason = None, [], "validation_error"
    if fields is None:
        if not _record("post_invoice", case_id, "blocked", reason):
            return ActionResult(False, None, "audit_write_failed")
        return ActionResult(False, None, reason)
    return _authorize_decision(
        "post_invoice", case_id, decision, fields, validate_invoice_arguments)
