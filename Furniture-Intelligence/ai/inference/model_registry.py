"""
Model Registry — Centralized model lifecycle management
Pre-loads all AI models into memory at startup to avoid cold-start latency per request.
"""
from typing import Dict, Any, List
import structlog

logger = structlog.get_logger(__name__)


class ModelRegistry:
    """
    Singleton registry that pre-loads and caches all model instances.
    Models are loaded once at startup and reused across all requests.
    """
    _registry: Dict[str, Any] = {}

    @classmethod
    async def load_all(cls) -> None:
        """Load all models into the registry."""
        from vision.detector import FurnitureDetector
        from embeddings.clip_encoder import CLIPEncoder

        logger.info("Loading YOLOv8 furniture detection model...")
        cls._registry["yolo"]  = FurnitureDetector()

        logger.info("Loading CLIP visual encoder...")
        cls._registry["clip"]  = CLIPEncoder()

        logger.info("All models loaded successfully")

    @classmethod
    def get(cls, model_name: str) -> Any:
        """Retrieve a model instance from the registry."""
        if model_name not in cls._registry:
            raise KeyError(f"Model '{model_name}' not found in registry. Has load_all() been called?")
        return cls._registry[model_name]

    @classmethod
    def loaded_models(cls) -> List[str]:
        """Return list of currently loaded model names."""
        return list(cls._registry.keys())

    @classmethod
    async def unload_all(cls) -> None:
        """Clear all models from memory (called on shutdown)."""
        cls._registry.clear()
        logger.info("All models unloaded from registry")
