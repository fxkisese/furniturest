"""
Furniture Intelligence Engine - AI Service Entry Point
FastAPI application that exposes the AI pipeline via HTTP and Kafka.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from inference.router import router as inference_router
from inference.kafka_consumer import start_kafka_consumer
from inference.model_registry import ModelRegistry
from config import settings

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle handler."""
    logger.info("🚀 AI Service starting up...", env=settings.ENVIRONMENT)

    # Load all models into memory on startup
    logger.info("Loading models into registry...")
    await ModelRegistry.load_all()
    logger.info("✅ Models loaded", models=ModelRegistry.loaded_models())

    # Start Kafka consumer in background
    logger.info("Starting Kafka consumer...")
    consumer_task = await start_kafka_consumer()
    logger.info("✅ Kafka consumer listening", topics=["image.validated", "image.enhanced"])

    yield  # Application is running

    # Graceful shutdown
    logger.info("Shutting down AI Service...")
    consumer_task.cancel()
    await ModelRegistry.unload_all()
    logger.info("✅ AI Service shut down cleanly")


app = FastAPI(
    title="Furniture Intelligence Engine — AI Service",
    description="Vision analysis, attribute extraction, and description generation pipeline",
    version="3.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.BACKEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inference_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "models_loaded": ModelRegistry.loaded_models(),
        "environment": settings.ENVIRONMENT,
    }
