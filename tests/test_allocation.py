from dwsim_openlca.lca.allocation import mass_allocation_factor_sales_gas


def test_mass_allocation_factor():
    assert round(mass_allocation_factor_sales_gas(900, 100), 6) == 0.9

