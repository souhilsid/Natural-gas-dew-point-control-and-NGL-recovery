from __future__ import annotations

from dwsim_openlca.exceptions import DWSIMAutomationError


def require_verified_dwsim_api() -> None:
    raise DWSIMAutomationError(
        "DWSIM automation is pending verified reflection/examples from the local installation."
    )

