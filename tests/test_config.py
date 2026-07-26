from dwsim_openlca.config import load_project_config, validate_feed_composition


def test_feed_composition_sums_to_one():
    config = load_project_config()
    composition = validate_feed_composition(config)
    assert abs(sum(composition.values()) - 1.0) < 1e-8

