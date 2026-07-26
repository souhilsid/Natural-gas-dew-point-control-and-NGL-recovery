from __future__ import annotations

from pathlib import Path

from dwsim_openlca.config import PROJECT_ROOT, load_project_config, validate_feed_composition
from dwsim_openlca.dwsim.adapter import MockDWSIMAdapter, RealDWSIMAdapter
from dwsim_openlca.exceptions import DWSIMAutomationError
from dwsim_openlca.lca.allocation import mass_allocation_factor_sales_gas
from dwsim_openlca.lca.openlca_adapter import MockOpenLCAAdapter, OpenLCAAdapter
from dwsim_openlca.lca.parameter_mapping import map_inventory_to_openlca_parameters
from dwsim_openlca.processing.balances import recovery_percent, relative_mass_balance_error
from dwsim_openlca.processing.normalization import normalize_to_functional_unit
from dwsim_openlca.processing.schema import ScenarioAssessment, utc_timestamp
from dwsim_openlca.reporting.html_report import write_html_report
from dwsim_openlca.reporting.plots import write_basic_figures
from dwsim_openlca.reporting.tables import write_assessment_tables, write_excel_report


def run_mock_base_cases(project_root: Path = PROJECT_ROOT) -> list[ScenarioAssessment]:
    config = load_project_config()
    validate_feed_composition(config)
    project = config["project"]
    functional_unit = float(project["functional_unit_kg_sales_gas"])
    dwsim = MockDWSIMAdapter()
    lca = MockOpenLCAAdapter()
    rows: list[ScenarioAssessment] = []
    for scenario in config["scenarios"]:
        dwsim.load_simulation(scenario["dwsim_file"])
        dwsim.set_feed_conditions(config)
        dwsim.set_operating_parameters(scenario)
        dwsim.solve()
        result = dwsim.extract_results()
        inventory = normalize_to_functional_unit(result, functional_unit)
        impacts = lca.calculate_impacts(inventory)
        mass_error = relative_mass_balance_error(result)
        allocation_factor = mass_allocation_factor_sales_gas(result.sales_gas_kg_h, result.ngl_kg_h)
        rows.append(
            ScenarioAssessment(
                scenario_id=result.scenario_id,
                technology=result.technology,
                timestamp=utc_timestamp(),
                dwsim_file=result.dwsim_file,
                dwsim_version="mock",
                openlca_version="mock",
                openlca_database=config["openlca"]["database_name"],
                lcia_method=config["openlca"]["lcia_method_name"],
                converged=result.converged,
                mass_balance_error=mass_error,
                feed_kg_h=result.feed_kg_h,
                sales_gas_kg_h=result.sales_gas_kg_h,
                ngl_kg_h=result.ngl_kg_h,
                vent_kg_h=result.vent_kg_h,
                methane_recovery_percent=recovery_percent(
                    result.feed_components.methane_kg_h,
                    result.sales_gas_components.methane_kg_h + result.ngl_components.methane_kg_h,
                ),
                sales_gas_recovery_percent=recovery_percent(result.feed_kg_h, result.sales_gas_kg_h),
                propane_recovery_percent=recovery_percent(
                    result.feed_components.propane_kg_h,
                    result.ngl_components.propane_kg_h,
                ),
                butane_plus_recovery_percent=recovery_percent(
                    result.feed_components.butane_plus_kg_h,
                    result.ngl_components.butane_plus_kg_h,
                ),
                compressor_power_kw=result.compressor_power_kw,
                refrigeration_power_kw=result.refrigeration_power_kw,
                recompressor_power_kw=result.recompressor_power_kw,
                expander_power_kw=result.expander_power_kw,
                net_power_kw=result.net_power_kw,
                electricity_kwh_per_fu=inventory.electricity_kwh_per_fu,
                raw_gas_kg_per_fu=inventory.raw_gas_input_kg_per_fu,
                ngl_kg_per_fu=inventory.ngl_output_kg_per_fu,
                methane_air_kg_per_fu=inventory.methane_vent_kg_per_fu,
                co2_air_kg_per_fu=inventory.co2_vent_kg_per_fu,
                sales_gas_pressure_bar=result.sales_gas_pressure_bar,
                sales_gas_temperature_c=result.sales_gas_temperature_c,
                hydrocarbon_dew_point_c=result.hydrocarbon_dew_point_c,
                allocation_method=project["allocation_method"],
                allocation_factor_sales_gas=allocation_factor,
                warnings="; ".join(result.warnings),
                **impacts,
            )
        )

    tables_dir = project_root / "outputs" / "mock" / "tables"
    reports_dir = project_root / "outputs" / "mock" / "reports"
    figures_dir = project_root / "outputs" / "mock" / "figures"
    df = write_assessment_tables(rows, tables_dir)
    assumptions = {
        "functional_unit": "1,000 kg on-specification sales gas",
        "system_boundary": project["system_boundary"],
        "dew_point_note": project["hydrocarbon_dew_point_note"],
        "result_type": "Synthetic mock workflow output",
    }
    write_excel_report(df, reports_dir / "mock_assessment_report.xlsx", assumptions)
    write_html_report(df, reports_dir / "mock_assessment_report.html")
    write_basic_figures(df, figures_dir)
    return rows


def run_real_base_cases(project_root: Path = PROJECT_ROOT) -> list[ScenarioAssessment]:
    config = load_project_config()
    validate_feed_composition(config)
    project = config["project"]
    openlca_cfg = config["openlca"]
    functional_unit = float(project["functional_unit_kg_sales_gas"])
    lca = OpenLCAAdapter(openlca_cfg["ipc_host"], int(openlca_cfg["ipc_port"]))
    lca.connect()
    rows: list[ScenarioAssessment] = []
    for scenario in config["scenarios"]:
        dwsim_file = project_root / scenario["dwsim_file"]
        if not dwsim_file.exists():
            raise DWSIMAutomationError(
                f"DWSIM simulation file does not exist: {dwsim_file}. "
                "Place the real .dwxmz/.dwxml file at the configured path or update config/scenarios.yaml."
            )
        dwsim = RealDWSIMAdapter(config["dwsim_objects"])
        try:
            dwsim.load_simulation(str(dwsim_file))
            dwsim.set_feed_conditions(config)
            dwsim.set_operating_parameters(scenario)
            dwsim.solve()
            result = dwsim.extract_results()
            solved_path = project_root / "outputs" / "dwsim" / f"{scenario['id']}_solved.dwxmz"
            dwsim.save_simulation_copy(str(solved_path))
        finally:
            dwsim.close()

        inventory = normalize_to_functional_unit(result, functional_unit)
        parameters = map_inventory_to_openlca_parameters(inventory, config["openlca_parameter_mapping"])
        impacts = lca.calculate_product_system_impacts(
            openlca_cfg["product_systems"][result.technology],
            openlca_cfg["foreground_processes"][result.technology],
            openlca_cfg["lcia_method_name"],
            float(openlca_cfg["calculation_amount_kg_sales_gas"]),
            parameters,
        )
        missing_categories = [name for name, value in impacts.items() if value is None]
        warnings = list(result.warnings)
        warnings.extend(f"LCIA category not available: {name}" for name in missing_categories)
        warnings.extend(_constraint_warnings(config["constraints"], result))
        rows.append(_assessment_from_result(config, result, inventory, impacts, "; ".join(warnings)))

    df = write_assessment_tables(rows, project_root / "outputs" / "tables")
    write_excel_report(
        df,
        project_root / "outputs" / "reports" / "assessment_report.xlsx",
        {
            "functional_unit": "1,000 kg on-specification sales gas",
            "system_boundary": project["system_boundary"],
            "dew_point_note": project["hydrocarbon_dew_point_note"],
            "result_type": "Real DWSIM and real openLCA workflow output",
        },
    )
    write_html_report(df, project_root / "outputs" / "reports" / "assessment_report.html")
    write_basic_figures(df, project_root / "outputs" / "figures")
    return rows


def _assessment_from_result(
    config: dict,
    result,
    inventory,
    impacts: dict[str, float | None],
    warnings: str,
) -> ScenarioAssessment:
    project = config["project"]
    mass_error = relative_mass_balance_error(result)
    allocation_factor = mass_allocation_factor_sales_gas(result.sales_gas_kg_h, result.ngl_kg_h)
    return ScenarioAssessment(
        scenario_id=result.scenario_id,
        technology=result.technology,
        timestamp=utc_timestamp(),
        dwsim_file=result.dwsim_file,
        dwsim_version=getattr(result, "dwsim_version", "real"),
        openlca_version="real IPC",
        openlca_database=config["openlca"]["database_name"],
        lcia_method=config["openlca"]["lcia_method_name"],
        converged=result.converged,
        mass_balance_error=mass_error,
        feed_kg_h=result.feed_kg_h,
        sales_gas_kg_h=result.sales_gas_kg_h,
        ngl_kg_h=result.ngl_kg_h,
        vent_kg_h=result.vent_kg_h,
        methane_recovery_percent=recovery_percent(
            result.feed_components.methane_kg_h,
            result.sales_gas_components.methane_kg_h + result.ngl_components.methane_kg_h,
        ),
        sales_gas_recovery_percent=recovery_percent(result.feed_kg_h, result.sales_gas_kg_h),
        propane_recovery_percent=recovery_percent(result.feed_components.propane_kg_h, result.ngl_components.propane_kg_h),
        butane_plus_recovery_percent=recovery_percent(result.feed_components.butane_plus_kg_h, result.ngl_components.butane_plus_kg_h),
        compressor_power_kw=result.compressor_power_kw,
        refrigeration_power_kw=result.refrigeration_power_kw,
        recompressor_power_kw=result.recompressor_power_kw,
        expander_power_kw=result.expander_power_kw,
        net_power_kw=result.net_power_kw,
        electricity_kwh_per_fu=inventory.electricity_kwh_per_fu,
        raw_gas_kg_per_fu=inventory.raw_gas_input_kg_per_fu,
        ngl_kg_per_fu=inventory.ngl_output_kg_per_fu,
        methane_air_kg_per_fu=inventory.methane_vent_kg_per_fu,
        co2_air_kg_per_fu=inventory.co2_vent_kg_per_fu,
        sales_gas_pressure_bar=result.sales_gas_pressure_bar,
        sales_gas_temperature_c=result.sales_gas_temperature_c,
        hydrocarbon_dew_point_c=result.hydrocarbon_dew_point_c,
        allocation_method=project["allocation_method"],
        allocation_factor_sales_gas=allocation_factor,
        warnings=warnings,
        **impacts,
    )


def _constraint_warnings(constraints: dict, result) -> list[str]:
    warnings: list[str] = []
    if result.sales_gas_pressure_bar < float(constraints["minimum_sales_gas_pressure_bar"]):
        warnings.append("Sales-gas pressure is below configured minimum.")
    if result.sales_gas_temperature_c > float(constraints["maximum_sales_gas_temperature_c"]):
        warnings.append("Sales-gas temperature exceeds configured maximum.")
    if result.hydrocarbon_dew_point_c > float(constraints["maximum_hydrocarbon_dew_point_c"]):
        warnings.append("Hydrocarbon dew point exceeds configured maximum.")
    methane_recovery = recovery_percent(
        result.feed_components.methane_kg_h,
        result.sales_gas_components.methane_kg_h + result.ngl_components.methane_kg_h,
    )
    sales_recovery = recovery_percent(result.feed_kg_h, result.sales_gas_kg_h)
    if methane_recovery < float(constraints["minimum_methane_recovery_percent"]):
        warnings.append("Methane recovery is below configured minimum.")
    if sales_recovery < float(constraints["minimum_sales_gas_recovery_percent"]):
        warnings.append("Sales-gas recovery is below configured minimum.")
    if constraints.get("require_dwsim_convergence", True) and not result.converged:
        warnings.append("DWSIM convergence is required but scenario did not converge.")
    return warnings
