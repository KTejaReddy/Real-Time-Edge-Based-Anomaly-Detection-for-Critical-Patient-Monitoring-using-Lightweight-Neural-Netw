"""EdgeCare IoT Platform - FastAPI entrypoint."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.session import SessionLocal, init_db
from app.ws.routes import router as ws_router

logging.basicConfig(level=logging.INFO if settings.DEBUG else logging.WARNING)
logger = logging.getLogger("edgecare")


def _bootstrap_seed() -> None:
    from app.db.seed import seed_database

    with SessionLocal() as db:
        from app.models.user import User

        if db.query(User).count() == 0:
            logger.info("Empty database detected - seeding demo dataset...")
            seed_database(db)
            logger.info("Seed complete.")


async def _offline_watcher() -> None:
    """Periodically mark stale devices offline (edge watchdog)."""
    from app.services.device_service import DeviceService

    while True:
        try:
            with SessionLocal() as db:
                DeviceService(db).detect_offline(stale_seconds=45)
        except Exception:  # noqa: BLE001
            logger.exception("offline watcher iteration failed")
        await asyncio.sleep(10)


async def _mqtt_bridge() -> None:
    """Optional MQTT bridge: subscribes to device topics and ingests telemetry."""
    if not settings.MQTT_ENABLED:
        return
    try:
        import json

        import paho.mqtt.client as mqtt

        from app.services.telemetry_service import TelemetryService

        def on_message(_client, _userdata, msg):
            try:
                payload = json.loads(msg.payload.decode())
                with SessionLocal() as db:
                    TelemetryService(db).ingest(payload)
            except Exception:  # noqa: BLE001
                logger.exception("mqtt message handling failed: %s", msg.topic)

        client = mqtt.Client()
        client.on_message = on_message
        client.connect(settings.MQTT_BROKER.replace("mqtt://", "").split("/")[0], 1883)
        client.subscribe("edgecare/devices/+/vitals")
        client.loop_forever()
    except Exception:  # noqa: BLE001
        logger.warning("MQTT bridge disabled (broker unavailable): %s", settings.MQTT_BROKER)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _bootstrap_seed()
    tasks = [asyncio.create_task(_offline_watcher()), asyncio.create_task(_mqtt_bridge())]
    logger.info("%s started (env=%s)", settings.APP_NAME, settings.APP_ENV)
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Real-Time Edge-Based Anomaly Detection for Critical Patient Monitoring "
    "using Lightweight Neural Networks - Enterprise IoT platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(ws_router)


@app.get("/", include_in_schema=False)
async def root():
    return {"service": settings.APP_NAME, "status": "ok", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["system"])
async def health():
    return {"status": "healthy", "app": settings.APP_NAME, "env": settings.APP_ENV}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
