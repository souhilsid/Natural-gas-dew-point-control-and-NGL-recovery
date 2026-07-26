from dwsim_openlca.dwsim.adapter import MockDWSIMAdapter
from dwsim_openlca.config import load_project_config
from dwsim_openlca.processing.balances import relative_mass_balance_error


def test_mock_mass_balance_is_closed():
    config = load_project_config()
    for scenario in config["scenarios"]:
        adapter = MockDWSIMAdapter()
        adapter.load_simulation(scenario["dwsim_file"])
        adapter.set_feed_conditions(config)
        adapter.set_operating_parameters(scenario)
        adapter.solve()
        result = adapter.extract_results()
        assert relative_mass_balance_error(result) < 1e-12

