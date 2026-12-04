import ast
import json
from pathlib import Path

import pytest

from app.core.report import format_formula, generate_initial_report, get_rule_presentation
from pypdf import PdfReader

@pytest.mark.parametrize("model", ["demo", "synthetic"])
def test_formula_layout_preserves_expression(model, financial_model):
    logics = (json.loads(Path("tests/demo/logics_template.json").read_text())
              if model == "demo" else financial_model[0])
    for rule in logics["logical_conditions"]:
        original = ast.parse(rule["formula"], mode="eval")
        formatted = ast.parse(format_formula(rule["formula"]), mode="eval")
        assert ast.dump(formatted) == ast.dump(original), rule["id"]

def test_initial_report_contains_every_rule_and_variable(tmp_path):
    import re
    logics = json.loads(Path("tests/demo/logics_template.json").read_text())
    logics["audit_id"] = "Demo_formalization"
    output = tmp_path / "initial.pdf"
    generate_initial_report(logics, output)
    text = "\n".join(page.extract_text() for page in PdfReader(output).pages)
    assert [int(n) for n in re.findall(r"Rule (\d+)", text)] == [r["id"] for r in logics["logical_conditions"]] * 2
    assert all(v["name"] in text for v in logics["variables"])
    reading = text.split("Appendix A.")[0]
    assert "Recognition of the current cure" in reading
    assert "strictly before the cure deadline" in reading
    assert "If(" not in reading and "And(" not in reading
    assert "PASSED" not in text and "BREACH" not in text

def test_formula_change_requires_review_of_financial_reading():
    rule = json.loads(Path("tests/demo/logics_template.json").read_text())["logical_conditions"][-1]
    rule["formula"] = "coverage_after >= 2.5"
    with pytest.raises(ValueError, match="financial reading must be reviewed"):
        get_rule_presentation(rule)
