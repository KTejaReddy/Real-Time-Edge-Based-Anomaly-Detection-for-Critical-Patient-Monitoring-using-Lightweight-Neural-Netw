from fastapi import APIRouter

from app.api.v1 import (
    alerts,
    analytics,
    audit,
    auth,
    dashboard,
    devices,
    inference,
    integrations,
    models,
    notifications,
    patients,
    reports,
    research,
    settings,
    simulation,
    users,
    vitals,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(patients.router)
api_router.include_router(vitals.router)
api_router.include_router(devices.router)
api_router.include_router(alerts.router)
api_router.include_router(models.router)
api_router.include_router(inference.router)
api_router.include_router(research.router)
api_router.include_router(integrations.router)
api_router.include_router(audit.router)
api_router.include_router(notifications.router)
api_router.include_router(simulation.router)
api_router.include_router(dashboard.router)
api_router.include_router(analytics.router)
api_router.include_router(reports.router)
api_router.include_router(settings.router)
