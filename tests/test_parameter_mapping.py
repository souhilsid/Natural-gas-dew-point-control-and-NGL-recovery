from dwsim_openlca.config import load_project_config
from dwsim_openlca.dwsim.adapter import MockDWSIMAdapter
from dwsim_openlca.lca.parameter_mapping import map_inventory_to_openlca_parameters
from dwsim_openlca.processing.normalization import normalize_to_functional_unit


def test_parameter_mapping_contains_openlca_names():
    config = load_project_config()
    scenario = config["scenarios"][0]
    adapter = MockDWSIMAdapter()
    adapter.load_simulation(scenario["dwsim_file"])
    adapter.set_feed_conditions(config)
    adapter.set_operating_parameters(scenario)
    adapter.solve()
    inventory = normalize_to_functional_unit(adapter.extract_results(), 1000)
    mapped = map_inventory_to_openlca_parameters(inventory, config["openlca_parameter_mapping"])
    assert "electricity_kwh_per_kg_sales_gas" in mapped
    assert mapped["raw_gas_kg_per_kg_sales_gas"] > 1.0

