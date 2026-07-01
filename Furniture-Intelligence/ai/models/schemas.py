"""
Pydantic Schemas for the AI Pipeline
Single source of truth for all data structures passed between pipeline stages.
"""
from __future__ import annotations
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
import re


# ─── Enums ────────────────────────────────────────────────────────────────────

class AnalysisStatus(str, Enum):
    PENDING    = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED  = "COMPLETED"
    COMPLETED_WITH_FALLBACKS = "COMPLETED_WITH_FALLBACKS"
    FAILED     = "FAILED"

class DetectionMethod(str, Enum):
    VLM_DIRECT           = "VLM_DIRECT"
    CLIP_CLASSIFICATION  = "CLIP_CLASSIFICATION"
    YOLO_DETECTION       = "YOLO_DETECTION"
    DEPTH_ESTIMATION     = "DEPTH_ESTIMATION"
    RULE_BASED           = "RULE_BASED"
    FALLBACK_DEFAULT     = "FALLBACK_DEFAULT"
    ADMIN_OVERRIDE       = "ADMIN_OVERRIDE"

class ConfidenceGrade(str, Enum):
    A = "A"  # >= 0.88
    B = "B"  # 0.75–0.87
    C = "C"  # 0.60–0.74
    F = "F"  # < 0.60

class PipelineAction(str, Enum):
    AUTO_APPROVE = "AUTO_APPROVE"
    ADMIN_REVIEW = "ADMIN_REVIEW"
    REJECT       = "REJECT"


# ─── Reusable Confidence Block ────────────────────────────────────────────────

class ConfidenceBlock(BaseModel):
    score:          float = Field(ge=0.0, le=1.0)
    method:         DetectionMethod
    alternatives:   Optional[List[Dict[str, Any]]] = None
    is_fallback:    bool = False
    requires_review:bool = False
    weight:         Optional[float] = None
    weighted_contribution: Optional[float] = None


# ─── Colour ──────────────────────────────────────────────────────────────────

class ColourInfo(BaseModel):
    name:     str
    family:   str
    hex_code: str

    @field_validator("hex_code")
    @classmethod
    def validate_hex(cls, v: str) -> str:
        if not re.match(r'^#[0-9A-Fa-f]{6}$', v):
            raise ValueError(f"Invalid hex colour: {v}")
        return v.upper()

class AccentColour(ColourInfo):
    pixel_coverage_pct: Optional[float] = Field(default=None, ge=0, le=100)

class ColourBundle(BaseModel):
    dominant: ColourInfo
    accents:  List[AccentColour] = Field(default_factory=list, max_length=4)


# ─── Material ─────────────────────────────────────────────────────────────────

class MaterialInfo(BaseModel):
    name:  str
    score: Optional[float] = Field(default=None, ge=0, le=1)

class MaterialBundle(BaseModel):
    primary:       MaterialInfo
    secondary:     Optional[MaterialInfo] = None
    all_materials: List[MaterialInfo] = Field(default_factory=list)


# ─── Dimensions ──────────────────────────────────────────────────────────────

class DimensionBundle(BaseModel):
    width:        Optional[float] = Field(default=None, ge=1, le=1000)
    height:       Optional[float] = Field(default=None, ge=1, le=500)
    depth:        Optional[float] = Field(default=None, ge=1, le=1000)
    seat_height:  Optional[float] = Field(default=None, ge=1, le=200)
    unit:         str = "cm"
    is_estimated: bool = True


# ─── Attribute Bundle ─────────────────────────────────────────────────────────

class AttributeBundle(BaseModel):
    material:          Optional[MaterialBundle] = None
    colour:            Optional[ColourBundle] = None
    finish:            Optional[str] = None
    leg_type:          Optional[str] = None
    shape:             Optional[str] = None
    indoor_outdoor:    Optional[str] = None
    use_case:          Optional[str] = None
    assembly_required: Optional[str] = None
    drawer_count:      int = 0
    shelf_count:       int = 0
    door_count:        int = 0
    dimensions:        Optional[DimensionBundle] = None
    seating_capacity:  Optional[int] = Field(default=None, ge=1, le=50)
    overall_confidence:Optional[float] = None
    confidence_grade:  Optional[ConfidenceGrade] = None
    pipeline_action:   Optional[PipelineAction] = None

    @classmethod
    def create_fallback(cls, defaults: dict, confidence: ConfidenceBlock) -> "AttributeBundle":
        """Create a minimal fallback bundle from category defaults."""
        return cls(
            material=MaterialBundle(
                primary=MaterialInfo(name=defaults.get("primary_material", "Unknown"))
            ),
            indoor_outdoor=defaults.get("indoor_outdoor", "Indoor"),
            use_case=defaults.get("use_case", "Home"),
            overall_confidence=0.30,
            confidence_grade=ConfidenceGrade.F,
            pipeline_action=PipelineAction.REJECT,
        )


# ─── Classification Result ────────────────────────────────────────────────────

class ClassificationResult(BaseModel):
    category:                   str
    category_confidence:        float
    category_alternatives:      List[Dict] = Field(default_factory=list)
    category_requires_review:   bool = False
    subcategory:                Optional[str] = None
    style:                      Optional[str] = None
    style_confidence:           Optional[float] = None
    style_alternatives:         List[Dict] = Field(default_factory=list)
    style_requires_review:      bool = False
    embedding_vector_id:        Optional[str] = None


# ─── Generated Content ────────────────────────────────────────────────────────

class GeneratedDescription(BaseModel):
    product_name:       str
    short_description:  str
    long_description:   str
    key_features:       List[str] = Field(default_factory=list)
    care_instructions:  Optional[str] = None

class GeneratedSEO(BaseModel):
    title:          str
    description:    str
    focus_keyword:  str
    keywords:       List[str]
    slug:           str
    og_title:       Optional[str] = None
    og_description: Optional[str] = None
    schema_markup:  Optional[Dict] = None

class PriceEstimate(BaseModel):
    estimated_price:        float
    price_range_low:        float
    price_range_high:       float
    market_range_low:       Optional[float] = None
    market_range_high:      Optional[float] = None
    currency:               str = "GBP"
    model_confidence:       float
    price_anomaly:          bool = False

class DuplicateResult(BaseModel):
    result:           str   # EXACT_DUPLICATE | HIGH_CONFIDENCE_DUPLICATE | SIMILAR_PRODUCT | UNIQUE
    candidate_matches:List[Dict] = Field(default_factory=list)


# ─── Pipeline I/O ────────────────────────────────────────────────────────────

class AnalysisInput(BaseModel):
    product_id:  str
    image_id:    str
    image_path:  str

class QualityFlags(BaseModel):
    low_resolution:          bool = False
    multiple_items_detected: bool = False
    lifestyle_image:         bool = False
    watermarked:             bool = False
    partial_occlusion:       bool = False

class FurnitureAnalysisResult(BaseModel):
    analysis_id:        str
    product_image_id:   str
    status:             AnalysisStatus
    processing_time_ms: int
    error_message:      Optional[str] = None
    quality_flags:      Optional[QualityFlags] = None
    classification:     Optional[ClassificationResult] = None
    attributes:         Optional[AttributeBundle] = None
    description:        Optional[GeneratedDescription] = None
    seo:                Optional[GeneratedSEO] = None
    price:              Optional[PriceEstimate] = None
    duplicate:          Optional[DuplicateResult] = None
    embedding_stored:   bool = False
    pipeline_version:   str = "v3.1.0"
