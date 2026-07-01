"""
Attribute Extraction Prompts
Builds dynamic, category-conditional prompts for the VLM attribute extraction call.
"""
from typing import Optional

# ─── Category-specific attribute manifests ────────────────────────────────────
ATTRIBUTE_MANIFEST = {
    "Sofa": {
        "required": ["primary_material", "dominant_colour", "surface_finish", "leg_type",
                     "seating_capacity", "indoor_outdoor", "assembly_required"],
        "structural": ["drawer_count", "shelf_count"],  # Always 0 but verified
        "extra": ["cushion_style", "back_type"],        # Category-specific extras
    },
    "Chair": {
        "required": ["primary_material", "dominant_colour", "surface_finish", "leg_type",
                     "has_armrests", "indoor_outdoor", "assembly_required"],
        "structural": ["drawer_count"],
        "extra": ["seat_type", "back_height"],
    },
    "Table": {
        "required": ["primary_material", "dominant_colour", "surface_finish", "leg_type",
                     "shape", "indoor_outdoor", "assembly_required"],
        "structural": ["drawer_count", "shelf_count"],
        "extra": ["extendable", "number_of_legs"],
    },
    "Storage": {
        "required": ["primary_material", "dominant_colour", "surface_finish",
                     "indoor_outdoor", "assembly_required"],
        "structural": ["drawer_count", "shelf_count", "door_count"],
        "extra": ["has_lock", "adjustable_shelves"],
    },
    "Wardrobe": {
        "required": ["primary_material", "dominant_colour", "surface_finish",
                     "indoor_outdoor", "assembly_required"],
        "structural": ["door_count", "shelf_count", "drawer_count"],
        "extra": ["door_type", "has_mirror", "hanging_rail"],
    },
    "Bed": {
        "required": ["primary_material", "dominant_colour", "surface_finish",
                     "indoor_outdoor", "assembly_required"],
        "structural": ["drawer_count"],
        "extra": ["headboard_style", "footboard_present", "storage_bed"],
    },
}

# ─── Allowed values for key attributes ────────────────────────────────────────
ALLOWED_VALUES = {
    "primary_material": [
        "Solid Wood", "Plywood", "MDF", "Particle Board", "Bamboo",
        "Rattan", "Wicker", "Metal", "Steel", "Aluminium", "Iron",
        "Fabric", "Velvet", "Linen", "Cotton", "Polyester",
        "Leather", "Faux Leather", "PU Leather",
        "Glass", "Tempered Glass", "Acrylic", "Plastic", "Polypropylene",
        "Marble", "Stone", "Concrete", "Foam", "Memory Foam", "Upholstered", "Cane"
    ],
    "surface_finish": [
        "Matte", "Gloss / High-Gloss", "Satin", "Lacquered", "Oiled", "Waxed",
        "Stained", "Painted", "Natural / Raw", "Distressed", "Brushed Metal",
        "Chrome", "Powder Coated", "Upholstered", "Textured / Embossed"
    ],
    "leg_type": [
        "Tapered Wood Legs", "Straight Wood Legs", "Turned Legs", "Hairpin Legs",
        "Metal Legs", "Castors / Wheels", "Sled Base", "Pedestal Base",
        "Platform Base (Legless)", "Cabriole Legs", "Sabre Legs", "Bun Feet",
        "Flush Base (Built-in)", "No Legs"
    ],
    "indoor_outdoor": ["Indoor", "Outdoor", "Indoor & Outdoor"],
    "assembly_required": ["Yes", "No", "Likely Yes", "Likely No"],
}


def build_attribute_prompt(category: str, subcategory: Optional[str] = None) -> str:
    """
    Build a category-conditional VLM prompt for attribute extraction.

    Args:
        category:     Detected furniture category (e.g. 'Sofa')
        subcategory:  Optional subcategory for more specific prompting

    Returns:
        A fully constructed prompt string ready for the Gemini API.
    """
    manifest = ATTRIBUTE_MANIFEST.get(category, ATTRIBUTE_MANIFEST["Storage"])
    category_desc = f"{subcategory} ({category})" if subcategory else category

    material_list  = ", ".join(ALLOWED_VALUES["primary_material"])
    finish_list    = ", ".join(ALLOWED_VALUES["surface_finish"])
    leg_list       = ", ".join(ALLOWED_VALUES["leg_type"])
    env_list       = ", ".join(ALLOWED_VALUES["indoor_outdoor"])
    assembly_list  = ", ".join(ALLOWED_VALUES["assembly_required"])

    structural_fields = "\n".join([
        f'  "{f}": <integer 0-30>,' for f in manifest.get("structural", [])
    ])

    return f"""You are a professional furniture cataloguer with expert knowledge of materials, styles, and design.

Analyze this image of a {category_desc} and return ONLY a valid JSON object with the following structure.
Do NOT include any text, explanation, or markdown outside the JSON block.

{{
  "primary_material": "<one of: {material_list}>",
  "secondary_material": "<one of the same list, or null>",
  "dominant_colour": {{
    "name": "<descriptive colour name, e.g. 'Forest Green'>",
    "family": "<colour family: White | Cream | Beige | Brown | Black | Grey | Blue | Green | Yellow | Orange | Red | Pink | Purple | Gold | Silver | Natural Wood | Multicolour>",
    "hex_code": "<6-digit hex code, e.g. '#2D5A27'>"
  }},
  "accent_colours": [
    {{ "name": "<colour name>", "family": "<family>", "hex_code": "<hex>" }}
  ],
  "surface_finish": "<one of: {finish_list}>",
  "leg_type": "<one of: {leg_list}>",
  "shape": "<one of: Rectangular | Square | Round | Oval | L-Shaped | U-Shaped | Curved | Irregular / Organic | Modular>",
  {structural_fields}
  "estimated_dimensions_cm": {{
    "width": <number or null>,
    "height": <number or null>,
    "depth": <number or null>
  }},
  "indoor_outdoor": "<one of: {env_list}>",
  "assembly_required": "<one of: {assembly_list}>",
  "use_case": "<one of: Home | Office | Home & Office | Commercial | Outdoor / Garden>",
  "confidence": {{
    "primary_material": <0.0–1.0>,
    "dominant_colour": <0.0–1.0>,
    "surface_finish": <0.0–1.0>,
    "leg_type": <0.0–1.0>,
    "shape": <0.0–1.0>,
    "indoor_outdoor": <0.0–1.0>,
    "assembly_required": <0.0–1.0>,
    "estimated_dimensions": <0.0–1.0>
  }}
}}

Rules:
- Return ONLY the JSON block. No prose, no markdown.
- Use null for fields you cannot determine from the image.
- Confidence scores must be honest — do not inflate them.
- hex_code must match pattern: #RRGGBB (exactly 7 characters starting with #)
- All enum values must exactly match one of the provided options (case-sensitive)
"""
