"""
CLIP Encoder — Visual Embedding & Zero-Shot Classification
Uses OpenCLIP for furniture category and style classification.
"""
from typing import List, Tuple, Optional
import numpy as np
import open_clip
import torch
from PIL import Image
import structlog

from models.schemas import ClassificationResult, StylePrediction
from config import settings

logger = structlog.get_logger(__name__)

CATEGORIES = [
    "Sofa", "Chair", "Table", "Bed", "Storage", "Desk",
    "Shelf", "Wardrobe", "Cabinet", "Lighting",
    "Outdoor Furniture", "Office Furniture", "Mattress", "Rug", "Mirror",
]

STYLES = [
    "Scandinavian / Nordic", "Mid-Century Modern", "Industrial",
    "Bohemian / Boho", "Coastal / Hamptons", "Rustic / Farmhouse",
    "Contemporary / Modern", "Traditional / Classic", "Art Deco",
    "Minimalist", "Japandi", "Hollywood Glam", "French Provincial",
    "Eclectic", "Transitional",
]

CATEGORY_THRESHOLD = 0.65   # Below this → VLM fallback
STYLE_AMBIGUITY_MARGIN = 0.05  # If top-2 scores within this range → requires_review


class CLIPEncoder:
    """
    CLIP-based encoder for:
    1. Zero-shot category classification
    2. Zero-shot style classification
    3. Dense visual embedding for Vector DB storage
    """
    _model = None
    _preprocess = None
    _tokenizer = None
    _device: str = "cpu"

    def __init__(self):
        if CLIPEncoder._model is None:
            logger.info("Loading CLIP model", name=settings.CLIP_MODEL_NAME)
            CLIPEncoder._device = "cuda" if (settings.ENABLE_GPU and torch.cuda.is_available()) else "cpu"
            CLIPEncoder._model, _, CLIPEncoder._preprocess = open_clip.create_model_and_transforms(
                settings.CLIP_MODEL_NAME, pretrained="laion2b_s32b_b82k"
            )
            CLIPEncoder._tokenizer = open_clip.get_tokenizer(settings.CLIP_MODEL_NAME)
            CLIPEncoder._model.to(CLIPEncoder._device).eval()
            logger.info("CLIP model loaded", device=CLIPEncoder._device)

    async def classify(self, image_path: str) -> ClassificationResult:
        """
        Zero-shot classification for category and style.
        Returns top category and top 3 styles with confidence scores.
        """
        image   = self._load_image(image_path)
        img_emb = self._encode_image(image)

        # ── Category Classification ────────────────────────────────────────
        cat_prompts = [f"a photo of {cat.lower()} furniture" for cat in CATEGORIES]
        cat_scores  = self._compute_similarities(img_emb, cat_prompts)
        cat_idx     = int(np.argmax(cat_scores))
        cat_score   = float(cat_scores[cat_idx])
        cat_alts    = self._top_k(cat_scores, CATEGORIES, k=3)

        # ── Style Classification ───────────────────────────────────────────
        style_prompts = [f"a photo of {s.lower()} style furniture" for s in STYLES]
        style_scores  = self._compute_similarities(img_emb, style_prompts)
        style_idx     = int(np.argmax(style_scores))
        style_score   = float(style_scores[style_idx])
        style_alts    = self._top_k(style_scores, STYLES, k=3)

        # Ambiguity check
        style_ambiguous = (style_scores[style_idx] - sorted(style_scores)[-2]) < STYLE_AMBIGUITY_MARGIN

        logger.info("CLIP classification complete",
                    category=CATEGORIES[cat_idx], cat_score=cat_score,
                    style=STYLES[style_idx], style_score=style_score)

        return ClassificationResult(
            category=CATEGORIES[cat_idx],
            category_confidence=cat_score,
            category_alternatives=cat_alts,
            category_requires_review=cat_score < CATEGORY_THRESHOLD,
            style=STYLES[style_idx],
            style_confidence=style_score,
            style_alternatives=style_alts,
            style_requires_review=style_ambiguous,
        )

    async def encode(self, image_path: str) -> List[float]:
        """
        Generate a 512-dimensional visual embedding for Vector DB storage.
        """
        image   = self._load_image(image_path)
        img_emb = self._encode_image(image)
        return img_emb.tolist()

    def _load_image(self, image_path: str) -> torch.Tensor:
        image = Image.open(image_path).convert("RGB")
        return CLIPEncoder._preprocess(image).unsqueeze(0).to(CLIPEncoder._device)

    def _encode_image(self, image_tensor: torch.Tensor) -> np.ndarray:
        with torch.no_grad():
            emb = CLIPEncoder._model.encode_image(image_tensor)
            emb = emb / emb.norm(dim=-1, keepdim=True)   # L2 normalise
        return emb.cpu().numpy()[0]

    def _compute_similarities(self, img_emb: np.ndarray, text_prompts: List[str]) -> np.ndarray:
        tokens   = CLIPEncoder._tokenizer(text_prompts).to(CLIPEncoder._device)
        with torch.no_grad():
            txt_emb = CLIPEncoder._model.encode_text(tokens)
            txt_emb = txt_emb / txt_emb.norm(dim=-1, keepdim=True)
        sims = (img_emb @ txt_emb.cpu().numpy().T)
        # Softmax to convert to probabilities
        exp  = np.exp(sims - sims.max())
        return exp / exp.sum()

    def _top_k(self, scores: np.ndarray, labels: List[str], k: int) -> List[dict]:
        idxs = np.argsort(scores)[::-1][:k]
        return [{"value": labels[i], "score": float(scores[i])} for i in idxs]
