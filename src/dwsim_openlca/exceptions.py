class ProjectError(Exception):
    """Base exception for concise user-facing errors."""


class DWSIMNotFoundError(ProjectError):
    pass


class DWSIMAutomationError(ProjectError):
    pass


class DWSIMConvergenceError(ProjectError):
    pass


class DWSIMObjectNotFoundError(ProjectError):
    pass


class OpenLCAConnectionError(ProjectError):
    pass


class OpenLCAProviderNotFoundError(ProjectError):
    pass


class OpenLCAParameterError(ProjectError):
    pass


class InventoryValidationError(ProjectError):
    pass


class FunctionalUnitError(ProjectError):
    pass

