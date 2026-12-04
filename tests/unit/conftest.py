from copy import deepcopy
import json
import pytest

@pytest.fixture
def financial_model():
    names = ["revenue", "operating_expenses", "ebitda", "total_debt",
             "cash", "net_debt", "leverage_ratio", "min_ebitda_threshold"]
    formulas = [
        "ebitda == revenue - operating_expenses",
        "net_debt == total_debt - cash",
        "leverage_ratio == net_debt / ebitda",
        "leverage_ratio <= 4.5",
        "ebitda >= min_ebitda_threshold",
    ]
    logics = {
        "audit_id": "TestCompany_2024_Q1",
        "contract_name": "Senior Secured Credit Agreement",
        "variables": [
            {"name": name, "definition": name.replace("_", " "), "definition_page": 1}
            for name in names
        ],
        "logical_conditions": [
            {"id": number, "formula": formula, "evidence": f"Test rule {number}", "evidence_page": 1}
            for number, formula in enumerate(formulas, 1)
        ],
    }
    inputs = {
        "revenue": 1000.0, "operating_expenses": 600.0, "total_debt": 1000.0,
        "cash": 100.0, "min_ebitda_threshold": 100.0,
    }
    return logics, inputs

@pytest.fixture
def portfolio_inputs(tmp_path, financial_model):
    model, inputs = financial_model
    clients = ["TechCorp", "HealthCorp"]
    years = ["2024", "2025"]
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    for client in clients:
        for year in years:
            for quarter in quarters:
                folder = tmp_path / client / f"{year}_{quarter}"
                folder.mkdir(parents=True)
                logics = deepcopy(model)
                logics["audit_id"] = f"{client}_{year}_{quarter}"
                (folder / "logics.json").write_text(json.dumps(logics), encoding="utf-8")
                (folder / "cfo_data.json").write_text(json.dumps(inputs), encoding="utf-8")
    return {"clients": clients, "years": years, "quarters": quarters, "root_path": str(tmp_path)}
