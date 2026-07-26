from dwsim_openlca.dwsim.adapter import MockDWSIMAdapter
from dwsim_openlca.config import load_project_config
from dwsim_openlca.processing.normalization import normalize_to_functional_unit


def test_normalization_uses_sales_gas_functional_unit():
    config = load_project_config()
    scenario = config["scenarios"][0]
    adapter = MockDWSIMAdapter()
    adapter.load_simulation(scenario["dwsim_file"])
    adapter.set_feed_conditions(config)
    adapter.set_operating_parameters(scenario)
    adapter.solve()
    result = adapter.extract_results()
    inventory = normalize_to_functional_unit(result, 1000.0)
    assert round(inventory.raw_gas_input_kg_per_fu, 6) == round(10000 / 9400 * 1000, 6)
    assert inventory.electricity_kwh_per_fu > 0

