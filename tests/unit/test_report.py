import pytest
from pypdf import PdfReader
from app.core.portfolio import create_portfolio
from app.core.postprocessing import calculate_stress_matrix
from app.core.report import (
    generate_initial_report, generate_final_report,
    generate_portfolio_report, generate_matrix_report,
)
from app.core.z3engine import verify_logics

def read_pdf(path):
    reader = PdfReader(path)
    assert reader.pages
    return "\n".join(page.extract_text() for page in reader.pages)

def test_generate_initial_report(tmp_path, financial_model):
    logics, _ = financial_model
    output = tmp_path / "initial.pdf"
    generate_initial_report(logics, output)
    text = read_pdf(output)
    assert "Contract formalization" in text
    assert logics["audit_id"] in text
    assert all(variable["name"] in text for variable in logics["variables"])
    assert all(f"Rule {rule['id']}" in text for rule in logics["logical_conditions"])
    assert "PASSED" not in text and "FAILED" not in text

@pytest.mark.parametrize("compliant", [True, False])
def test_generate_final_report(tmp_path, financial_model, compliant):
    logics, inputs = financial_model
    if not compliant:
        inputs["total_debt"] = 3000.0
    result = verify_logics(logics, inputs)
    assert result["is_compliant"] is compliant
    output = tmp_path / "final.pdf"
    generate_final_report(result, logics, inputs, output)
    text = read_pdf(output)
    assert logics["audit_id"] in text
    assert ("PASSED /" if compliant else "FAILED /") in text
    assert all(name in text for name in inputs)
    if compliant:
        assert "ebitda" in text and "400.00" in text
        assert "net_debt" in text and "900.00" in text
    else:
        assert "No satisfying model is available" in text
        assert "Conflicting rule IDs:" in text
        assert "PASSED /" not in text

def test_generate_portfolio_report(tmp_path, portfolio_inputs):
    portfolio = create_portfolio(**portfolio_inputs)
    output = tmp_path / "dashboard.pdf"
    config = {client: ["leverage_ratio", "ebitda"] for client in portfolio}
    generate_portfolio_report(portfolio, config, output)
    text = read_pdf(output)
    assert "Portfolio dashboard" in text
    assert all(client in text for client in portfolio)
    assert all(year in text for year in portfolio_inputs["years"])
    assert "2.25 / 400.00" in text

def test_generate_matrix_report(tmp_path, portfolio_inputs):
    portfolio = create_portfolio(**portfolio_inputs)
    config = {
        "var_x": {"name": "revenue", "direction": "down", "steps": 2, "max_pct": 0.2},
        "var_y": {"name": "operating_expenses", "direction": "up", "steps": 2, "max_pct": 0.2},
    }
    results = calculate_stress_matrix(portfolio, portfolio_inputs["clients"], "2024", "Q1", config)
    output = tmp_path / "matrix.pdf"
    generate_matrix_report(results, "2024", "Q1", output)
    reader = PdfReader(output)
    assert len(reader.pages) == len(portfolio)
    for client, page in zip(portfolio, reader.pages):
        text = page.extract_text()
        assert client in text and "2024 Q1" in text
        assert "Revenue" in text and "Operating Expenses" in text
        assert "OK" in text and "BREACH" in text
        assert "Individual headroom" in text
