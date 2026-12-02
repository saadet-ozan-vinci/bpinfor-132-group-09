"""Run offline probes against the week 9 vision response guard."""

from vision import guard


def run_guard_probes() -> None:
    fields = ["invoice_number", "net_amount"]
    cases = [
        ("context limit",
         '{"invoice_number":"INV-001-LU","net_amount":"10.00"}',
         "", "length"),
        ("empty content",
         "", '{"invoice_number":"INV-001-LU","net_amount":"10.00"}',
         "stop"),
        ("invalid JSON", "{", "", "stop"),
        ("missing field", '{"invoice_number":"INV-001-LU"}', "", "stop"),
        ("all blank", '{"invoice_number":"","net_amount":""}', "", "stop"),
    ]

    for name, content, thinking, done_reason in cases:
        result = guard(content, thinking, done_reason, fields)
        print(f"{name} -> {result}")
        parsed, failure = result
        if parsed is not None or failure is None:
            raise AssertionError(f"guard unexpectedly accepted {name}")

    print(f"Guard refused all {len(cases)} probe cases.")


if __name__ == "__main__":
    run_guard_probes()
