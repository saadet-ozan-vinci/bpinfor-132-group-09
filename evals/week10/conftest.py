"""Marker registration, so `-m "not judged"` works without a warning."""


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "judged: needs a model call. Slow, and skippable on every commit.")


def pytest_report_header(config):
    """Say on the first line of every run which traces the gates judged."""
    from loader import traces_path
    path, missing = traces_path()
    if missing:
        return "traces: missing or empty, artifacts/traces.jsonl"
    return f"traces: actual application, {path}"


def pytest_terminal_summary(terminalreporter):
    """Repeat it at the end, which `pytest -q` still prints."""
    from loader import traces_path
    if traces_path()[1]:
        terminalreporter.write_line(
            "NOTE: artifacts/traces.jsonl is missing or empty.", yellow=True)
