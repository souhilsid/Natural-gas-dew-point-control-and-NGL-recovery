from pathlib import Path

from dwsim_openlca.workflow import run_mock_base_cases


def test_mock_workflow_creates_outputs():
    root = Path(__file__).resolve().parents[1]
    rows = run_mock_base_cases(root)
    assert len(rows) == 3
    assert (root / "outputs" / "mock" / "tables" / "scenario_results.csv").exists()
    assert (root / "outputs" / "mock" / "reports" / "mock_assessment_report.html").exists()
