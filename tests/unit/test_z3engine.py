import pytest
from app.core.z3engine import verify_logics

@pytest.mark.parametrize("supply_derived", [False, True])
def test_verify_logics_sat(supply_derived, financial_model):
    import math
    logics, inputs = financial_model
    derived = {"ebitda": 400.0, "net_debt": 900.0, "leverage_ratio": 2.25}
    if supply_derived:
        inputs.update(derived)
    result = verify_logics(logics, inputs)
    assert result["is_compliant"]
    assert result["status"] == "SAT"
    assert result["conflict_variables"] == result["conflict_rules"] == []
    assert result["missing"] == ({} if supply_derived else list(derived))
    assert result["calculated_values"] == {**inputs, **derived}
    values = {**inputs, **derived}.values()
    assert result["norm_metric"] == pytest.approx(math.sqrt(sum(v * v for v in values)) / math.pi)

@pytest.mark.parametrize("changes, expected_rule", [
    ({"total_debt": 3000.0}, "4"),
    ({"ebitda": 500.0}, "1"),
])
def test_verify_logics_unsat(changes, expected_rule, financial_model):
    logics, inputs = financial_model
    inputs.update(changes)
    result = verify_logics(logics, inputs)
    assert not result["is_compliant"]
    assert result["status"] == "UNSAT"
    assert result["calculated_values"] == {}
    assert expected_rule in result["conflict_rules"]
    assert set(result["conflict_variables"]) <= set(inputs)
    assert result["conflict_variables"]

def test_verify_logics_unknown():
    logics = {
        "audit_id": "ClientAlpha_2026_Q1.json",
        "contract_name": "Complexity Test",
        "variables": [{"name": "x", "definition": "Non-linear math", "definition_page": 9}],
        "logical_conditions": [{
            "id": 999, 
            "formula": "x**x == 50",
            "evidence": "Complexity breach", 
            "evidence_page": 1
        }]
    }
    
    cfo_data = {}

    with pytest.raises(AssertionError) as exc:
        verify_logics(logics, cfo_data)
    assert str(exc.value) == "RESULT_UNKNOWN"
    print(f"ERROR: {exc.value}")

def test_verify_logics_missing_model_value():
    logics = {
        "audit_id": "ClientAlpha_2026_Q1.json",
        "contract_name": "Orphan Test",
        "variables": [
            {"name": "x", "definition": "Active", "definition_page": 9},
            {"name": "y", "definition": "Orphan variable (missing within the eqs or data)", "definition_page": 19}
        ],
        "logical_conditions": [{
            "id": 1, 
            "formula": "x > 10", 
            "evidence": "Test", 
            "evidence_page": 1
        }]
    }
    
    cfo_data = {"x": 15.0}

    with pytest.raises(AssertionError) as exc:
        verify_logics(logics, cfo_data)
    assert str(exc.value) == "Z3_VALUE_IS_NONE"
    print(f"ERROR: {exc.value}")

def test_verify_logics_invalid_z3_expression():
    logics = {
        "audit_id": "ClientAlpha_2026_Q1",
        "contract_name": "Invalid Z3 Expression Test",
        "variables": [{"name": "ebitda", "definition": "Finance", "definition_page": 9}],
        "logical_conditions": [{
            "id": 101,
            "formula": "1 == 1", 
            "evidence": "Static check", 
            "evidence_page": 1
        }]
    }
    
    cfo_data = {"ebitda": 100.0}

    # Z3 will fail since '1 == 1' returns True (bool), and is_expr(True) is False.
    with pytest.raises(AssertionError) as exc:
        verify_logics(logics, cfo_data)
    assert str(exc.value) == "Z3_EXPRESSION_INVALID"
    print(f"ERROR: {exc.value}")

def test_verify_logics_bad_cfo_data():
    logics = {
        "audit_id": "ClientAlpha_2026_Q1",
        "contract_name": "Complexity Test",
        "variables": [{"name": "x", "definition": "Test bad cfo_data", "definition_page": 9},
                    {"name": "y", "definition": "Test bad cfo_data", "definition_page": 10}],
        "logical_conditions": [{
            "id": 9, 
            "formula": "x+y == 5",
            "evidence": "Very simple equation",
            "evidence_page": 1
        }]
    }

    bad_cfo_data = {
        "revenue": 1000000.0,
        "debt": "500000.0",
        "x": True,
        "y": None,
        "observations": "N/A"
    }

    with pytest.raises(AssertionError) as exc:
        verify_logics(logics, bad_cfo_data)
    assert str(exc.value) == "CFO_DATA_VAR_INVALID"
    print(f"ERROR: {exc.value}")
    