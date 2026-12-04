"""Receipt offsets must refer to the same date whenever cash is received."""
import json
from pathlib import Path

import pytest

from app.core.z3engine import verify_logics

DEMO = Path(__file__).resolve().parents[1] / "demo"

@pytest.mark.parametrize("changes, expected", [
    ({}, True),
    ({"cash_days_after_testing_date": 40}, False),
    ({"cash_days_relative_to_deadline": -19}, False),
    ({"deadline_days_after_testing_date": 60}, False),
    ({"deadline_days_after_testing_date": 59.5}, False),
    ({"deadline_days_after_testing_date": 0}, False),
])
def test_cure_receipt_date_consistency(changes, expected):
    model = json.loads((DEMO / "logics_template.json").read_text())
    model["audit_id"] = "DemoTiming"
    values = json.loads((DEMO / "demo_inputs.json").read_text())["2025_Q2"]
    values.update({key: float(value) for key, value in changes.items()})
    assert verify_logics(model, values)["is_compliant"] is expected

def test_no_cash_allows_zero_receipt_placeholders():
    model = json.loads((DEMO / "logics_template.json").read_text())
    model["audit_id"] = "DemoTiming"
    values = json.loads((DEMO / "demo_inputs.json").read_text())["2025_Q3"]
    assert values["cash_received"] == 0
    assert values["cash_days_after_testing_date"] == values["cash_days_relative_to_deadline"] == 0
    assert verify_logics(model, values)["is_compliant"]
