from __future__ import annotations

import importlib
import socket
from dataclasses import dataclass
from typing import Any

from dwsim_openlca.exceptions import OpenLCAConnectionError, OpenLCAParameterError, OpenLCAProviderNotFoundError
from dwsim_openlca.processing.schema import NormalizedInventory


@dataclass(slots=True)
class OpenLCAConnectionInfo:
    host: str
    port: int
    package_available: bool
    socket_available: bool
    package_name: str | None = None
    error: str | None = None


def test_openlca_connection(host: str = "localhost", port: int = 8000, timeout_s: float = 2.0) -> OpenLCAConnectionInfo:
    package_name = None
    package_available = False
    for candidate in ("olca_ipc", "olca"):
        try:
            importlib.import_module(candidate)
            package_name = candidate
            package_available = True
            break
        except ImportError:
            continue

    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return OpenLCAConnectionInfo(host, port, package_available, True, package_name)
    except OSError as exc:
        return OpenLCAConnectionInfo(host, port, package_available, False, package_name, str(exc))


class OpenLCAAdapter:
    def __init__(self, host: str = "localhost", port: int = 8000) -> None:
        self.host = host
        self.port = port
        self.client: Any | None = None

    def connect(self) -> None:
        info = test_openlca_connection(self.host, self.port)
        if not info.socket_available:
            raise OpenLCAConnectionError(
                f"Could not connect to openLCA IPC at {self.host}:{self.port}. "
                "Check that openLCA is running, the database is open, and the IPC server port matches config/openlca.yaml."
            )
        try:
            olca = importlib.import_module("olca_ipc")
            self.client = olca.Client(self.port)
        except ImportError:
            try:
                olca = importlib.import_module("olca")
                self.client = olca.Client(self.port)
            except Exception as exc:  # pragma: no cover - depends on local package version
                raise OpenLCAConnectionError(f"openLCA IPC package is unavailable or incompatible: {exc}") from exc

    def test_connection(self) -> OpenLCAConnectionInfo:
        return test_openlca_connection(self.host, self.port)

    def _ensure_client(self) -> Any:
        if self.client is None:
            self.connect()
        return self.client

    def find_required_ref(self, model_type: Any, name: str, object_label: str) -> Any:
        client = self._ensure_client()
        ref = client.find(model_type, name)
        if ref is None:
            raise OpenLCAProviderNotFoundError(
                f"openLCA {object_label} was not found by exact name: {name}. "
                "Check config/openlca.yaml against the openLCA database currently open on the IPC server."
            )
        return ref

    def calculate_product_system_impacts(
        self,
        product_system_name: str,
        foreground_process_name: str,
        lcia_method_name: str,
        amount: float,
        parameters: dict[str, float],
    ) -> dict[str, float | None]:
        try:
            import olca_schema as o
        except ImportError as exc:
            raise OpenLCAConnectionError(f"olca_schema is not installed: {exc}") from exc

        client = self._ensure_client()
        product_system = self.find_required_ref(o.ProductSystem, product_system_name, "product system")
        foreground_process = self.find_required_ref(o.Process, foreground_process_name, "foreground process")
        method = self.find_required_ref(o.ImpactMethod, lcia_method_name, "LCIA method")
        parameter_redefs = [
            o.ParameterRedef(name=name, value=float(value), context=foreground_process)
            for name, value in sorted(parameters.items())
        ]
        setup = o.CalculationSetup(
            target=product_system,
            impact_method=method,
            amount=float(amount),
            parameters=parameter_redefs,
        )
        result = client.calculate(setup)
        try:
            result.wait_until_ready()
            totals = result.get_total_impacts()
            raw = {impact.impact_category.name: float(impact.amount) for impact in totals}
            return _select_key_impacts(raw)
        finally:
            result.dispose()


class MockOpenLCAAdapter:
    """Deterministic screening model for tests and report generation."""

    def calculate_impacts(self, inventory: NormalizedInventory) -> dict[str, float]:
        methane_gwp100 = 27.2
        electricity_factor = 0.55
        raw_gas_factor = 0.18
        ngl_credit_factor = 0.08
        climate = (
            inventory.electricity_kwh_per_fu * electricity_factor
            + inventory.raw_gas_input_kg_per_fu * raw_gas_factor
            + inventory.methane_vent_kg_per_fu * methane_gwp100
            + inventory.co2_vent_kg_per_fu
            - inventory.ngl_output_kg_per_fu * ngl_credit_factor
        )
        return {
            "climate_change_kg_co2eq_per_fu": max(climate, 0.0),
            "fossil_resource_indicator": inventory.electricity_kwh_per_fu * 1.9 + inventory.raw_gas_input_kg_per_fu * 0.5,
            "acidification_indicator": inventory.electricity_kwh_per_fu * 0.002,
            "particulate_matter_indicator": inventory.electricity_kwh_per_fu * 0.0003,
            "water_consumption_indicator": inventory.cooling_water_kg_per_fu,
            "human_toxicity_indicator": inventory.electricity_kwh_per_fu * 0.01,
            "freshwater_ecotoxicity_indicator": inventory.cooling_water_kg_per_fu * 0.001,
        }


def _select_key_impacts(raw_impacts: dict[str, float]) -> dict[str, float | None]:
    def pick(*keywords: str) -> float | None:
        lowered = [(name.lower(), value) for name, value in raw_impacts.items()]
        for name, value in lowered:
            if all(keyword in name for keyword in keywords):
                return value
        for name, value in lowered:
            if any(keyword in name for keyword in keywords):
                return value
        return None

    return {
        "climate_change_kg_co2eq_per_fu": pick("climate", "change") or pick("global", "warming"),
        "fossil_resource_indicator": pick("fossil"),
        "acidification_indicator": pick("acidification"),
        "particulate_matter_indicator": pick("particulate") or pick("pm"),
        "water_consumption_indicator": pick("water"),
        "human_toxicity_indicator": pick("human", "toxicity"),
        "freshwater_ecotoxicity_indicator": pick("freshwater", "ecotoxicity") or pick("ecotoxicity"),
    }
