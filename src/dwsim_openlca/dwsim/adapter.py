from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
import os
import sys
import time
from typing import Any

from dwsim_openlca.dwsim.discovery import find_dwsim_installations
from dwsim_openlca.exceptions import DWSIMAutomationError, DWSIMObjectNotFoundError
from dwsim_openlca.processing.schema import DWSIMScenarioResult, StreamComponentResult


class DWSIMAdapter(ABC):
    @abstractmethod
    def load_simulation(self, file_path: str) -> None: ...

    @abstractmethod
    def set_feed_conditions(self, feed_config: dict[str, Any]) -> None: ...

    @abstractmethod
    def set_operating_parameters(self, scenario_config: dict[str, Any]) -> None: ...

    @abstractmethod
    def solve(self) -> None: ...

    @abstractmethod
    def check_convergence(self) -> bool: ...

    @abstractmethod
    def extract_results(self) -> DWSIMScenarioResult: ...

    @abstractmethod
    def save_simulation_copy(self, output_path: str) -> None: ...

    @abstractmethod
    def close(self) -> None: ...


class RealDWSIMAdapter(DWSIMAdapter):
    COMPOUND_ALIASES = {
        "methane": ("Methane",),
        "ethane": ("Ethane",),
        "propane": ("Propane",),
        "carbon_dioxide": ("Carbon dioxide", "Carbon Dioxide", "CO2"),
        "nitrogen": ("Nitrogen",),
        "isobutane": ("Isobutane", "i-Butane", "I-Butane"),
        "n-butane": ("N-butane", "n-Butane", "Normal butane"),
        "isopentane": ("Isopentane", "i-Pentane", "I-Pentane"),
        "n-pentane": ("N-pentane", "n-Pentane", "Normal pentane"),
    }

    def __init__(self, dwsim_objects: dict[str, str], dwsim_root: str | None = None, timeout_seconds: int = 300) -> None:
        self.dwsim_objects = dwsim_objects
        self.timeout_seconds = timeout_seconds
        self.dwsim_root = Path(dwsim_root) if dwsim_root else self._detect_root()
        self.automation: Any | None = None
        self.flowsheet: Any | None = None
        self.file_path = ""
        self.feed_config: dict[str, Any] = {}
        self.scenario_config: dict[str, Any] = {}
        self.solve_errors: list[str] = []
        self.version = ""
        self._load_dotnet()

    def _detect_root(self) -> Path:
        installations = find_dwsim_installations()
        if not installations:
            raise DWSIMAutomationError("DWSIM was not found. Set DWSIM_HOME or DWSIM_DIR and rerun detection.")
        return Path(installations[0].root)

    def _load_dotnet(self) -> None:
        if sys.version_info >= (3, 13):
            raise DWSIMAutomationError(
                "Real DWSIM automation requires pythonnet. Use the project .venv created with Python 3.12: "
                ".venv\\Scripts\\python -m dwsim_openlca run-base-cases"
            )
        os.environ["PATH"] = str(self.dwsim_root) + os.pathsep + os.environ.get("PATH", "")
        sys.path.insert(0, str(self.dwsim_root))
        try:
            import clr  # type: ignore

            clr.AddReference(str(self.dwsim_root / "DWSIM.Interfaces.dll"))
            clr.AddReference(str(self.dwsim_root / "DWSIM.Automation.dll"))
            clr.AddReference(str(self.dwsim_root / "DWSIM.Thermodynamics.dll"))
            from DWSIM.Automation import Automation3  # type: ignore

            self.automation = Automation3()
            self.version = str(self.automation.GetVersion())
        except Exception as exc:
            raise DWSIMAutomationError(f"Failed to load DWSIM .NET automation from {self.dwsim_root}: {exc}") from exc

    def load_simulation(self, file_path: str) -> None:
        path = Path(file_path)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists():
            raise DWSIMAutomationError(
                f"DWSIM simulation file does not exist: {path}. "
                "Place the real .dwxmz/.dwxml file at the configured path or update config/scenarios.yaml."
            )
        self.file_path = str(path)
        try:
            self.flowsheet = self.automation.LoadFlowsheet2(str(path))
        except Exception as exc:
            raise DWSIMAutomationError(f"Failed to load DWSIM flowsheet {path}: {exc}") from exc
        self._validate_required_objects()

    def set_feed_conditions(self, feed_config: dict[str, Any]) -> None:
        self.feed_config = feed_config
        feed = feed_config["feed"]
        stream = self._object(self.dwsim_objects["feed_stream"])
        stream.SetTemperature(float(feed["temperature_c"]) + 273.15)
        stream.SetPressure(float(feed["pressure_bar"]) * 100000.0)
        stream.SetMassFlow(float(feed["flow_kg_h"]) / 3600.0)
        names = [str(name) for name in stream.GetCompoundNames()]
        fractions = [0.0] * len(names)
        missing: list[str] = []
        for config_name, value in feed["composition_mol_fraction"].items():
            idx = self._compound_index(config_name, names)
            if idx is None and float(value) != 0.0:
                missing.append(config_name)
            elif idx is not None:
                fractions[idx] = float(value)
        if missing:
            raise DWSIMAutomationError(
                f"Feed compounds are missing from DWSIM file {self.file_path}: {missing}. "
                f"Available DWSIM compounds: {names}"
            )
        self._set_overall_molar_composition(stream, fractions)

    def set_operating_parameters(self, scenario_config: dict[str, Any]) -> None:
        self.scenario_config = scenario_config
        self._validate_required_objects()
        tech = scenario_config["technology"]
        if tech == "jt_expansion" and "valve_outlet_pressure_bar" in scenario_config:
            self._set_if_present(self.dwsim_objects["jt_valve"], "OutletPressure", float(scenario_config["valve_outlet_pressure_bar"]) * 100000.0)
        if tech == "turboexpander" and "expander_outlet_pressure_bar" in scenario_config:
            self._set_if_present(self.dwsim_objects["turboexpander"], "OutletPressure", float(scenario_config["expander_outlet_pressure_bar"]) * 100000.0)
        if tech == "turboexpander" and "expander_efficiency" in scenario_config:
            self._set_if_present(self.dwsim_objects["turboexpander"], "AdiabaticEfficiency", float(scenario_config["expander_efficiency"]) * 100.0)
        if "compressor_efficiency" in scenario_config and self.dwsim_objects.get("product_compressor"):
            self._set_if_present(self.dwsim_objects["product_compressor"], "AdiabaticEfficiency", float(scenario_config["compressor_efficiency"]) * 100.0)
        if "recompressor_efficiency" in scenario_config and self.dwsim_objects.get("recompressor"):
            self._set_if_present(self.dwsim_objects["recompressor"], "AdiabaticEfficiency", float(scenario_config["recompressor_efficiency"]) * 100.0)

    def solve(self) -> None:
        start = time.perf_counter()
        try:
            errors = self.automation.CalculateFlowsheet3(self.flowsheet, self.timeout_seconds)
        except Exception as exc:
            raise DWSIMAutomationError(f"DWSIM solve failed for {self.scenario_config.get('id', '<unknown>')}: {exc}") from exc
        self.solve_errors = [str(err) for err in errors] if errors is not None else []
        self.execution_seconds = time.perf_counter() - start

    def check_convergence(self) -> bool:
        return len(self.solve_errors) == 0

    def extract_results(self) -> DWSIMScenarioResult:
        feed = self._stream_result(self.dwsim_objects["feed_stream"])
        sales = self._stream_result(self.dwsim_objects["sales_gas_stream"])
        ngl = self._stream_result(self.dwsim_objects["ngl_stream"])
        vent_tag = self.dwsim_objects.get("vent_stream")
        vent = self._stream_result(vent_tag) if vent_tag and self._has_object(vent_tag) else (0.0, StreamComponentResult())

        warnings = list(self.solve_errors)
        if vent_tag and not self._has_object(vent_tag):
            warnings.append(f"Vent stream tag {vent_tag} was not found; vent emissions set to zero.")
        sales_stream = self._object(self.dwsim_objects["sales_gas_stream"])

        return DWSIMScenarioResult(
            scenario_id=self.scenario_config["id"],
            technology=self.scenario_config["technology"],
            dwsim_file=self.file_path,
            converged=self.check_convergence(),
            feed_kg_h=feed[0],
            sales_gas_kg_h=sales[0],
            ngl_kg_h=ngl[0],
            vent_kg_h=vent[0],
            feed_components=feed[1],
            sales_gas_components=sales[1],
            ngl_components=ngl[1],
            vent_components=vent[1],
            compressor_power_kw=self._power_kw("product_compressor"),
            refrigeration_power_kw=self._power_kw("refrigeration_compressor"),
            recompressor_power_kw=self._power_kw("recompressor"),
            expander_power_kw=self._power_kw("turboexpander"),
            auxiliary_power_kw=float(self.feed_config.get("utilities", {}).get("auxiliary_power_kw", 0.0)),
            heat_exchanger_duty_kw=self._power_kw("feed_heat_exchanger"),
            chiller_duty_kw=self._power_kw("chiller"),
            sales_gas_pressure_bar=sales_stream.GetPressure() / 100000.0,
            sales_gas_temperature_c=sales_stream.GetTemperature() - 273.15,
            hydrocarbon_dew_point_c=self._dew_point_c(sales_stream),
            warnings=warnings,
            execution_seconds=getattr(self, "execution_seconds", 0.0),
        )

    def save_simulation_copy(self, output_path: str) -> None:
        self.automation.SaveFlowsheet(self.flowsheet, output_path, True)

    def close(self) -> None:
        if self.automation is not None:
            try:
                self.automation.ReleaseResources()
            except Exception:
                pass

    def available_tags(self) -> list[str]:
        tags: list[str] = []
        for item in self.flowsheet.SimulationObjects:
            try:
                tags.append(str(item.Value.GraphicObject.Tag))
            except Exception:
                pass
        return sorted(tags)

    def _validate_required_objects(self) -> None:
        required_keys = ["feed_stream", "sales_gas_stream", "ngl_stream"]
        tech = self.scenario_config.get("technology") if self.scenario_config else None
        if tech == "jt_expansion":
            required_keys.append("jt_valve")
        elif tech == "turboexpander":
            required_keys.extend(["turboexpander", "recompressor"])
        elif tech == "mechanical_refrigeration":
            required_keys.extend(["refrigeration_compressor", "chiller"])
        missing = [self.dwsim_objects[key] for key in required_keys if key in self.dwsim_objects and not self._has_object(self.dwsim_objects[key])]
        if missing:
            raise DWSIMObjectNotFoundError(
                f"Missing required DWSIM object tags in {self.file_path}: {missing}. "
                f"Available tags: {self.available_tags()}"
            )

    def _has_object(self, tag: str) -> bool:
        try:
            self.flowsheet.GetObject(tag)
            return True
        except Exception:
            return False

    def _object(self, tag: str) -> Any:
        try:
            obj = self.flowsheet.GetObject(tag)
            return getattr(obj, "__implementation__", obj)
        except Exception as exc:
            raise DWSIMObjectNotFoundError(
                f"DWSIM object tag {tag} was not found in {self.file_path}. Available tags: {self.available_tags()}"
            ) from exc

    def _set_object_property(self, tag: str, property_name: str, value: float) -> None:
        obj = self._object(tag)
        if not hasattr(obj, property_name):
            raise DWSIMAutomationError(f"Object {tag} does not expose property {property_name}.")
        setattr(obj, property_name, value)

    def _set_if_present(self, tag: str, property_name: str, value: float) -> None:
        if self._has_object(tag) and hasattr(self._object(tag), property_name):
            setattr(self._object(tag), property_name, value)

    def _compound_index(self, config_name: str, dwsim_names: list[str]) -> int | None:
        aliases = self.COMPOUND_ALIASES.get(config_name, (config_name,))
        normalized = {name.lower(): i for i, name in enumerate(dwsim_names)}
        for alias in aliases:
            idx = normalized.get(alias.lower())
            if idx is not None:
                return idx
        return None

    def _compound_mass_flow(self, stream: Any, config_name: str) -> float:
        for alias in self.COMPOUND_ALIASES.get(config_name, (config_name,)):
            try:
                return float(stream.GetCompoundMassFlow(alias)) * 3600.0
            except Exception:
                continue
        return 0.0

    def _set_overall_molar_composition(self, stream: Any, fractions: list[float]) -> None:
        import System  # type: ignore

        arr = System.Array[System.Double](fractions)
        stream.SetOverallMolarComposition(arr)

    def _stream_result(self, tag: str) -> tuple[float, StreamComponentResult]:
        stream = self._object(tag)
        return (
            float(stream.GetMassFlow()) * 3600.0,
            StreamComponentResult(
                methane_kg_h=self._compound_mass_flow(stream, "methane"),
                ethane_kg_h=self._compound_mass_flow(stream, "ethane"),
                propane_kg_h=self._compound_mass_flow(stream, "propane"),
                carbon_dioxide_kg_h=self._compound_mass_flow(stream, "carbon_dioxide"),
                butane_plus_kg_h=sum(
                    self._compound_mass_flow(stream, name)
                    for name in ("isobutane", "n-butane", "isopentane", "n-pentane")
                ),
            ),
        )

    def _power_kw(self, object_key: str) -> float:
        tag = self.dwsim_objects.get(object_key)
        if not tag or not self._has_object(tag):
            return 0.0
        obj = self._object(tag)
        for prop in ("HeatDuty", "DeltaQ", "EnergyFlow"):
            if hasattr(obj, prop):
                value = getattr(obj, prop)
                if value is not None:
                    return abs(float(value))
        return 0.0

    def _dew_point_c(self, stream: Any) -> float:
        try:
            import System  # type: ignore

            property_package = stream.GetPropertyPackageObject()
            if not hasattr(property_package, "DW_CalcDewT"):
                raise DWSIMAutomationError(
                    f"Property package {property_package.GetType().FullName} does not expose DW_CalcDewT."
                )
            property_package.CurrentMaterialStream = stream
            names = [str(name) for name in stream.GetCompoundNames()]
            molar_flows = [float(stream.GetCompoundMolarFlow(name)) for name in names]
            total_molar_flow = sum(molar_flows)
            if total_molar_flow <= 0:
                raise DWSIMAutomationError("Sales-gas stream has non-positive total molar flow; cannot extract dew point.")
            mole_fractions = [flow / total_molar_flow for flow in molar_flows]
            composition = System.Array[System.Double](mole_fractions)
            initial_k = System.Array[System.Double]([1.0] * len(mole_fractions))
            result = property_package.DW_CalcDewT(
                composition,
                float(stream.GetPressure()),
                float(stream.GetTemperature()),
                initial_k,
                False,
            )
            dew_point_k = float(result[4])
            return dew_point_k - 273.15
        except DWSIMAutomationError:
            raise
        except Exception as exc:
            raise DWSIMAutomationError(
                f"Failed to extract hydrocarbon dew point directly from DWSIM DW_CalcDewT "
                f"for stream {stream.GraphicObject.Tag}: {exc}"
            ) from exc


class MockDWSIMAdapter(DWSIMAdapter):
    def __init__(self) -> None:
        self.file_path = ""
        self.feed_config: dict[str, Any] = {}
        self.scenario_config: dict[str, Any] = {}
        self.solved = False

    def load_simulation(self, file_path: str) -> None:
        self.file_path = file_path

    def set_feed_conditions(self, feed_config: dict[str, Any]) -> None:
        self.feed_config = feed_config

    def set_operating_parameters(self, scenario_config: dict[str, Any]) -> None:
        self.scenario_config = scenario_config

    def solve(self) -> None:
        self.solved = True

    def check_convergence(self) -> bool:
        return self.solved

    def extract_results(self) -> DWSIMScenarioResult:
        scenario_id = self.scenario_config["id"]
        technology = self.scenario_config["technology"]
        feed_kg_h = float(self.feed_config["feed"]["flow_kg_h"])
        profiles = {
            "mechanical_refrigeration": {
                "sales": 9400.0,
                "ngl": 580.0,
                "vent": 20.0,
                "comp": 60.0,
                "ref": 420.0,
                "rec": 95.0,
                "exp": 0.0,
                "dew": -7.0,
            },
            "jt_expansion": {
                "sales": 9300.0,
                "ngl": 660.0,
                "vent": 40.0,
                "comp": 80.0,
                "ref": 0.0,
                "rec": 360.0,
                "exp": 0.0,
                "dew": -6.0,
            },
            "turboexpander": {
                "sales": 9250.0,
                "ngl": 735.0,
                "vent": 15.0,
                "comp": 70.0,
                "ref": 0.0,
                "rec": 300.0,
                "exp": 160.0,
                "dew": -9.0,
            },
        }
        p = profiles[technology]
        scale = feed_kg_h / 10000.0
        feed = StreamComponentResult(
            methane_kg_h=7420.0 * scale,
            ethane_kg_h=1020.0 * scale,
            propane_kg_h=620.0 * scale,
            carbon_dioxide_kg_h=100.0 * scale,
            butane_plus_kg_h=520.0 * scale,
        )
        methane_to_vent = {"mechanical_refrigeration": 12.0, "jt_expansion": 28.0, "turboexpander": 8.0}[technology] * scale
        methane_to_ngl = {"mechanical_refrigeration": 110.0, "jt_expansion": 135.0, "turboexpander": 150.0}[technology] * scale
        sales = StreamComponentResult(
            methane_kg_h=feed.methane_kg_h - methane_to_vent - methane_to_ngl,
            ethane_kg_h=feed.ethane_kg_h * {"mechanical_refrigeration": 0.72, "jt_expansion": 0.65, "turboexpander": 0.55}[technology],
            propane_kg_h=feed.propane_kg_h * {"mechanical_refrigeration": 0.34, "jt_expansion": 0.24, "turboexpander": 0.16}[technology],
            carbon_dioxide_kg_h=feed.carbon_dioxide_kg_h * 0.96,
            butane_plus_kg_h=feed.butane_plus_kg_h * {"mechanical_refrigeration": 0.12, "jt_expansion": 0.08, "turboexpander": 0.04}[technology],
        )
        vent = StreamComponentResult(methane_kg_h=methane_to_vent, carbon_dioxide_kg_h=feed.carbon_dioxide_kg_h * 0.01)
        ngl = StreamComponentResult(
            methane_kg_h=methane_to_ngl,
            ethane_kg_h=feed.ethane_kg_h - sales.ethane_kg_h,
            propane_kg_h=feed.propane_kg_h - sales.propane_kg_h,
            carbon_dioxide_kg_h=feed.carbon_dioxide_kg_h - sales.carbon_dioxide_kg_h - vent.carbon_dioxide_kg_h,
            butane_plus_kg_h=feed.butane_plus_kg_h - sales.butane_plus_kg_h,
        )
        return DWSIMScenarioResult(
            scenario_id=scenario_id,
            technology=technology,
            dwsim_file=self.file_path,
            converged=True,
            feed_kg_h=feed_kg_h,
            sales_gas_kg_h=p["sales"] * scale,
            ngl_kg_h=p["ngl"] * scale,
            vent_kg_h=p["vent"] * scale,
            feed_components=feed,
            sales_gas_components=sales,
            ngl_components=ngl,
            vent_components=vent,
            compressor_power_kw=p["comp"] * scale,
            refrigeration_power_kw=p["ref"] * scale,
            recompressor_power_kw=p["rec"] * scale,
            expander_power_kw=p["exp"] * scale,
            auxiliary_power_kw=20.0 * scale,
            heat_exchanger_duty_kw=-900.0 * scale,
            chiller_duty_kw=-700.0 * scale if technology == "mechanical_refrigeration" else 0.0,
            sales_gas_pressure_bar=65.0,
            sales_gas_temperature_c=40.0,
            hydrocarbon_dew_point_c=p["dew"],
            warnings=["Synthetic mock DWSIM result; not a real process simulation."],
            execution_seconds=0.1,
        )

    def save_simulation_copy(self, output_path: str) -> None:
        return None

    def close(self) -> None:
        return None
