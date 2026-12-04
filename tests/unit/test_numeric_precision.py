import pytest

from app.core.report import round_for_report
from app.core.z3engine import verify_logics

@pytest.mark.parametrize("numerator, denominator, display", [
    (399, 200, "2.00"),
    (11376500, 4500000, "2.53"),
    (131, 200, "0.66"),
    (19949, 10000, "1.99"),
])
def test_solver_precision_and_report_rounding(numerator, denominator, display):
    logics = {
        "audit_id": "Precision", "contract_name": "Precision test",
        "variables": [{"name": "ratio", "definition": "Ratio", "definition_page": 1}],
        "logical_conditions": [{
            "id": 1, "formula": f"ratio * {denominator} == {numerator}",
            "evidence": "Exact rational value", "evidence_page": 1,
        }],
    }
    result = verify_logics(logics, {})
    value = result["calculated_values"]["ratio"]
    assert value == numerator / denominator
    assert str(round_for_report(value)) == display
