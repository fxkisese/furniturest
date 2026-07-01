# AI Training Pipeline

Manages model fine-tuning, dataset preparation, and experiment tracking for continuous learning.

## Directory Structure

```
ai/training/
├── fine_tune_yolo.py        # Fine-tune YOLOv8 on new furniture detection labels
├── fine_tune_clip.py        # Fine-tune CLIP visual encoder on furniture images
├── train_price_model.py     # Train/retrain XGBoost price estimation model
├── export_corrections.py    # Export admin corrections → training_dataset table
├── evaluate_models.py       # Run evaluation on validation split
└── README.md
```

## Continuous Learning Workflow

```
Admin makes correction
      ↓
admin_corrections table (is_exported_to_training = false)
      ↓
Nightly: export_corrections.py
      ↓
training_dataset table (label_source = 'ADMIN_CORRECTED')
      ↓
Weekly: fine_tune_yolo.py + fine_tune_clip.py
      ↓
evaluate_models.py (must beat baseline on validation split)
      ↓
Model promoted to production → inference/model_registry.py updated
```

## Model Versioning

All trained model files are versioned: `yolov8_furniture_v{MAJOR}.{MINOR}.pt`
Stored in `ai/models/` and tracked in `ai/models/manifest.json`.

## Running Training

```bash
# Export new corrections to training dataset
python training/export_corrections.py --since 2026-06-01

# Fine-tune YOLOv8 (requires GPU)
python training/fine_tune_yolo.py --epochs 50 --batch 16 --data datasets/labels/yolo/

# Evaluate new model
python training/evaluate_models.py --model models/yolov8_furniture_v3.2.pt
```
