"""
AI Pipeline Orchestrator
Coordinates all analysis stages for a single image in the correct order.
"""
import asyncio
import time
import uuid
from typing import Optional
import structlog

from vision.detector import FurnitureDetector
from vision.enhancer import ImageEnhancer
from vision.quality_checker import BackgroundQualityChecker
from llm.attribute_extractor import AttributeExtractor
from llm.description_generator import DescriptionGenerator
from llm.seo_generator import SEOGenerator
from llm.duplicate_detector import DuplicateDetector
from llm.price_estimator import PriceEstimator
from embeddings.clip_encoder import CLIPEncoder
from embeddings.vector_store import VectorStore
from models.schemas import (
    AnalysisInput, FurnitureAnalysisResult, AnalysisStatus
)
from config import settings

logger = structlog.get_logger(__name__)


class PipelineOrchestrator:
    """
    Coordinates the full AI analysis pipeline for one furniture image.
    All stages run sequentially except Description and Duplicate Detection
    which run in parallel (fan-out pattern).
    """

    def __init__(self):
        self.detector       = FurnitureDetector()
        self.enhancer       = ImageEnhancer()
        self.quality        = BackgroundQualityChecker()
        self.extractor      = AttributeExtractor()
        self.describer      = DescriptionGenerator()
        self.seo_gen        = SEOGenerator()
        self.duplicate_det  = DuplicateDetector()
        self.price_est      = PriceEstimator()
        self.clip           = CLIPEncoder()
        self.vector_store   = VectorStore()

    async def run(self, input_data: AnalysisInput) -> FurnitureAnalysisResult:
        """
        Execute the complete pipeline for one image.

        Pipeline:
          1. Quality Check
          2. Enhancement
          3. Furniture Detection (YOLO + SAM)
          4. CLIP Classification (category, style)
          5. Attribute Extraction (VLM)
          6. [PARALLEL] Description Generation + Duplicate Detection
          7. SEO Generation
          8. Price Estimation
          9. Embedding Storage (Vector DB)
        """
        analysis_id = str(uuid.uuid4())
        start_time  = time.time()
        log         = logger.bind(analysis_id=analysis_id, image_id=input_data.image_id)

        log.info("Pipeline started")

        try:
            # ── Stage 1: Background Quality Check ─────────────────────────────
            log.info("Stage 1: Background quality check")
            quality_result = await self.quality.check(input_data.image_path)

            # ── Stage 2: Image Enhancement ────────────────────────────────────
            log.info("Stage 2: Image enhancement")
            enhanced_path = await self.enhancer.enhance(
                input_data.image_path,
                quality_result=quality_result,
            )

            # ── Stage 3: Furniture Detection ──────────────────────────────────
            log.info("Stage 3: Furniture detection (YOLOv8 + SAM)")
            detection_result = await self.detector.detect(enhanced_path)

            if not detection_result.items:
                log.warning("No furniture detected — pipeline aborted")
                return FurnitureAnalysisResult(
                    analysis_id=analysis_id,
                    product_image_id=input_data.image_id,
                    status=AnalysisStatus.FAILED,
                    error_message="No furniture detected in image",
                    processing_time_ms=int((time.time() - start_time) * 1000),
                )

            # Work on the primary detected item
            primary_item = detection_result.items[0]
            crop_path    = primary_item.cropped_image_path

            # ── Stage 4: CLIP Classification ──────────────────────────────────
            log.info("Stage 4: CLIP classification")
            classification = await self.clip.classify(crop_path)
            embedding      = await self.clip.encode(crop_path)

            # ── Stage 5: Attribute Extraction ─────────────────────────────────
            log.info("Stage 5: Attribute extraction (VLM)")
            attributes = await self.extractor.extract(
                image_path=crop_path,
                category=classification.category,
                subcategory=classification.subcategory,
            )

            # ── Stage 6: Parallel fan-out ─────────────────────────────────────
            log.info("Stage 6: Parallel — description generation + duplicate detection")
            description_task  = self.describer.generate(attributes=attributes, classification=classification)
            duplicate_task    = self.duplicate_det.check(embedding=embedding, attributes=attributes)

            description, duplicate_result = await asyncio.gather(
                description_task, duplicate_task
            )

            # ── Stage 7: SEO Generation ───────────────────────────────────────
            log.info("Stage 7: SEO generation")
            seo = await self.seo_gen.generate(
                product_name=description.generated_name,
                attributes=attributes,
                classification=classification,
            )

            # ── Stage 8: Price Estimation ─────────────────────────────────────
            log.info("Stage 8: Price estimation")
            price = await self.price_est.estimate(
                category=classification.category,
                subcategory=classification.subcategory,
                attributes=attributes,
            )

            # ── Stage 9: Store embedding in Vector DB ─────────────────────────
            log.info("Stage 9: Storing embedding in vector DB")
            await self.vector_store.upsert(
                product_id=input_data.product_id,
                embedding=embedding,
                metadata={
                    "category": classification.category,
                    "style": classification.style,
                    "colour_family": attributes.colour.dominant.family if attributes.colour else None,
                },
            )

            processing_time_ms = int((time.time() - start_time) * 1000)
            log.info("Pipeline completed", processing_time_ms=processing_time_ms)

            return FurnitureAnalysisResult(
                analysis_id=analysis_id,
                product_image_id=input_data.image_id,
                status=AnalysisStatus.COMPLETED,
                processing_time_ms=processing_time_ms,
                quality_flags=quality_result.flags,
                detection=detection_result,
                classification=classification,
                attributes=attributes,
                description=description,
                seo=seo,
                price=price,
                duplicate=duplicate_result,
                embedding_stored=True,
            )

        except Exception as exc:
            processing_time_ms = int((time.time() - start_time) * 1000)
            log.error("Pipeline failed", error=str(exc), processing_time_ms=processing_time_ms)
            return FurnitureAnalysisResult(
                analysis_id=analysis_id,
                product_image_id=input_data.image_id,
                status=AnalysisStatus.FAILED,
                error_message=str(exc),
                processing_time_ms=processing_time_ms,
            )
