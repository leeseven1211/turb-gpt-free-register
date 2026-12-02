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

__all__ = [
    "CATALOG_VERSION", "SCHEMA_VERSION", "ActionFact", "CauseRef", "DiagnosticValidationError",
    "EvidenceRef", "Issue", "Location", "ReasonDefinition", "TaskDiagnostic", "get_reason",
    "label_catalog", "serialize_observation", "validate_observation",
]
