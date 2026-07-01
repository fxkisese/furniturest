"""
Attribute Extractor — Vision Language Model (Gemini 1.5 Pro)
Extracts all structured furniture attributes from a cropped image in a single VLM call.
"""
import json
import re
from typing import Optional
import google.generativeai as genai
import structlog

from models.schemas import AttributeBundle, ConfidenceBlock, DetectionMethod
from prompts.attribute_prompt import build_attribute_prompt
from config import settings

logger = structlog.get_logger(__name__)

genai.configure(api_key=settings.GEMINI_API_KEY)


class AttributeExtractor:
    """
    Uses Gemini 1.5 Pro to extract all furniture attributes in a single API call.
    Batching all attributes into one call reduces cost by ~80% vs. per-attribute calls.
    """

    MODEL_NAME = "gemini-1.5-pro"

    def __init__(self):
        self.model = genai.GenerativeModel(self.MODEL_NAME)

    async def extract(
        self,
        image_path: str,
        category: str,
        subcategory: Optional[str] = None,
    ) -> AttributeBundle:
        """
        Extract all attributes for a furniture image.

        Args:
            image_path:   Path to the cropped, enhanced image.
            category:     Detected category (e.g. 'Sofa') — used for conditional prompt.
            subcategory:  Detected subcategory — further narrows the attribute list.

        Returns:
            AttributeBundle with all detected attributes and their confidence scores.
        """
        log = logger.bind(category=category, subcategory=subcategory)
        log.info("Extracting attributes via VLM")

        # Load image bytes for Gemini Vision
        with open(image_path, "rb") as f:
            image_bytes = f.read()

        # Build the category-conditional prompt
        prompt = build_attribute_prompt(category=category, subcategory=subcategory)

        try:
            response = await self.model.generate_content_async([
                {"mime_type": "image/webp", "data": image_bytes},
                prompt,
            ])

            raw_text = response.text
            log.debug("VLM raw response received", length=len(raw_text))

            # Extract JSON block from response
            attributes = self._parse_response(raw_text, category)
            log.info("Attributes extracted successfully",
                     overall_confidence=attributes.overall_confidence)
            return attributes

        except Exception as exc:
            log.error("VLM extraction failed", error=str(exc))
            # Return fallback attributes based on category heuristics
            return self._fallback_attributes(category)

    def _parse_response(self, raw_text: str, category: str) -> AttributeBundle:
        """Parse and validate the VLM JSON response into an AttributeBundle."""
        # Extract JSON block (model sometimes wraps in markdown code blocks)
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON object found in VLM response")

        data = json.loads(json_match.group())

        # Validate and build the AttributeBundle using Pydantic
        return AttributeBundle.model_validate(data)

    def _fallback_attributes(self, category: str) -> AttributeBundle:
        """
        Category-level heuristic fallback when VLM fails.
        Returns the most common attributes for the given category
        with is_fallback=True on all confidence blocks.
        """
        CATEGORY_DEFAULTS = {
            "Sofa":    {"primary_material": "Upholstered", "indoor_outdoor": "Indoor", "use_case": "Home"},
            "Chair":   {"primary_material": "Fabric",      "indoor_outdoor": "Indoor", "use_case": "Home"},
            "Table":   {"primary_material": "Solid Wood",  "indoor_outdoor": "Indoor", "use_case": "Home"},
            "Bed":     {"primary_material": "Solid Wood",  "indoor_outdoor": "Indoor", "use_case": "Home"},
            "Storage": {"primary_material": "MDF",         "indoor_outdoor": "Indoor", "use_case": "Home"},
        }
        defaults = CATEGORY_DEFAULTS.get(category, {})
        fallback_confidence = ConfidenceBlock(
            score=0.30,
            method=DetectionMethod.FALLBACK_DEFAULT,
            is_fallback=True,
            requires_review=True,
        )
        logger.warning("Using fallback attributes", category=category, defaults=defaults)
        return AttributeBundle.create_fallback(defaults=defaults, confidence=fallback_confidence)
