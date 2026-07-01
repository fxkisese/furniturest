# Furniture Intelligence — Datasets

This directory stores all training data, validation sets, and label files for the AI pipeline.

## Directory Structure

```
datasets/
├── raw/                     # Original unprocessed images (never modified)
│   ├── sofas/
│   ├── chairs/
│   ├── tables/
│   ├── beds/
│   └── storage/
├── processed/               # Preprocessed, enhanced images ready for training
│   ├── train/
│   ├── validation/
│   └── test/
├── labels/                  # Annotation files
│   ├── yolo/                # YOLO format: .txt files with bbox annotations
│   ├── classification/      # CSV files with image_path, category, subcategory, style
│   └── attributes/          # JSON files with full attribute bundles
├── exports/                 # Training dataset exports (admin corrections)
│   └── corrections_YYYY_MM_DD.jsonl
└── stats/                   # Dataset statistics and split manifests
    ├── class_distribution.json
    └── split_manifest.json
```

## Label Formats

### YOLO Detection Labels (labels/yolo/)
One `.txt` file per image, same filename as the image:
```
<class_id> <x_center> <y_center> <width> <height>
```
Class IDs: 0=sofa, 1=chair, 2=table, 3=bed, 4=cabinet, 5=wardrobe, 6=shelf, 7=desk

### Classification Labels (labels/classification/train.csv)
```csv
image_path,category,subcategory,style,material,colour_family
processed/train/sofa_001.webp,Sofa,3-Seater Sofa,Mid-Century Modern,Velvet,Green
```

### Attribute Labels (labels/attributes/)
Full JSON matching the FurnitureAnalysisResult schema — produced by admin corrections.

## Data Sources
- Internal product catalog (admin-approved images)
- Admin corrections from the live platform
- Public furniture datasets (ADE20K, IKEA product images)

## Statistics
Update `stats/class_distribution.json` after adding new data by running:
```bash
python scripts/compute_dataset_stats.py
```
