import json
import pytest
from app.core.portfolio import create_portfolio

VALID_CLIENTS = ["Netflix"]
VALID_YEARS = ["2026"]
VALID_QUARTERS = ["Q1"]
VALID_PATH = "unused"

@pytest.mark.parametrize("c, y, q, path, expected_msg", [
    ([], VALID_YEARS, VALID_QUARTERS, VALID_PATH, "CLIENTS_LIST_EMPTY"),
    ("string", VALID_YEARS, VALID_QUARTERS, VALID_PATH, "CLIENTS_NOT_A_LIST"),
    (123, VALID_YEARS, VALID_QUARTERS, VALID_PATH, "CLIENTS_NOT_A_LIST"),
    (None, VALID_YEARS, VALID_QUARTERS, VALID_PATH, "CLIENTS_NOT_A_LIST"),
    ([123], VALID_YEARS, VALID_QUARTERS, VALID_PATH, "CLIENT_NOT_A_STR"),
    (VALID_CLIENTS, [], VALID_QUARTERS, VALID_PATH, "YEARS_LIST_EMPTY"),
    (VALID_CLIENTS, "string", VALID_QUARTERS, VALID_PATH, "YEARS_NOT_A_LIST"),
    (VALID_CLIENTS, 123, VALID_QUARTERS, VALID_PATH, "YEARS_NOT_A_LIST"),
    (VALID_CLIENTS, None, VALID_QUARTERS, VALID_PATH, "YEARS_NOT_A_LIST"),
    (VALID_CLIENTS, [123], VALID_QUARTERS, VALID_PATH, "YEAR_NOT_A_STR"),
    (VALID_CLIENTS, ["2026", "2025"], VALID_QUARTERS, VALID_PATH, "YEARS_NOT_SORTED"),
    (VALID_CLIENTS, VALID_YEARS, [], VALID_PATH, "QUARTERS_LIST_EMPTY"),
    (VALID_CLIENTS, VALID_YEARS, "string", VALID_PATH, "QUARTERS_NOT_A_LIST"),
    (VALID_CLIENTS, VALID_YEARS, 123, VALID_PATH, "QUARTERS_NOT_A_LIST"),
    (VALID_CLIENTS, VALID_YEARS, None, VALID_PATH, "QUARTERS_NOT_A_LIST"),
    (VALID_CLIENTS, VALID_YEARS, [123], VALID_PATH, "QUARTER_NOT_A_STR"),
    (VALID_CLIENTS, VALID_YEARS, ["Q5"], VALID_PATH, "QUARTER_FORMAT_INVALID"),
    (VALID_CLIENTS, VALID_YEARS, ["Q4", "Q3"], VALID_PATH, "QUARTERS_NOT_SORTED"),
    (VALID_CLIENTS, VALID_YEARS, VALID_QUARTERS, [], "ROOT_PATH_NOT_A_STR"),
    (VALID_CLIENTS, VALID_YEARS, VALID_QUARTERS, 123, "ROOT_PATH_NOT_A_STR"),
    (VALID_CLIENTS, VALID_YEARS, VALID_QUARTERS, None, "ROOT_PATH_NOT_A_STR"),
    (VALID_CLIENTS, VALID_YEARS, VALID_QUARTERS, "", "ROOT_PATH_EMPTY"),
    (VALID_CLIENTS, VALID_YEARS, VALID_QUARTERS, "missing-portfolio", "PATH_DOES_NOT_EXIST"),
])
def test_create_portfolio_assertions(c, y, q, path, expected_msg, tmp_path):
    if path == "missing-portfolio":
        path = str(tmp_path / "missing")
    with pytest.raises(AssertionError) as exc:
        create_portfolio(c, y, q, path)
    assert str(exc.value) == expected_msg

def test_portfolio_logics_json_exist(tmp_path):
    client_id = "Client1"
    year_quarter = "2026_Q1"
    
    client_folder = tmp_path / f"{client_id}"
    period_folder = client_folder / year_quarter
    period_folder.mkdir(parents=True)

    with pytest.raises(AssertionError) as exc:
        create_portfolio(
            clients=[client_id], 
            years=["2026"], 
            quarters=["Q1"], 
            root_path=str(tmp_path)
        )
    assert str(exc.value) == "LOGICS_JSON_DOES_NOT_EXIST"
    print(f"ERROR: {exc.value}")

def test_portfolio_cfo_data_json_exist(tmp_path):
    client_id = "Client1"
    year_quarter = "2026_Q1"
    
    client_folder = tmp_path / f"{client_id}"
    period_folder = client_folder / year_quarter
    period_folder.mkdir(parents=True)

    logics = {"audit_id": f"{client_id}_{year_quarter}"}
    (period_folder / "logics.json").write_text(json.dumps(logics))

    with pytest.raises(AssertionError) as exc:
        create_portfolio(
            clients=[client_id], 
            years=["2026"], 
            quarters=["Q1"], 
            root_path=str(tmp_path)
        )
    assert str(exc.value) == "CFO_DATA_JSON_DOES_NOT_EXIST"
    print(f"ERROR: {exc.value}")

def test_portfolio_indexing(portfolio_inputs):

    clients = ["TechCorp", "HealthCorp"]
    years = ["2024", "2025"]
    quarters = ["Q1", "Q2", "Q3", "Q4"]

    portfolio = create_portfolio(**portfolio_inputs)

    assert len(portfolio) == 2
    assert set(portfolio.keys()) == set(clients)

    for client_id in clients:
        deal = portfolio[client_id]
        
        assert len(deal.history) == len(years)
        
        for y in years:
            assert y in deal.history
            
            for q in quarters:
                
                entry = deal.history[y][q]
                assert entry is not None
                
                expected_contract = "Senior Secured Credit Agreement"
                assert entry["logics"]["contract_name"] == expected_contract
                assert entry["logics"]["audit_id"] == f"{client_id}_{y}_{q}"
                assert len(entry["cfo_data"]) > 0
                assert isinstance(entry["cfo_data"]["revenue"], (float))
                assert "is_compliant" in entry["z3_result"]
                assert isinstance(entry["z3_result"]["is_compliant"], bool)
                assert "definition" in entry["logics"]["variables"][0]

def test_explicit_period_is_self_contained(tmp_path, monkeypatch):
    import app.core.portfolio as module
    monkeypatch.setattr(module, "generate_initial_report", lambda *args: None)
    monkeypatch.setattr(module, "generate_final_report", lambda *args: None)
    folder = tmp_path / "Demo" / "2025_Q3"
    folder.mkdir(parents=True)
    logics = {
        "audit_id": "Demo_2025_Q3", "contract_name": "Test",
        "variables": [
            {"name": name, "definition": name, "definition_page": 1}
            for name in ["current_amount", "historical_amount", "total"]
        ],
        "logical_conditions": [
            {"id": 1, "formula": "total == current_amount + historical_amount",
             "evidence": "Test", "evidence_page": 1},
        ],
    }
    (folder / "logics.json").write_text(json.dumps(logics))
    (folder / "cfo_data.json").write_text(json.dumps({"current_amount": 5.0, "historical_amount": 3.0}))
    portfolio = create_portfolio(
        ["Demo"], ["2024", "2025"], ["Q1", "Q2", "Q3", "Q4"],
        str(tmp_path), periods=[("2025", "Q3")],
    )
    assert "2024" not in portfolio["Demo"].history
    assert portfolio["Demo"].history["2025"]["Q2"] is None
    result = portfolio["Demo"].history["2025"]["Q3"]["z3_result"]
    assert result["is_compliant"]
    assert result["calculated_values"]["total"] == 8.0
