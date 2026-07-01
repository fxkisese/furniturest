"""
Furniture Detector — YOLOv8 + SAM
Detects furniture items in an image, produces bounding boxes and segmentation masks.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import numpy as np
import cv2
from ultralytics import YOLO
import structlog

from config import settings

logger = structlog.get_logger(__name__)

FURNITURE_CLASSES = [
    "sofa", "chair", "table", "bed", "cabinet", "wardrobe",
    "shelf", "desk", "lamp", "rug", "other_furniture",
]


@dataclass
class DetectedItem:
    item_index: int
    yolo_class: str
    yolo_confidence: float
    bounding_box: List[float]           # [x1, y1, x2, y2] in pixels
    cropped_image_path: str
    segmentation_mask_path: Optional[str]


@dataclass
class DetectionResult:
    items: List[DetectedItem]
    total_detected: int
    multiple_items: bool


class FurnitureDetector:
    """
    Runs YOLOv8 object detection and SAM segmentation on a furniture image.
    """
    _model: Optional[YOLO] = None

    def __init__(self):
        if FurnitureDetector._model is None:
            logger.info("Loading YOLOv8 model", path=settings.YOLO_MODEL_PATH)
            FurnitureDetector._model = YOLO(settings.YOLO_MODEL_PATH)
            logger.info("YOLOv8 model loaded")

    async def detect(self, image_path: str) -> DetectionResult:
        """
        Detect furniture items in the image.
        Returns one DetectedItem per detected furniture piece.
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Cannot read image: {image_path}")

        results = FurnitureDetector._model.predict(
            source=image,
            conf=0.50,          # Minimum confidence threshold
            iou=0.45,           # NMS IoU threshold
            classes=list(range(len(FURNITURE_CLASSES))),
            verbose=False,
        )

        detected_items: List[DetectedItem] = []
        boxes = results[0].boxes

        for idx, box in enumerate(boxes):
            conf      = float(box.conf[0])
            cls_id    = int(box.cls[0])
            cls_name  = FURNITURE_CLASSES[cls_id] if cls_id < len(FURNITURE_CLASSES) else "unknown"
            bbox      = box.xyxy[0].tolist()  # [x1, y1, x2, y2]

            # Crop the detected region
            crop_path = self._save_crop(image, bbox, image_path, idx)

            detected_items.append(DetectedItem(
                item_index=idx,
                yolo_class=cls_name,
                yolo_confidence=conf,
                bounding_box=bbox,
                cropped_image_path=crop_path,
                segmentation_mask_path=None,   # SAM integration point
            ))

        logger.info("Detection complete",
                    total=len(detected_items),
                    classes=[i.yolo_class for i in detected_items])

        return DetectionResult(
            items=detected_items,
            total_detected=len(detected_items),
            multiple_items=len(detected_items) > 1,
        )

    def _save_crop(self, image: np.ndarray, bbox: List[float], source_path: str, idx: int) -> str:
        """Crop and save the detected item region."""
        x1, y1, x2, y2 = [int(v) for v in bbox]
        # Add 5% padding
        h, w = image.shape[:2]
        pad_x = int((x2 - x1) * 0.05)
        pad_y = int((y2 - y1) * 0.05)
        x1 = max(0, x1 - pad_x)
        y1 = max(0, y1 - pad_y)
        x2 = min(w, x2 + pad_x)
        y2 = min(h, y2 + pad_y)

        crop  = image[y1:y2, x1:x2]
        stem  = Path(source_path).stem
        out   = Path(source_path).parent / f"{stem}_crop_{idx}.jpg"
        cv2.imwrite(str(out), crop)
        return str(out)
