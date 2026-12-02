"""任务诊断的公开纯函数与契约。"""

from .catalog import ReasonDefinition, get_reason, label_catalog
from .contracts import (
    CATALOG_VERSION,
    SCHEMA_VERSION,
    ActionFact,
    CauseRef,
    DiagnosticValidationError,
    EvidenceRef,
    Issue,
    Location,
    TaskDiagnostic,
    serialize_observation,
    validate_observation,
)

from .normalize import normalize_diagnostic
from .presentation import diagnostic_error_info, project_diagnostic

__all__ = [
    "CATALOG_VERSION", "SCHEMA_VERSION", "ActionFact", "CauseRef", "DiagnosticValidationError",
    "EvidenceRef", "Issue", "Location", "ReasonDefinition", "TaskDiagnostic", "get_reason",
    "diagnostic_error_info", "label_catalog", "normalize_diagnostic", "project_diagnostic",
    "serialize_observation", "validate_observation",
]
