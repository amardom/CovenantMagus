from pathlib import Path
import pytest
from pypdf import PdfReader
import main

def test_main_full_flow(portfolio_inputs):
    config = {
        "var_x": {"name": "revenue", "direction": "down", "steps": 2, "max_pct": 0.2},
        "var_y": {"name": "operating_expenses", "direction": "up", "steps": 2, "max_pct": 0.2},
    }
    results = main.main(
        **portfolio_inputs,
        analysis_config={client: ["leverage_ratio", "ebitda"] for client in portfolio_inputs["clients"]},
        y_stress="2024", q_stress="Q1", stress_config=config,
        steps_x_refined=4, steps_y_refined=4,
    )
    assert set(results) == set(portfolio_inputs["clients"])
    for result in results.values():
        assert len(result["grid"]) == 3
        assert all(len(row) == 3 for row in result["grid"])
        assert result["grid"][0][0]["is_compliant"]
        assert not result["grid"][-1][-1]["is_compliant"]
        assert result["grid"][-1][-1]["val_x"] == pytest.approx(800.0)
        assert result["grid"][-1][-1]["val_y"] == pytest.approx(720.0)
        assert result["headroom_x"] == result["headroom_y"] == "20.0%"
    root = Path(portfolio_inputs["root_path"])
    for filename in ["portfolio_executive_summary.pdf", "portfolio_sensitivity_matrix_2024_Q1.pdf"]:
        text = "\n".join(page.extract_text() for page in PdfReader(root / filename).pages)
        assert all(client in text for client in portfolio_inputs["clients"])
