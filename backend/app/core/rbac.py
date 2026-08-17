"""Role-Based Access Control: roles, permission matrix, helpers."""
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"
    RESEARCHER = "researcher"
    PATIENT = "patient"
    BIOENG = "biomedical_engineer"


ROLE_LABELS = {
    Role.ADMIN: "Administrator",
    Role.DOCTOR: "Physician",
    Role.NURSE: "Registered Nurse",
    Role.RESEARCHER: "ML Researcher",
    Role.PATIENT: "Patient",
    Role.BIOENG: "Biomedical Engineer",
}

# Permission matrix: module -> set of roles allowed
PERMISSIONS: dict[str, set[Role]] = {
    "dashboard.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.RESEARCHER, Role.BIOENG, Role.PATIENT},
    "patients.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.RESEARCHER, Role.BIOENG},
    "patients.manage": {Role.ADMIN, Role.DOCTOR, Role.NURSE},
    "patients.update": {Role.ADMIN, Role.DOCTOR, Role.NURSE},
    "monitoring.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.BIOENG},
    "alerts.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.BIOENG},
    "alerts.manage": {Role.ADMIN, Role.DOCTOR, Role.NURSE},
    "alerts.escalate": {Role.ADMIN, Role.DOCTOR},
    "devices.view": {Role.ADMIN, Role.BIOENG, Role.DOCTOR, Role.NURSE},
    "devices.manage": {Role.ADMIN, Role.BIOENG},
    "edge.view": {Role.ADMIN, Role.BIOENG, Role.RESEARCHER, Role.DOCTOR},
    "edge.manage": {Role.ADMIN, Role.BIOENG},
    "models.view": {Role.ADMIN, Role.RESEARCHER, Role.BIOENG},
    "models.manage": {Role.ADMIN, Role.RESEARCHER},
    "models.deploy": {Role.ADMIN, Role.BIOENG},
    "training.manage": {Role.ADMIN, Role.RESEARCHER},
    "research.view": {Role.ADMIN, Role.RESEARCHER, Role.DOCTOR},
    "research.manage": {Role.ADMIN, Role.RESEARCHER},
    "simulation.manage": {Role.ADMIN, Role.RESEARCHER, Role.BIOENG},
    "integrations.manage": {Role.ADMIN},
    "audit.view": {Role.ADMIN},
    "users.manage": {Role.ADMIN},
    "reports.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.RESEARCHER, Role.BIOENG},
    "reports.manage": {Role.ADMIN, Role.DOCTOR, Role.RESEARCHER},
    "analytics.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.RESEARCHER, Role.BIOENG},
    "digitaltwin.view": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.RESEARCHER, Role.BIOENG},
    "settings.manage": {Role.ADMIN},
    "notifications.manage": {Role.ADMIN, Role.DOCTOR, Role.NURSE, Role.BIOENG, Role.RESEARCHER},
}


def _coerce(role: str | Role) -> Role | None:
    if isinstance(role, Role):
        return role
    try:
        return Role(role)
    except ValueError:
        return None


def role_has_permission(role: str | Role, permission: str) -> bool:
    r = _coerce(role)
    if r is None:
        return False
    return r in PERMISSIONS.get(permission, set())


def permissions_for_role(role: str | Role) -> list[str]:
    r = role if isinstance(role, Role) else Role(role)
    return [p for p, roles in PERMISSIONS.items() if r in roles]


def can(role: str | Role, permission: str) -> bool:
    return role_has_permission(role, permission)
