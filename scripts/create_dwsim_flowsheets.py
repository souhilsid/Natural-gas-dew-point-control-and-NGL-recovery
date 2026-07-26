from __future__ import annotations

from pathlib import Path
import os
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
DWSIM_ROOT = Path(os.environ.get("DWSIM_HOME", Path.home() / "AppData" / "Local" / "DWSIM"))


COMPOUND_MAP = {
    "methane": "Methane",
    "ethane": "Ethane",
    "propane": "Propane",
    "isobutane": "Isobutane",
    "n-butane": "N-butane",
    "isopentane": "Isopentane",
    "n-pentane": "N-pentane",
    "nitrogen": "Nitrogen",
    "carbon_dioxide": "Carbon dioxide",
}


def bootstrap_dwsim():
    os.environ["PATH"] = str(DWSIM_ROOT) + os.pathsep + os.environ.get("PATH", "")
    sys.path.insert(0, str(DWSIM_ROOT))
    import clr  # type: ignore

    clr.AddReference("DWSIM.Automation.FluentAPI")
    clr.AddReference("DWSIM.Automation")
    clr.AddReference("DWSIM.Interfaces")
    clr.AddReference("DWSIM.UnitOperations")
    clr.AddReference("DWSIM.Thermodynamics")
    import System  # type: ignore

    fluent = [
        assembly
        for assembly in System.AppDomain.CurrentDomain.GetAssemblies()
        if assembly.GetName().Name == "DWSIM.Automation.FluentAPI"
    ][0]
    flowsheet_type = fluent.GetType("DWSIM.Automation.FluentAPI.Flowsheet")
    property_packages_type = fluent.GetType("DWSIM.Automation.FluentAPI.PropertyPackages")
    quantity_type = fluent.GetType("DWSIM.Automation.FluentAPI.Q")

    class ReflectedFlowsheet:
        @staticmethod
        def Create(name: str):
            return flowsheet_type.GetMethod("Create", System.Array[System.Type]([System.String])).Invoke(None, [name])

    class ReflectedPropertyPackages:
        PengRobinson = property_packages_type.GetField("PengRobinson").GetValue(None)

    class ReflectedQ:
        @staticmethod
        def _call(name: str, value: float):
            return quantity_type.GetMethod(name, System.Array[System.Type]([System.Double])).Invoke(None, [float(value)])

        @classmethod
        def Celsius(cls, value: float):
            return cls._call("Celsius", value)

        @classmethod
        def Bar(cls, value: float):
            return cls._call("Bar", value)

        @classmethod
        def KgPerHour(cls, value: float):
            return cls._call("KgPerHour", value)

    from DWSIM.Automation import Automation3  # type: ignore

    return ReflectedFlowsheet, ReflectedPropertyPackages, ReflectedQ, Automation3


def load_config() -> dict:
    data: dict = {}
    for name in ("project.yaml", "feed.yaml", "scenarios.yaml"):
        data.update(yaml.safe_load((ROOT / "config" / name).read_text(encoding="utf-8")))
    return data


def add_feed(fs, q, config):
    feed_cfg = config["feed"]
    stream = (
        fs.AddMaterialStream("FEED")
        .At(q.Celsius(float(feed_cfg["temperature_c"])), q.Bar(float(feed_cfg["pressure_bar"])))
        .WithMassFlow(q.KgPerHour(float(feed_cfg["flow_kg_h"])))
    )
    set_composition(stream.Object, feed_cfg["composition_mol_fraction"])
    return stream


def set_composition(stream, composition: dict[str, float]) -> None:
    import System  # type: ignore

    names = [str(name) for name in stream.GetCompoundNames()]
    values = []
    for name in names:
        match = None
        for config_name, dwsim_name in COMPOUND_MAP.items():
            if dwsim_name.lower() == name.lower():
                match = config_name
                break
        values.append(float(composition.get(match, 0.0)) if match else 0.0)
    total = sum(values)
    if total <= 0:
        raise RuntimeError(f"Could not map feed composition to DWSIM compounds: {names}")
    values = [value / total for value in values]
    stream.SetOverallMolarComposition(System.Array[System.Double](values))


def base_flowsheet(name: str, Flowsheet, PropertyPackages):
    fs = Flowsheet.Create(name)
    for compound in COMPOUND_MAP.values():
        fs.WithCompound(compound)
    fs.WithPropertyPackage(PropertyPackages.PengRobinson)
    return fs


def create_mechanical_refrigeration(config, output: Path) -> None:
    Flowsheet, PropertyPackages, Q, Automation3 = bootstrap_dwsim()
    fs = base_flowsheet("Mechanical refrigeration dew-point control", Flowsheet, PropertyPackages)
    feed = add_feed(fs, Q, config)
    chilled = fs.AddMaterialStream("MR-CHILLED")
    sep_gas = fs.AddMaterialStream("MR-SEP-GAS")
    letdown_gas = fs.AddMaterialStream("MR-LET-GAS")
    sales = fs.AddMaterialStream("SALES-GAS")
    ngl = fs.AddMaterialStream("NGL")
    vent = fs.AddMaterialStream("VENT")
    sep_temperature = next(s for s in config["scenarios"] if s["id"] == "MR_BASE")["separator_temperature_c"]

    (
        fs.AddCooler("CHILLER-01")
        .WithOutletTemperature(Q.Celsius(float(sep_temperature)))
        .WithPressureDrop(Q.Bar(0.5))
        .ConnectFeed(feed, 0)
        .ConnectProduct(chilled, 0)
    )
    (
        fs.AddSeparator("SEP-LT")
        .ConnectFeed(chilled, 0)
        .ConnectProduct(sep_gas, 0)
        .ConnectProduct(ngl, 1)
        .ConnectProduct(vent, 2)
    )
    (
        fs.AddValve("VALVE-PROD")
        .WithOutletPressure(Q.Bar(float(config["project"]["sales_gas_pressure_bar"])))
        .ConnectFeed(sep_gas, 0)
        .ConnectProduct(letdown_gas, 0)
    )
    (
        fs.AddHeater("PROD-TEMP")
        .WithOutletTemperature(Q.Celsius(float(config["project"]["sales_gas_temperature_c"])))
        .ConnectFeed(letdown_gas, 0)
        .ConnectProduct(sales, 0)
    )

    ref_in = (
        fs.AddMaterialStream("REF-IN")
        .At(Q.Celsius(-20.0), Q.Bar(2.0))
        .WithMassFlow(Q.KgPerHour(500.0))
    )
    set_composition(ref_in.Object, {"propane": 1.0})
    ref_out = fs.AddMaterialStream("REF-OUT")
    (
        fs.AddCompressor("COMP-REF")
        .WithOutletPressure(Q.Bar(10.0))
        .WithAdiabaticEfficiencyPercent(75.0)
        .ConnectFeed(ref_in, 0)
        .ConnectProduct(ref_out, 0)
    )
    fs.AutoLayout()
    fs.Solve()
    fs.Save(str(output), True)


def create_jt_expansion(config, output: Path) -> None:
    Flowsheet, PropertyPackages, Q, Automation3 = bootstrap_dwsim()
    fs = base_flowsheet("JT expansion dew-point control", Flowsheet, PropertyPackages)
    scenario = next(s for s in config["scenarios"] if s["id"] == "JT_BASE")
    feed = add_feed(fs, Q, config)
    jt_out = fs.AddMaterialStream("JT-OUT")
    sep_gas = fs.AddMaterialStream("SEP-GAS")
    ngl = fs.AddMaterialStream("NGL")
    vent = fs.AddMaterialStream("VENT")
    comp_gas = fs.AddMaterialStream("COMP-GAS")
    sales = fs.AddMaterialStream("SALES-GAS")
    (
        fs.AddValve("VALVE-JT")
        .WithOutletPressure(Q.Bar(float(scenario["valve_outlet_pressure_bar"])))
        .ConnectFeed(feed, 0)
        .ConnectProduct(jt_out, 0)
    )
    (
        fs.AddSeparator("SEP-LT")
        .ConnectFeed(jt_out, 0)
        .ConnectProduct(sep_gas, 0)
        .ConnectProduct(ngl, 1)
        .ConnectProduct(vent, 2)
    )
    (
        fs.AddCompressor("COMP-REC")
        .WithOutletPressure(Q.Bar(float(config["project"]["sales_gas_pressure_bar"])))
        .WithAdiabaticEfficiencyPercent(float(scenario["compressor_efficiency"]) * 100.0)
        .ConnectFeed(sep_gas, 0)
        .ConnectProduct(comp_gas, 0)
    )
    (
        fs.AddCooler("PROD-TEMP")
        .WithOutletTemperature(Q.Celsius(float(config["project"]["sales_gas_temperature_c"])))
        .ConnectFeed(comp_gas, 0)
        .ConnectProduct(sales, 0)
    )
    fs.AutoLayout()
    fs.Solve()
    fs.Save(str(output), True)


def create_turboexpander(config, output: Path) -> None:
    Flowsheet, PropertyPackages, Q, Automation3 = bootstrap_dwsim()
    fs = base_flowsheet("Turboexpander NGL recovery", Flowsheet, PropertyPackages)
    scenario = next(s for s in config["scenarios"] if s["id"] == "TE_BASE")
    feed = add_feed(fs, Q, config)
    exp_out = fs.AddMaterialStream("EXP-OUT")
    sep_gas = fs.AddMaterialStream("SEP-GAS")
    ngl = fs.AddMaterialStream("NGL")
    vent = fs.AddMaterialStream("VENT")
    comp_gas = fs.AddMaterialStream("COMP-GAS")
    sales = fs.AddMaterialStream("SALES-GAS")
    (
        fs.AddExpander("EXP-01")
        .WithOutletPressure(Q.Bar(float(scenario["expander_outlet_pressure_bar"])))
        .WithAdiabaticEfficiencyPercent(float(scenario["expander_efficiency"]) * 100.0)
        .ConnectFeed(feed, 0)
        .ConnectProduct(exp_out, 0)
    )
    (
        fs.AddSeparator("SEP-LT")
        .ConnectFeed(exp_out, 0)
        .ConnectProduct(sep_gas, 0)
        .ConnectProduct(ngl, 1)
        .ConnectProduct(vent, 2)
    )
    (
        fs.AddCompressor("COMP-REC")
        .WithOutletPressure(Q.Bar(float(config["project"]["sales_gas_pressure_bar"])))
        .WithAdiabaticEfficiencyPercent(float(scenario["recompressor_efficiency"]) * 100.0)
        .ConnectFeed(sep_gas, 0)
        .ConnectProduct(comp_gas, 0)
    )
    (
        fs.AddCooler("PROD-TEMP")
        .WithOutletTemperature(Q.Celsius(float(config["project"]["sales_gas_temperature_c"])))
        .ConnectFeed(comp_gas, 0)
        .ConnectProduct(sales, 0)
    )
    fs.AutoLayout()
    fs.Solve()
    fs.Save(str(output), True)


def main() -> None:
    config = load_config()
    outdir = ROOT / "models" / "dwsim"
    outdir.mkdir(parents=True, exist_ok=True)
    jobs = [
        (create_mechanical_refrigeration, outdir / "mechanical_refrigeration.dwxmz"),
        (create_jt_expansion, outdir / "jt_expansion.dwxmz"),
        (create_turboexpander, outdir / "turboexpander.dwxmz"),
    ]
    for func, output in jobs:
        print(f"Creating {output}")
        func(config, output)
        print(f"Wrote {output} ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
