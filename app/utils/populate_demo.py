"""Populate demo inputs; verification and reports belong to the existing flow."""
import json
from pathlib import Path

DEMO_PATH = Path(__file__).resolve().parents[2] / "tests" / "demo"

def populate_company(root_path=DEMO_PATH / "Fund_Demo"):
    template = json.loads((DEMO_PATH / "logics_template.json").read_text(encoding="utf-8"))
    periods = json.loads((DEMO_PATH / "demo_inputs.json").read_text(encoding="utf-8"))
    for period, cfo_data in periods.items():
        logics = dict(template, audit_id=f"DemoEnergy_{period}")
        folder = Path(root_path) / "DemoEnergy" / period
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in (("logics.json", logics), ("cfo_data.json", cfo_data)):
            (folder / name).write_text(
                json.dumps(content, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )

if __name__ == "__main__":
    populate_company()
