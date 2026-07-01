"""
Description Generator — LLM Marketing Copywriter
Generates short description, long description, and key features from extracted attributes.
"""
import structlog
import google.generativeai as genai
from models.schemas import AttributeBundle, ClassificationResult, GeneratedDescription
from config import settings

logger = structlog.get_logger(__name__)
genai.configure(api_key=settings.GEMINI_API_KEY)

TONE_PROFILES = {
    "PREMIUM_LUXURY": "elevated, aspirational, and sophisticated. Use evocative language that conveys quality and craftsmanship.",
    "FRIENDLY_CASUAL": "warm, approachable, and conversational. Make the customer feel excited without being salesy.",
    "TECHNICAL_PRECISE": "factual, detailed, and specification-focused. Prioritise measurements and material accuracy.",
    "MINIMALIST": "clean, concise, and understated. Let the product speak for itself with minimal adjectives.",
}


class DescriptionGenerator:
    """Generates marketing descriptions from structured attribute data."""

    MODEL_NAME = "gemini-1.5-pro"
    TONE_PROFILE = "PREMIUM_LUXURY"

    def __init__(self):
        self.model = genai.GenerativeModel(self.MODEL_NAME)

    async def generate(
        self,
        attributes: AttributeBundle,
        classification: ClassificationResult,
        tone: str = TONE_PROFILE,
    ) -> GeneratedDescription:

        tone_desc = TONE_PROFILES.get(tone, TONE_PROFILES["PREMIUM_LUXURY"])
        attrs_summary = self._summarise_attributes(attributes, classification)

        prompt = f"""You are an expert furniture copywriter. Your tone should be {tone_desc}

Using ONLY the following factual attributes (do NOT invent dimensions or features not listed):

{attrs_summary}

Generate:
1. A product NAME (5–10 words, include colour + subcategory + style)
2. A SHORT DESCRIPTION (1–2 sentences, max 160 characters)
3. A LONG DESCRIPTION (4–5 paragraphs: design story, materials, dimensions & comfort, styling tips, care)
4. KEY FEATURES (6–8 bullet points starting with a relevant emoji)
5. CARE INSTRUCTIONS (2–3 sentences based on primary material)

Return as JSON:
{{
  "product_name": "...",
  "short_description": "...",
  "long_description": "...",
  "key_features": ["...", "..."],
  "care_instructions": "..."
}}

Return ONLY the JSON. No markdown, no prose outside the JSON."""

        try:
            response = await self.model.generate_content_async(prompt)
            import json, re
            match = re.search(r'\{.*\}', response.text, re.DOTALL)
            data  = json.loads(match.group()) if match else {}
            return GeneratedDescription(**data)
        except Exception as exc:
            logger.error("Description generation failed", error=str(exc))
            return GeneratedDescription(
                product_name=f"{classification.subcategory or classification.category}",
                short_description="A beautifully crafted furniture piece.",
                long_description="",
                key_features=[],
                care_instructions=None,
            )

    def _summarise_attributes(self, attrs: AttributeBundle, cls: ClassificationResult) -> str:
        lines = [
            f"Category: {cls.category}",
            f"Subcategory: {cls.subcategory or 'N/A'}",
            f"Style: {cls.style}",
        ]
        if attrs.material:
            lines.append(f"Primary Material: {attrs.material.primary.name}")
            if attrs.material.secondary:
                lines.append(f"Secondary Material: {attrs.material.secondary.name}")
        if attrs.colour:
            lines.append(f"Dominant Colour: {attrs.colour.dominant.name} ({attrs.colour.dominant.hex_code})")
        if attrs.dimensions:
            d = attrs.dimensions
            lines.append(f"Estimated Dimensions: W{d.width}cm × D{d.depth}cm × H{d.height}cm")
        if attrs.finish:
            lines.append(f"Surface Finish: {attrs.finish}")
        if attrs.leg_type:
            lines.append(f"Leg Type: {attrs.leg_type}")
        if attrs.indoor_outdoor:
            lines.append(f"Use Environment: {attrs.indoor_outdoor}")
        return "\n".join(lines)
