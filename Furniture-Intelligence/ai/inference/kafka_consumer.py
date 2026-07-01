"""
Kafka Consumer — AI Pipeline Event Listener
Subscribes to Kafka topics and triggers the AI pipeline for each validated image.
"""
import asyncio
import json
from kafka import KafkaConsumer
import structlog

from inference.pipeline import PipelineOrchestrator
from models.schemas import AnalysisInput
from config import settings

logger = structlog.get_logger(__name__)

TOPICS = [
    "image.enhanced",     # Primary trigger — fires when image has been enhanced
    "ai.reanalyse",       # Admin-triggered re-analysis
]


async def start_kafka_consumer() -> asyncio.Task:
    """Start the Kafka consumer as a background asyncio task."""
    task = asyncio.create_task(_consume())
    logger.info("Kafka consumer task created", topics=TOPICS)
    return task


async def _consume() -> None:
    """Main consumer loop. Processes one message at a time."""
    orchestrator = PipelineOrchestrator()
    consumer     = KafkaConsumer(
        *TOPICS,
        bootstrap_servers=settings.KAFKA_BROKERS,
        group_id=settings.KAFKA_GROUP_ID,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )

    logger.info("Kafka consumer connected", brokers=settings.KAFKA_BROKERS)

    try:
        for message in consumer:
            topic   = message.topic
            payload = message.value
            log     = logger.bind(topic=topic, product_draft_id=payload.get("product_draft_id"))

            log.info("Message received")

            try:
                if topic == "image.enhanced":
                    await _handle_image_enhanced(orchestrator, payload, log)
                elif topic == "ai.reanalyse":
                    await _handle_reanalyse(orchestrator, payload, log)

                consumer.commit()
                log.info("Message processed and committed")

            except Exception as exc:
                log.error("Message processing failed", error=str(exc))
                # Do not commit — message will be reprocessed on next consumer restart
                # After max_retries, send to dead-letter topic

    except asyncio.CancelledError:
        logger.info("Kafka consumer shutting down gracefully")
        consumer.close()


async def _handle_image_enhanced(
    orchestrator: PipelineOrchestrator,
    payload: dict,
    log,
) -> None:
    for image_id in payload.get("image_ids", []):
        input_data = AnalysisInput(
            product_id=payload["product_draft_id"],
            image_id=image_id,
            image_path=f"/tmp/ai_processing/{image_id}.webp",
        )
        result = await orchestrator.run(input_data)
        log.info("Analysis complete",
                 analysis_id=result.analysis_id,
                 status=result.status,
                 confidence=result.overall_confidence if hasattr(result, 'overall_confidence') else None)


async def _handle_reanalyse(
    orchestrator: PipelineOrchestrator,
    payload: dict,
    log,
) -> None:
    input_data = AnalysisInput(
        product_id=payload["product_id"],
        image_id=payload["image_id"],
        image_path=f"/tmp/ai_processing/{payload['image_id']}.webp",
    )
    result = await orchestrator.run(input_data)
    log.info("Re-analysis complete", analysis_id=result.analysis_id, status=result.status)
