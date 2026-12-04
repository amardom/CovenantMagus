"""Run the demo through the same main.main flow as tests/unit/test_main.py."""
from copy import deepcopy
from pathlib import Path
import sys

REPOSITORY = Path(__file__).resolve().parents[2]
if str(REPOSITORY) not in sys.path:
    sys.path.insert(0, str(REPOSITORY))

import main
from app.utils.populate_demo import populate_company

ROOT_PATH = str(Path(__file__).resolve().parent / "Fund_Demo")
CLIENTS = ["DemoEnergy"]
YEARS = ["2024", "2025"]
QUARTERS = ["Q1", "Q2", "Q3", "Q4"]
PERIODS = [("2024", "Q3"), ("2024", "Q4")] + [("2025", q) for q in QUARTERS]
ANALYSIS_CONFIG = {"DemoEnergy": ["debt_ratio_after", "coverage_after"]}
STRESS_CONFIG = {
    "var_x": {"name": "debt", "direction": "up", "steps": 8, "max_pct": 0.4},
    "var_y": {"name": "ebitda", "direction": "down", "steps": 8, "max_pct": 0.4},
}

def test_demo():
    populate_company(ROOT_PATH)
    return main.main(
        CLIENTS, YEARS, QUARTERS, ROOT_PATH, ANALYSIS_CONFIG,
        "2025", "Q4", deepcopy(STRESS_CONFIG), 20, 20,
        periods=PERIODS,
    )

if __name__ == "__main__":
    test_demo()
