import os
import socket
from contextlib import asynccontextmanager
from random import random

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from redis.asyncio import Redis

from app.config import ENVIRONMENT, settings
from app.database import init_db, test_connection
from app.request_logging import RequestLoggingMiddleware
from app.routers import auth, home, users, vehicles, web


@asynccontextmanager
async def lifespan(_app: FastAPI):
    redis_client = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )

    app.state.redis = redis_client

    try:
        await redis_client.ping()
        await test_connection()
        await init_db()
        yield
    finally:
        await redis_client.aclose()


app = FastAPI(
    version=os.getenv("APP_VERSION", "dev"),
    lifespan=lifespan,
    debug=settings.debug,
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(home.router)
app.include_router(vehicles.router)
app.include_router(web.router)

app.add_middleware(RequestLoggingMiddleware)
Instrumentator().instrument(app).expose(app)


@app.get("/version")
async def get_version() -> dict[str, str]:
    return {"service": "fleet-management", "version": app.version}


if ENVIRONMENT == "sandbox":

    @app.get("/observability/error")
    async def get_observability_error() -> None:
        raise HTTPException(status_code=500, detail="Observability test error")


@app.get("/instance")
async def get_instance():
    if ENVIRONMENT == "sandbox" and random() < settings.fail_rate:
        raise HTTPException(status_code=500, detail="Simulated release failure")

    return {
        "service": "fleet-management",
        "hostname": socket.gethostname(),
    }


@app.get("/instance/slow")
async def get_instance_slow():
    import asyncio

    await asyncio.sleep(3)

    return {
        "service": "fleet-management",
        "hostname": socket.gethostname(),
    }


@app.exception_handler(500)
async def internal_server_error_handler(
    _request: Request,
    _exc: Exception,
):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
