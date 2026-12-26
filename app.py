
import streamlit as st
import json
import base64
from io import BytesIO
import random
from itertools import product
import uuid
from pathlib import Path
from PIL import Image, ImageOps

st.set_page_config(
    page_title="restyled.",
    page_icon="👠",
    layout="wide"
)
st.markdown("""
<style>

h1 {
    font-family: Georgia, 'Times New Roman', serif !important;
    font-size: clamp(60px, 8vw, 100px) !important;
    font-weight: 400 !important;
    font-style: italic !important;
    letter-spacing: -3px !important;
    color: #763945 !important;
    line-height: 1.15 !important;
    padding-bottom: 8px !important;
}

h2 {
    font-family: Georgia, 'Times New Roman', serif !important;
    font-size: 36px !important;
    font-weight: 400 !important;
    letter-spacing: -1px !important;
    color: #302923 !important;
}

h3 {
    font-family: Georgia, 'Times New Roman', serif !important;
    font-size: 28px !important;
    font-weight: 400 !important;
    color: #302923 !important;
}
.stApp {
    background-color: #FAF8F5;
}

.stButton > button {
    border-radius: 10px !important;
    font-weight: 500 !important;
    padding: 10px 22px !important;
    transition: all 0.2s ease;
}

.stButton > button[kind="primary"] {
    background-color: #763945 !important;
    border: 1px solid #763945 !important;
    color: white !important;
}

.stButton > button[kind="primary"]:hover {
    background-color: #5E2D37 !important;
    border-color: #5E2D37 !important;
}

[data-testid="stExpander"] details {
    border-radius: 12px !important;
    border-color: #E4DBD3 !important;
}

[data-testid="stCaptionContainer"] {
    color: #80736A !important;
}

hr {
    border-color: #E4DBD3 !important;
}

/* remove heading link icons */

[data-testid="stHeaderActionElements"] {
    display: none !important;
}

/* reduce empty space above the logo */

.block-container {
    padding-top: 3rem !important;
    padding-bottom: 3rem !important;
}

/* improve caption readability */

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: #70635B !important;
    opacity: 1 !important;
}

/* soften clothing cards */

[data-testid="stColumn"]
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E9E1D9 !important;
    border-radius: 16px !important;
    box-shadow: 0 3px 12px rgba(48, 41, 35, 0.04);
}

/* refine navigation tabs */

.stTabs [data-baseweb="tab"] {
    font-weight: 500 !important;
    letter-spacing: 0.3px;
}

/* soften image corners */

[data-testid="stImage"] img {
    border-radius: 12px !important;
}

</style>
""", unsafe_allow_html=True)

DATA_FILE = Path("wardrobe.json")
IMAGE_FOLDER = Path("wardrobe_images")
IMAGE_FOLDER.mkdir(exist_ok=True)

@st.cache_resource
def load_background_model():
    from rembg import new_session

    return new_session("u2netp")


def remove_clothing_background(image_bytes):
    from rembg import remove

    session = load_background_model()

    with Image.open(BytesIO(image_bytes)) as original:

        image = ImageOps.exif_transpose(original)
        image = image.convert("RGBA")

        image.thumbnail(
            (1024, 1024),
            Image.Resampling.LANCZOS
        )

        mask = remove(
            image,
            session=session,
            only_mask=True
        ).convert("L")

        mask = mask.point(
            lambda p: 0 if p < 60
            else 255 if p > 220
            else int((p - 60) * 255 / 160)
        )

        result = image.copy()
        result.putalpha(mask)

        bounds = result.getchannel("A").getbbox()

        if bounds:
            result = result.crop(bounds)
        else:
            return image_bytes

        output = BytesIO()

        result.save(output, format="PNG")

        return output.getvalue()

def format_clothing_image(image_bytes):

    with Image.open(BytesIO(image_bytes)) as original:

        image = ImageOps.exif_transpose(original)
        image = image.convert("RGBA")

        canvas = Image.new(
            "RGB",
            (600, 600),
            "#FFFFFF"
        )

        image.thumbnail(
            (540, 540),
            Image.Resampling.LANCZOS
        )

        x = (600 - image.width) // 2
        y = (600 - image.height) // 2

        canvas.paste(image, (x, y), image)

        return canvas
        
AESTHETICS = {
    "Y2K": {
        "colours": ["Pink", "Silver", "Blue", "White"],
        "features": ["Low-rise", "Denim", "Metallic", "Cropped"]
    },
    "Model Off-Duty": {
        "colours": ["Black", "White", "Blue", "Grey"],
        "features": ["Leather", "Denim", "Relaxed", "Basic"]
    },
    "Quiet Luxury": {
        "colours": ["Cream", "Beige", "Navy", "Brown"],
        "features": ["Tailored", "Cashmere", "Minimal", "Structured"]
    },
    "Preppy": {
        "colours": ["Navy", "White", "Burgundy", "Green"],
        "features": ["Pleated", "Collared", "Plaid", "Knitted"]
    },
    "Streetwear": {
        "colours": ["Black", "Grey", "White", "Red"],
        "features": ["Oversized", "Graphic", "Baggy", "Cargo"]
    },
    "Romantic Vintage": {
        "colours": ["Pink", "Cream", "Burgundy", "White"],
        "features": ["Lace", "Floral", "Ruffles", "Bows"]
    },
    "Boho Chic": {
        "colours": ["Brown", "Cream", "Orange", "Green"],
        "features": ["Crochet", "Fringe", "Flowy", "Suede"]
    },
    "Clean Girl": {
        "colours": ["White", "Cream", "Beige", "Grey"],
        "features": ["Basic", "Minimal", "Fitted", "Linen"]
    },
    "90s Vintage": {
        "colours": ["Blue", "Black", "Brown", "White"],
        "features": ["Denim", "Slip", "Leather", "Straight-leg"]
    },
    "Indie Sleaze": {
        "colours": ["Black", "Silver", "Grey", "Red"],
        "features": ["Distressed", "Metallic", "Leather", "Graphic"]
    },
    "Alternative": {
        "colours": ["Black", "Purple", "Red", "Grey"],
        "features": ["Mesh", "Studded", "Plaid", "Distressed"]
    },
    "Business Casual": {
        "colours": ["Navy", "Black", "White", "Beige"],
        "features": ["Tailored", "Collared", "Structured", "Pleated"]
    },
    "Old Money": {
        "colours": ["Cream", "Navy", "White", "Green"],
        "features": ["Polo", "Knitted", "Tailored", "Linen"]
    },
    "Sporty Chic": {
        "colours": ["White", "Black", "Grey", "Navy"],
        "features": ["Athletic", "Relaxed", "Jersey", "Fitted"]
    }
}


NEUTRAL_COLOURS = {
    "Black", "White", "Grey", "Cream",
    "Beige", "Brown", "Navy", "Silver", "Gold"
}

COLOUR_FAMILIES = [
    {"Pink", "Red", "Burgundy"},
    {"Blue", "Navy"},
    {"Cream", "Beige", "Brown"},
    {"Black", "Grey", "White"}
]

COMPLEMENTARY_COLOURS = [
    {"Blue", "Orange"},
    {"Red", "Green"},
    {"Purple", "Yellow"},
    {"Pink", "Green"}
]

ANALOGOUS_COLOURS = [
    {"Red", "Orange", "Yellow"},
    {"Yellow", "Green"},
    {"Green", "Blue"},
    {"Blue", "Purple"},
    {"Purple", "Pink", "Red"}
]

def score_colour_compatibility(outfit):
    colours = set()

    for item in outfit:
        colours.update(item.get("colour", []))

    if not colours:
        return 50

    accent_colours = colours - NEUTRAL_COLOURS

    # Monochromatic coordination
    if len(colours) == 1:
        return 100

    if any(colours <= family for family in COLOUR_FAMILIES):
        return 100

    # Neutral coordination
    if not accent_colours:
        return 95

    # Statement colour
    if len(accent_colours) == 1:
        return 95

    # Complementary coordination
    if any(accent_colours == pair for pair in COMPLEMENTARY_COLOURS):
        return 95

    # Analogous coordination
    if any(accent_colours <= group for group in ANALOGOUS_COLOURS):
        return 90

    # Experimental colour combinations
    return 60


def score_silhouette(outfit, target_aesthetic):
    tops = [i for i in outfit if i["category"] == "Tops"]
    bottoms = [i for i in outfit if i["category"] == "Bottoms"]

    if not tops or not bottoms:
        return 85

    top = tops[0].get("silhouette", "")
    bottom = bottoms[0].get("silhouette", "")

    loose = ["Oversized", "Relaxed", "Flowy"]

    if target_aesthetic in ["Streetwear", "Indie Sleaze", "Alternative"]:
        if top in loose and bottom in loose:
            return 100

    if target_aesthetic in ["Quiet Luxury", "Old Money", "Business Casual"]:
        if top == "Structured" or bottom == "Structured":
            return 100

    if top == "Fitted" and bottom in loose:
        return 100

    if bottom == "Fitted" and top in loose:
        return 100

    if top == "Fitted" and bottom == "Fitted":
        return 85

    return 75


def score_pattern(outfit, target_aesthetic):
    patterned_items = [
        item for item in outfit
        if item.get("pattern", "Solid") != "Solid"
    ]

    if len(patterned_items) <= 1:
        return 100

    if target_aesthetic in [
        "Indie Sleaze", "Alternative",
        "Boho Chic", "Y2K", "Streetwear"
    ]:
        return 90

    return 65


TEXTURE_PAIRINGS = [
    {"Leather", "Denim"},
    {"Lace", "Satin"},
    {"Wool", "Cotton"},
    {"Silk", "Cashmere"},
    {"Linen", "Cotton"},
    {"Suede", "Denim"},
    {"Leather", "Lace"},
    {"Mesh", "Denim"},
    {"Velvet", "Satin"},
    {"Wool", "Leather"}
]

def score_texture(outfit):
    materials = set()

    for item in outfit:
        materials.update(item.get("material", []))

    materials.discard("Unknown")
    materials.discard("Other")

    if not materials:
        return 75

    if len(materials) == 1:
        return 90

    if any(pair <= materials for pair in TEXTURE_PAIRINGS):
        return 100

    return 80


FORMALITY_LEVELS = {
    "Very Casual": 1,
    "Casual": 2,
    "Smart Casual": 3,
    "Semi-Formal": 4,
    "Formal": 5
}

def score_formality(outfit, target_aesthetic):
    levels = [
        FORMALITY_LEVELS.get(item.get("formality"), 2)
        for item in outfit
    ]

    difference = max(levels) - min(levels)

    if difference == 0:
        return 100

    if difference == 1:
        return 95

    if target_aesthetic in [
        "Model Off-Duty", "Streetwear",
        "Sporty Chic", "Indie Sleaze"
    ] and difference == 2:
        return 95

    return max(40, 100 - difference * 15)


def score_season(outfit):
    all_seasons = {"Spring", "Summer", "Fall", "Winter"}
    shared_seasons = all_seasons.copy()

    for item in outfit:
        seasons = set(item.get("season", []))

        if not seasons or "All Seasons" in seasons:
            continue

        shared_seasons &= seasons

    if shared_seasons:
        return 100

    return 50

def score_garment_compatibility(outfit, target_aesthetic):
    silhouette_score = score_silhouette(outfit, target_aesthetic)
    pattern_score = score_pattern(outfit, target_aesthetic)
    texture_score = score_texture(outfit)
    formality_score = score_formality(outfit, target_aesthetic)
    season_score = score_season(outfit)

    return round(
        silhouette_score * 0.25 +
        pattern_score * 0.20 +
        texture_score * 0.15 +
        formality_score * 0.20 +
        season_score * 0.20,
        1
    )


def score_aesthetic(item, target_aesthetic):
    profile = AESTHETICS[target_aesthetic]

    item_colours = item.get("colour", [])
    item_aesthetics = item.get("aesthetic", [])

    colour_score = (
        len(set(item_colours) & set(profile["colours"]))
        / max(len(item_colours), 1)
    )

    aesthetic_score = (
        1 if target_aesthetic in item_aesthetics else 0
    )

    features = " ".join(
        item.get("material", []) + [
            item.get("pattern", ""),
            item.get("silhouette", ""),
            item.get("subtype", ""),
            item.get("name", "")
        ]
    ).lower()

    feature_score = (
        sum(
            feature.lower() in features
            for feature in profile["features"]
        ) / len(profile["features"])
    )

    return round(
        (colour_score * 0.25 +
         aesthetic_score * 0.40 +
         feature_score * 0.35) * 100, 1
    )

def score_outfit(outfit, target_aesthetic, occasion):
    aesthetic_score = sum(
        score_aesthetic(item, target_aesthetic)
        for item in outfit
    ) / len(outfit)

    occasion_score = sum(
        item.get("style") in [occasion, "Versatile"]
        for item in outfit
    ) / len(outfit) * 100


    colour_score = score_colour_compatibility(outfit)

    garment_score = score_garment_compatibility(
        outfit, target_aesthetic
    )

    final_score = (
        aesthetic_score * 0.35 +
        colour_score * 0.25 +
        garment_score * 0.25 +
        occasion_score * 0.15
    )

    return round(final_score, 1)



def enhance_outfit(
    outfit,
    wardrobe,
    target_aesthetic,
    occasion,
    include_layering=True,
    required_piece=None,
    preferred_colours=None,
    preferred_formality="Any"
):

    enhanced = list(outfit)

    finishing_groups = [
        [
            item for item in wardrobe
            if item["category"] == "Tops"
            and item.get("layering_role") in [
                "Middle Layer", "Flexible"
            ]
        ],
        [
            item for item in wardrobe
            if item["category"] == "Outerwear"
        ],
        [
            item for item in wardrobe
            if item["category"] == "Bags"
        ],
        [
            item for item in wardrobe
            if item["category"] == "Jewellery"
        ],
        [
            item for item in wardrobe
            if item["category"] == "Accessories"
        ]
    ]

    for group_index, candidates in enumerate(finishing_groups):

        if not include_layering and group_index in [0, 1]:
            continue
        
        if group_index == 0:
            has_base = any(
                item["category"] == "Tops"
                and item.get("layering_role") in [
                    "Base Layer", "Flexible"
                ]
                for item in enhanced
            )

            if not has_base:
                continue

        current_score = score_personalized_outfit(
            enhanced,
            target_aesthetic,
            occasion,
            preferred_colours or [],
            preferred_formality
        )


        best_item = None
        best_score = current_score

        for item in candidates:
            if item in enhanced:
                continue

            candidate_outfit = enhanced + [item]

            
            candidate_score = score_personalized_outfit(
                candidate_outfit,
                target_aesthetic,
                occasion,
                preferred_colours or [],
                preferred_formality
            )

            if item is required_piece:
                best_item = item
                break

            if candidate_score > best_score:
                best_item = item
                best_score = candidate_score

        if best_item is not None:
            enhanced.append(best_item)

    return tuple(enhanced)


def outfit_similarity(outfit_a, outfit_b):
    items_a = {id(item) for item in outfit_a}
    items_b = {id(item) for item in outfit_b}

    shared_items = len(items_a & items_b)
    total_items = len(items_a | items_b)

    return shared_items / max(total_items, 1)



def select_diverse_outfits(
    ranked_outfits,
    target_aesthetic,
    occasion,
    count=3,
    preferred_colours=None,
    preferred_formality="Any"
):

    remaining = list(ranked_outfits)
    selected = []

    while remaining and len(selected) < count:

        def diversity_score(outfit):
            
            quality = score_personalized_outfit(
                outfit,
                target_aesthetic,
                occasion,
                preferred_colours or [],
                preferred_formality
            )


            if not selected:
                return quality

            similarity = max(
                outfit_similarity(outfit, previous)
                for previous in selected
            )

            return quality - similarity * 25

        best_index = max(
            range(len(remaining)),
            key=lambda index: diversity_score(
                remaining[index]
            )
        )

        selected.append(remaining.pop(best_index))

    return selected


def matches_preferences(
    item,
    preferred_season,
    excluded_colours
):
    item_colours = set(item.get("colour", []))
    item_seasons = item.get("season", [])

    if item_colours & set(excluded_colours):
        return False

    if preferred_season != "Any Season":
        if (
            item_seasons
            and "All Seasons" not in item_seasons
            and preferred_season not in item_seasons
        ):
            return False

    return True


def score_personalized_outfit(
    outfit,
    target_aesthetic,
    occasion,
    preferred_colours,
    preferred_formality
):
    base_score = score_outfit(
        outfit, target_aesthetic, occasion
    )

    scores = [base_score]
    weights = [1.0]

    if preferred_colours:
        outfit_colours = set()

        for item in outfit:
            outfit_colours.update(item.get("colour", []))

        colour_match = (
            len(outfit_colours & set(preferred_colours))
            / len(preferred_colours)
        ) * 100

        scores.append(colour_match)
        weights.append(0.20)

    if preferred_formality != "Any":
        target_level = FORMALITY_LEVELS[preferred_formality]

        formality_match = sum(
            max(
                0,
                100 - abs(
                    FORMALITY_LEVELS.get(
                        item.get("formality"), 2
                    ) - target_level
                ) * 25
            )
            for item in outfit
        ) / len(outfit)

        scores.append(formality_match)
        weights.append(0.20)

    return round(
        sum(s * w for s, w in zip(scores, weights))
        / sum(weights),
        1
    )


def explain_outfit(outfit, target_aesthetic, occasion):
    explanations = []

    colours = set()
    materials = set()

    for item in outfit:
        colours.update(item.get("colour", []))
        materials.update(item.get("material", []))

    accents = colours - NEUTRAL_COLOURS

    if len(colours) == 1:
        explanations.append(
            "A monochromatic palette creates a cohesive look."
        )

    elif colours and not accents:
        explanations.append(
            "A neutral colour palette creates an effortlessly coordinated foundation."
        )

    elif len(accents) == 1:
        explanations.append(
            "A statement colour adds personality while maintaining visual balance."
        )

    elif any(accents == pair for pair in COMPLEMENTARY_COLOURS):
        explanations.append(
            "Complementary colours create striking visual contrast."
        )

    elif any(accents <= group for group in ANALOGOUS_COLOURS):
        explanations.append(
            "Analogous colours create a harmonious colour story."
        )

    matching_items = [
        item["name"]
        for item in outfit
        if target_aesthetic in item.get("aesthetic", [])
    ]

    if matching_items:
        explanations.append(
            ", ".join(matching_items)
            + " reinforce the "
            + target_aesthetic
            + " aesthetic."
        )

    if score_silhouette(outfit, target_aesthetic) == 100:
        explanations.append(
            "The garment silhouettes create intentional proportions."
        )

    if any(pair <= materials for pair in TEXTURE_PAIRINGS):
        explanations.append(
            "Complementary textures add depth and visual interest."
        )

    if score_pattern(outfit, target_aesthetic) == 100:
        explanations.append(
            "The pattern coordination keeps the outfit visually cohesive."
        )

    if score_formality(outfit, target_aesthetic) >= 95:
        explanations.append(
            "The pieces have compatible levels of formality."
        )

    if all(
        item.get("style") in [occasion, "Versatile"]
        for item in outfit
    ):
        explanations.append(
            "The selected pieces are suitable for your chosen occasion."
        )

    if not explanations:
        explanations.append(
            "This combination offers a new way to experiment with your wardrobe."
        )

    return explanations[:4]



@st.cache_resource
def load_vision_model():
    from transformers import CLIPProcessor, CLIPModel

    model_name = "openai/clip-vit-base-patch32"

    processor = CLIPProcessor.from_pretrained(
        model_name
    )

    model = CLIPModel.from_pretrained(
        model_name
    )

    model.eval()

    return processor, model





GARMENT_SUBTYPES = {
    "Tops": [
        "Baby tee", "T-shirt", "Tank top",
        "Camisole", "Blouse", "Button-up shirt",
        "Corset top", "Halter top", "Crop top",
        "Sweater", "Cardigan", "Hoodie",
        "Sweatshirt", "Polo shirt", "Bodysuit",
        "Tube top", "Vest"
    ],
    "Bottoms": [
        "Straight-leg jeans", "Wide-leg jeans",
        "Skinny jeans", "Flared jeans",
        "Cargo pants", "Tailored trousers",
        "Leggings", "Sweatpants", "Shorts",
        "Mini skirt", "Midi skirt", "Maxi skirt"
    ],
    "Dresses": [
        "Mini dress", "Midi dress", "Maxi dress",
        "Slip dress", "Bodycon dress",
        "Sundress", "Shirt dress", "Formal gown"
    ],
    "Outerwear": [
        "Leather jacket", "Denim jacket",
        "Bomber jacket", "Blazer",
        "Trench coat", "Puffer jacket",
        "Wool coat", "Faux fur coat"
    ],
    "Shoes": [
        "Sneakers", "Ballet flats", "Loafers",
        "Mary Janes", "Heels", "Sandals",
        "Ankle boots", "Knee-high boots",
        "Platform shoes", "Slippers"
    ],
    "Bags": [
        "Shoulder bag", "Tote bag",
        "Crossbody bag", "Clutch",
        "Backpack", "Handbag", "Mini bag"
    ],
    "Jewellery": [
        "Hoop earrings", "Stud earrings",
        "Drop earrings", "Necklace",
        "Choker", "Bracelet", "Ring",
        "Anklet", "Brooch"
    ],
    "Accessories": [
        "Sunglasses", "Belt", "Scarf",
        "Headband", "Hair clip", "Hat",
        "Gloves", "Tie", "Tights", "Socks"
    ],
    "Matching Sets": [
        "Skirt set", "Trouser set",
        "Tracksuit", "Shorts set",
        "Knit set", "Loungewear set"
    ]
}


def encode_garment_image(image):
    import torch

    processor, model = load_vision_model()

    inputs = processor(
        images=image,
        return_tensors="pt"
    )

    with torch.inference_mode():
        features = model.get_image_features(
            pixel_values=inputs["pixel_values"]
        )

        if hasattr(features, "pooler_output"):
            features = features.pooler_output

        features = torch.nn.functional.normalize(
            features, dim=-1
        )

    return features


@st.cache_resource(max_entries=64)
def encode_descriptions(descriptions):
    import torch

    processor, model = load_vision_model()

    inputs = processor(
        text=list(descriptions),
        return_tensors="pt",
        padding=True,
        truncation=True
    )

    with torch.inference_mode():
        features = model.get_text_features(
            input_ids=inputs["input_ids"],
            attention_mask=inputs["attention_mask"]
        )

        if hasattr(features, "pooler_output"):
            features = features.pooler_output

        features = torch.nn.functional.normalize(
            features, dim=-1
        )

    return features


def classify_attribute(image, labels, descriptions):
    import torch

    text_features = encode_descriptions(
        tuple(descriptions)
    )

    with torch.inference_mode():
        scores = image @ text_features.T
        best_index = scores.argmax(dim=1).item()

    return labels[best_index]



def generate_garment_name(colour, pattern, subtype):
    name_parts = [colour]

    if pattern not in ["Solid", "Other"]:
        name_parts.append(pattern.lower())

    name_parts.append(subtype.lower())

    return " ".join(name_parts).capitalize()


def classify_garment(image):
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")

    image = ImageOps.pad(
        image,
        (384, 384),
        method=Image.Resampling.LANCZOS,
        color="#FFFFFF",
        centering=(0.5, 0.5)
    )

    image = encode_garment_image(image)
    categories = [
        "Tops",
        "Bottoms",
        "Dresses",
        "Outerwear",
        "Shoes",
        "Bags",
        "Jewellery",
        "Accessories",
        "Matching Sets"
    ]

    descriptions = [
        "a fashion photograph of an upper body top ending at the waist or hips, such as a tank top, camisole, blouse, crop top, t-shirt, sweater, cardigan or hoodie",

        "a fashion photograph of a lower body garment beginning at the waistband, such as jeans, trousers, shorts, leggings, a mini skirt or a long skirt",

        "a fashion photograph of a complete one-piece dress with a connected upper bodice and lower skirt extending from the shoulders down to the thighs, knees or ankles",

        "a fashion photograph of an outer layer designed to be worn over clothing, such as a denim jacket, leather jacket, structured blazer, trench coat or winter coat",

        "a fashion photograph of footwear such as sneakers, ballet flats, loafers, sandals, high heels or boots",

        "a fashion photograph of a bag with handles or straps, such as a handbag, shoulder bag, tote, purse or backpack",

        "a fashion photograph of jewellery such as earrings, necklaces, bracelets, rings, chains or pendants",

        "a fashion photograph of a wearable accessory such as a belt, scarf, sunglasses, hat, gloves or hair accessory",

        "a fashion photograph of two separate coordinated garments displayed together as a matching top and bottom set"
    ]

    category = classify_attribute(
        image, categories, descriptions
    )

    colours = [
        "Black", "White", "Grey", "Cream",
        "Beige", "Brown", "Navy", "Blue",
        "Pink", "Red", "Burgundy", "Orange",
        "Yellow", "Green", "Purple",
        "Silver", "Gold"
    ]

    colour_subjects = {
        "Shoes": "the upper part of the shoes",
        "Bags": "the main body of the bag",
        "Jewellery": "the jewellery",
        "Accessories": "the accessory"
    }

    colour_subject = colour_subjects.get(
        category, "the garment fabric"
    )

    colour = classify_attribute(
        image,
        colours,
        [
            f"a product photo where {colour_subject} is {c.lower()}"
            for c in colours
        ]
    )

    patterns = [
        "Solid", "Striped", "Plaid", "Floral",
        "Graphic", "Polka Dot", "Animal Print",
        "Abstract"
    ]

    pattern = classify_attribute(
        image,
        patterns,
        [
            "a plain solid coloured fashion item",
            "a fashion item with stripes",
            "a fashion item with a plaid pattern",
            "a fashion item with a floral print",
            "a fashion item with a graphic print",
            "a fashion item with polka dots",
            "a fashion item with an animal print",
            "a fashion item with an abstract print"
        ]
    )

    silhouette = "Not Applicable"

    if category in [
        "Tops", "Bottoms", "Dresses",
        "Outerwear", "Matching Sets"
    ]:
        silhouettes = [
            "Fitted", "Relaxed", "Oversized",
            "Structured", "Flowy"
        ]

        silhouette = classify_attribute(
            image,
            silhouettes,
            [
                f"a garment with a {s.lower()} silhouette"
                for s in silhouettes
            ]
        )

    aesthetic_descriptions = {
        "Y2K": "early 2000s fashion, low-rise denim, rhinestones, baby tees, metallic details and playful graphics",
        "Model Off-Duty": "relaxed denim, leather jackets, simple basics, oversized blazers and understated accessories",
        "Quiet Luxury": "minimalist tailoring, neutral colours, fine knitwear, subtle detailing and luxurious fabrics",
        "Preppy": "collared polo shirts, pleated skirts, cable knit sweaters, plaid patterns and collegiate fashion",
        "Streetwear": "oversized graphic clothing, baggy jeans, cargo trousers, bold logos and urban sneakers",
        "Romantic Vintage": "delicate lace, floral prints, soft pastels, bows, ruffles and vintage-inspired details",
        "Boho Chic": "flowing fabrics, crochet, fringe, earthy colours, embroidered details and suede",
        "Clean Girl": "minimal neutral basics, simple tank tops, matching sets, white sneakers and understated jewellery",
        "90s Vintage": "1990s fashion, straight-leg denim, slip dresses, vintage leather and simple silhouettes",
        "Indie Sleaze": "distressed denim, band tees, metallic details, worn leather and rebellious 2000s fashion",
        "Alternative": "dark clothing, studs, mesh, chains, chunky boots, plaid and punk-inspired details",
        "Business Casual": "professional blazers, tailored trousers, button-up shirts, structured bags and loafers",
        "Old Money": "classic heritage fashion, polo shirts, linen, nautical stripes, loafers and traditional knitwear",
        "Sporty Chic": "athletic jerseys, track jackets, sporty stripes, tennis skirts and casual athletic clothing"
    }

    aesthetics = list(aesthetic_descriptions.keys())

    aesthetic = classify_attribute(
        image,
        aesthetics,
        [
            f"a fashion product in the {a} aesthetic featuring {aesthetic_descriptions[a]}"
            for a in aesthetics
        ]
    )

    
    subtypes = GARMENT_SUBTYPES[category]

    subtype_descriptions = {
        "Baby tee": "a fitted short sleeved baby tee with a small close-fitting silhouette",
        "T-shirt": "a classic casual short sleeved t-shirt with a regular fit",
        "Tank top": "a sleeveless fitted top with wide shoulder straps",
        "Camisole": "a delicate sleeveless camisole with thin spaghetti straps",
        "Blouse": "a feminine blouse with soft fabric and decorative details",
        "Button-up shirt": "a collared shirt with buttons down the front",
        "Corset top": "a structured corset top with visible boning and shaped seams",
        "Halter top": "a sleeveless halter top with straps around the neck",
        "Crop top": "a short cropped top ending above the waist",
        "Sweater": "a knitted pullover sweater with long sleeves",
        "Cardigan": "a knitted cardigan with an open or buttoned front",
        "Hoodie": "a soft casual sweatshirt with a hood, zip or pullover front",
        "Sweatshirt": "a casual crewneck sweatshirt with ribbed cuffs",
        "Polo shirt": "a short sleeved polo shirt with a folded collar and short button placket",
        "Bodysuit": "a fitted one-piece bodysuit with a brief-shaped bottom",
        "Tube top": "a strapless top with a straight neckline",
        "Vest": "a sleeveless structured vest or waistcoat",

        "Straight-leg jeans": "denim jeans with parallel sides and consistent width from knee to ankle",
        "Wide-leg jeans": "loose denim jeans with very wide legs from the hips to the hem",
        "Skinny jeans": "tight denim jeans narrowing closely around the calves and ankles",
        "Flared jeans": "denim jeans fitted through the thighs and knees with dramatically widening bell shaped hems",
        "Cargo pants": "casual trousers with large utility pockets on the sides of the legs",
        "Tailored trousers": "structured formal trousers with pressed creases and a tailored waistband",
        "Leggings": "stretchy close-fitting athletic leggings with an elastic waistband",
        "Sweatpants": "soft casual fleece jogging pants with an elastic or drawstring waistband",
        "Shorts": "short trousers with two separate leg openings above the knees",
        "Mini skirt": "a very short thigh length skirt with a short distance between waistband and hem",
        "Midi skirt": "an elongated calf length skirt extending below the knees and above the ankles",
        "Maxi skirt": "a very long ankle length or floor length skirt with an extended silhouette",

        "Mini dress": "a short one-piece dress with a hem ending above the knees",
        "Midi dress": "a one-piece dress extending below the knees to mid calf",
        "Maxi dress": "a full length dress extending to the ankles or floor",
        "Slip dress": "a silky flowing slip dress with delicate spaghetti straps",
        "Bodycon dress": "a tight fitted dress following the body silhouette",
        "Sundress": "a lightweight summer dress with a relaxed flowing skirt",
        "Shirt dress": "a long buttoned dress with a shirt collar",
        "Formal gown": "an elegant full length formal evening gown",

        "Leather jacket": "a structured leather jacket with zippers or lapels",
        "Denim jacket": "a denim jacket with metal buttons and chest pockets",
        "Bomber jacket": "a short rounded jacket with ribbed waistband cuffs and collar",
        "Blazer": "a structured tailored blazer with lapels and buttons",
        "Trench coat": "a long belted coat with lapels and double breasted buttons",
        "Puffer jacket": "a thick padded jacket with horizontal quilted sections",
        "Wool coat": "a long structured wool winter coat with lapels",
        "Faux fur coat": "a fluffy textured fur jacket or coat",

        "Sneakers": "casual athletic shoes with laces and rubber soles",
        "Ballet flats": "delicate low profile flat shoes with a rounded toe and open upper foot",
        "Loafers": "structured slip-on shoes with a low heel and leather upper",
        "Mary Janes": "closed toe shoes with a visible strap across the upper foot",
        "Heels": "dress shoes with an elevated narrow or block heel",
        "Sandals": "open toe footwear with visible straps and exposed feet",
        "Ankle boots": "short boots ending just above the ankle",
        "Knee-high boots": "tall boots with a long shaft extending towards the knee",
        "Platform shoes": "shoes with a thick elevated sole underneath the entire foot",
        "Slippers": "soft comfortable indoor footwear",

        "Shoulder bag": "a handbag with a short strap designed to sit underneath the arm",
        "Tote bag": "a large open rectangular bag with two parallel handles",
        "Crossbody bag": "a compact bag with a long shoulder strap",
        "Clutch": "a small handheld evening bag without large handles",
        "Backpack": "a bag with two shoulder straps and multiple compartments",
        "Handbag": "a structured purse with short carrying handles",
        "Mini bag": "a miniature fashion purse with a very small body",

        "Hoop earrings": "circular ring shaped earrings",
        "Stud earrings": "small compact earrings sitting directly against the ear",
        "Drop earrings": "elongated dangling earrings",
        "Necklace": "a jewellery chain worn around the neck with or without a pendant",
        "Choker": "a short close-fitting necklace",
        "Bracelet": "a decorative jewellery band worn around the wrist",
        "Ring": "a small circular jewellery band worn on a finger",
        "Anklet": "a delicate jewellery chain worn around the ankle",
        "Brooch": "a decorative jewellery pin attached to clothing",

        "Sunglasses": "fashion eyewear with tinted lenses",
        "Belt": "a long narrow waist strap with a buckle",
        "Scarf": "a long rectangular or square piece of fabric worn around the neck",
        "Headband": "a curved band worn across the top of the head",
        "Hair clip": "a small decorative clip used to hold hair",
        "Hat": "a wearable head covering such as a cap or beanie",
        "Gloves": "hand coverings with separate finger sections",
        "Tie": "a long narrow formal necktie",
        "Tights": "thin stretchy hosiery covering both legs and feet",
        "Socks": "knitted fabric foot coverings",

        "Skirt set": "a matching two-piece outfit consisting of a top and separate skirt",
        "Trouser set": "a coordinated matching top and full length trousers",
        "Tracksuit": "a matching athletic jacket and jogging pants",
        "Shorts set": "a coordinated matching top and shorts",
        "Knit set": "a matching two-piece outfit made from knitted fabric",
        "Loungewear set": "a matching relaxed soft casual homewear outfit"
    }

    subtype = classify_attribute(
        image,
        subtypes,
        [
            "a fashion product photograph of "
            + subtype_descriptions.get(s, s.lower())
            for s in subtypes
        ]
    )

    

    materials = [
        "Cotton", "Denim", "Leather", "Linen",
        "Silk", "Satin", "Wool", "Cashmere",
        "Polyester", "Suede", "Lace", "Mesh",
        "Velvet"
    ]

    if category == "Jewellery":
        material = "Unknown"
    else:
        material = classify_attribute(
            image,
            materials,
            [
                f"a fashion item with the visual texture of {m.lower()}"
                for m in materials
            ]
        )

    garment_name = generate_garment_name(
        colour,
        pattern,
        subtype
    )


    return {
        "category": category,
        "colour": [colour],
        "pattern": pattern,
        "silhouette": silhouette,
        "aesthetic": [aesthetic],
        "subtype": subtype,
        "name": garment_name,
        "material": [material]
    }








def save_wardrobe():
    st.session_state.pop("closet_backup", None)


def export_wardrobe():
    exported_items = []

    for item in st.session_state.wardrobe:

        exported_item = item.copy()

        exported_item["image"] = base64.b64encode(
            item["image"]
        ).decode("ascii")

        exported_items.append(exported_item)

    exported_looks = []

    item_positions = {
        id(item): index
        for index, item in enumerate(
            st.session_state.wardrobe
        )
    }

    for look in st.session_state.saved_outfits:

        if all(
            id(piece) in item_positions
            for piece in look["items"]
        ):

            exported_looks.append({
                "item_indices": [
                    item_positions[id(piece)]
                    for piece in look["items"]
                ],
                "aesthetic": look["aesthetic"],
                "occasion": look["occasion"],
                "score": look["score"]
            })

    backup = {
        "app": "restyled.",
        "version": 2,
        "items": exported_items,
        "saved_outfits": exported_looks
    }

    return json.dumps(backup).encode("utf-8")


def import_wardrobe(uploaded_file):

    if uploaded_file.size > 50 * 1024 * 1024:
        raise ValueError("backup exceeds 50 MB.")

    data = json.loads(uploaded_file.getvalue())

    if (
        not isinstance(data, dict)
        or data.get("app") != "restyled."
        or data.get("version") not in (1, 2)
    ):
        raise ValueError("invalid wardrobe backup.")

    items = data.get("items")

    if not isinstance(items, list) or len(items) > 500:
        raise ValueError("invalid wardrobe contents.")

    restored_items = []

    for item in items:

        if not isinstance(item, dict):
            raise ValueError("invalid clothing item.")

        if item.get("category") not in GARMENT_SUBTYPES:
            raise ValueError("invalid clothing category.")

        for field in [
            "name", "category", "style",
            "pattern", "silhouette", "subtype",
            "layering_role", "formality", "image"
        ]:
            if not isinstance(item.get(field), str):
                raise ValueError("invalid item details.")

        if not item["name"].strip():
            raise ValueError("missing item name.")

        for field in [
            "colour", "material",
            "aesthetic", "season"
        ]:
            values = item.get(field)

            if not isinstance(values, list) or not all(
                isinstance(value, str)
                for value in values
            ):
                raise ValueError("invalid item attributes.")

        image_bytes = base64.b64decode(
            item["image"],
            validate=True
        )

        with Image.open(BytesIO(image_bytes)) as photo:

            if photo.format not in ("JPEG", "PNG"):
                raise ValueError("unsupported image.")

            if photo.width * photo.height > 25000000:
                raise ValueError("image is too large.")

            photo.verify()

        restored_item = item.copy()
        restored_item["image"] = image_bytes
        restored_item["id"] = str(uuid.uuid4())

        restored_items.append(restored_item)

    restored_looks = []

    saved_looks = (
        data.get("saved_outfits")
        if data["version"] == 2
        else []
    )

    if not isinstance(saved_looks, list):
        raise ValueError("invalid saved outfits.")

    seen_signatures = set()

    for look in saved_looks:

        if not isinstance(look, dict):
            raise ValueError("invalid outfit.")

        indices = look.get("item_indices")

        if (
            not isinstance(indices, list)
            or not 1 <= len(indices) <= 8
            or not all(
                type(i) is int
                and 0 <= i < len(restored_items)
                for i in indices
            )
            or len(set(indices)) != len(indices)
        ):
            raise ValueError("invalid outfit items.")

        if (
            look.get("aesthetic") not in AESTHETICS
            or look.get("occasion") not in [
                "Casual", "School",
                "Going Out", "Dressy"
            ]
            or type(look.get("score")) not in (int, float)
            or not 0 <= look["score"] <= 100
        ):
            raise ValueError("invalid outfit details.")

        pieces = [
            restored_items[i] for i in indices
        ]

        signature = tuple(
            sorted(piece["id"] for piece in pieces)
        )

        if signature in seen_signatures:
            continue

        seen_signatures.add(signature)

        restored_looks.append({
            "id": str(uuid.uuid4()),
            "signature": signature,
            "items": pieces,
            "aesthetic": look["aesthetic"],
            "occasion": look["occasion"],
            "score": look["score"]
        })

    return restored_items, restored_looks


if "wardrobe" not in st.session_state:
    st.session_state.wardrobe = []


st.title("restyled.")
st.write("shop your closet, not the trend cycle.")

if "saved_outfits" not in st.session_state:
    st.session_state.saved_outfits = []

if "generated_outfits" not in st.session_state:
    st.session_state.generated_outfits = []

add_tab, closet_tab, stylist_tab, lookbook_tab = st.tabs([
    "add clothing",
    "my closet",
    "personal stylist",
    "my lookbook"
])

with add_tab:

    st.header("add to your wardrobe")

    with st.container():

        st.caption("add up to 5 pieces at once.")

        remove_bulk_background = st.checkbox(
            "remove backgrounds automatically",
            value=True,
            key="remove_bulk_background",
            help="isolate your clothing from the background for a cleaner digital closet.",
            on_change=lambda: st.session_state.update(
                bulk_pending=[]
            )
        )

        if "bulk_pending" not in st.session_state:
            st.session_state.bulk_pending = []

        if "bulk_version" not in st.session_state:
            st.session_state.bulk_version = 0

        if "bulk_notice" in st.session_state:
            st.success(st.session_state.pop("bulk_notice"))

        bulk_images = st.file_uploader(
            "upload your clothing photos",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key=f"bulk_upload_{st.session_state.bulk_version}",
            on_change=lambda: st.session_state.update(
                bulk_pending=[]
            )
        )

        if st.button(
            "analyse all items",
            key="analyse_bulk",
            type="primary"
        ):

            if not bulk_images:
                st.warning("please upload some clothing photos.")

            elif len(bulk_images) > 5:
                st.warning("please select a maximum of 5 photos.")

            else:

                st.session_state.bulk_pending = []

                progress = st.progress(0)

                for index, uploaded_image in enumerate(bulk_images):

                    try:

                        with st.spinner(
                            f"analysing item {index + 1} of {len(bulk_images)}..."
                        ):

                            original_bytes = uploaded_image.getvalue()
                            processed_bytes = original_bytes

                            if remove_bulk_background:
                                try:
                                    processed_bytes = remove_clothing_background(
                                        original_bytes
                                    )

                                except Exception:
                                    st.warning(
                                        "background removal failed. "
                                        "using original photo."
                                    )

                            image = Image.open(
                                BytesIO(original_bytes)
                            ).convert("RGB")

                            predictions = classify_garment(image)

                            item = {
                                **predictions,
                                "id": str(uuid.uuid4()),
                                "style": "Versatile",
                                "layering_role": "Not Applicable",
                                "season": [],
                                "formality": "Casual",
                                "image": processed_bytes,
                                "original_image": (
                                    base64.b64encode(original_bytes).decode("ascii")
                                    if processed_bytes != original_bytes
                                    else None
                                )
                            }

                            st.session_state.bulk_pending.append(item)

                    except Exception as error:
                        st.warning(
                            f"could not analyse {uploaded_image.name}: {error}"
                        )

                    progress.progress(
                        (index + 1) / len(bulk_images)
                    )

                progress.empty()

        if st.session_state.bulk_pending:

            st.subheader("review your items")

            selected_items = []

            for item in st.session_state.bulk_pending:

                image_col, info_col = st.columns([1, 2])

                with image_col:
                    st.image(item["image"], width=150)

                with info_col:

                    st.write(item["name"])
                    st.caption(item["category"])
                    st.caption(", ".join(item["aesthetic"]))

                    if st.checkbox(
                        "add to my closet",
                        value=True,
                        key=f"bulk_keep_{item['id']}"
                    ):
                        selected_items.append(item)

                st.divider()

            if st.button(
                f"add {len(selected_items)} selected items",
                key="save_bulk",
                type="primary",
                disabled=not selected_items
            ):

                st.session_state.wardrobe.extend(
                    selected_items
                )

                save_wardrobe()

                st.session_state.bulk_notice = (
                    f"{len(selected_items)} new pieces added to your closet!"
                )

                st.session_state.bulk_pending = []
                st.session_state.bulk_version += 1

                st.rerun()

def manual_upload():

    remove_manual_background = st.checkbox(
        "remove background automatically",
        value=True,
        key="remove_manual_background",
        help="isolate your clothing for a cleaner digital closet."
    )

    clothing_image = st.file_uploader(
        "upload a photo of your clothing item",
        type=["jpg", "jpeg", "png"]
    )

    if clothing_image is not None:

        st.image(clothing_image, width=250)

        if st.button("analyse garment", type="primary"):

            with st.spinner("analysing your garment..."):

                try:
                    image = Image.open(
                        clothing_image
                    ).convert("RGB")

                    predictions = classify_garment(image)

                    st.session_state["garment_category"] = predictions["category"]
                    st.session_state["garment_colour"] = predictions["colour"]
                    st.session_state["garment_pattern"] = predictions["pattern"]
                    st.session_state["garment_silhouette"] = predictions["silhouette"]
                    st.session_state["garment_aesthetic"] = predictions["aesthetic"]
                    st.session_state["garment_subtype"] = predictions["subtype"]
                    st.session_state["garment_name"] = predictions["name"]
                    st.session_state["garment_material"] = predictions["material"]

                    st.success("garment analysis complete!")

                    st.write("**ai-suggested attributes**")

                    st.write("name:", predictions["name"])
                    st.write("category:", predictions["category"])
                    st.write("colour:", ", ".join(predictions["colour"]))
                    st.write("pattern:", predictions["pattern"])
                    st.write("silhouette:", predictions["silhouette"])
                    st.write("aesthetic:", ", ".join(predictions["aesthetic"]))
                    st.write("subtype:", predictions["subtype"])
                    st.write("suggested material:", ", ".join(predictions["material"]))

                except Exception as error:
                    st.error(f"analysis failed: {error}")

    clothing_name = st.text_input(
        "name your clothing item",
        key="garment_name"
    )

    category = st.selectbox(
        "clothing category",
        [
            "Tops", "Bottoms", "Dresses",
            "Outerwear", "Shoes", "Bags",
            "Jewellery", "Accessories",
            "Matching Sets"
        ],
        key="garment_category"
    )

    style = st.selectbox(
        "clothing style",
        [
            "Casual", "School", "Going Out",
            "Dressy", "Versatile"
        ]
    )

    colour = st.multiselect(
        "clothing colours",
        [
            "Black", "White", "Grey", "Cream",
            "Beige", "Brown", "Navy", "Blue",
            "Pink", "Red", "Burgundy", "Orange",
            "Yellow", "Green", "Purple",
            "Silver", "Gold"
        ],
        key="garment_colour"
    )

    pattern = st.selectbox(
        "pattern",
        [
            "Solid", "Striped", "Plaid", "Floral",
            "Graphic", "Polka Dot", "Animal Print",
            "Abstract", "Other"
        ],
        key="garment_pattern"
    )

    material = st.multiselect(
        "material",
        [
            "Cotton", "Denim", "Leather", "Linen",
            "Silk", "Satin", "Wool", "Cashmere",
            "Polyester", "Suede", "Lace", "Mesh",
            "Velvet", "Other", "Unknown"
        ],
        key="garment_material",
        help="AI estimates material from appearance. Check your garment label to confirm."
    )

    silhouette = st.selectbox(
        "silhouette",
        [
            "Fitted", "Relaxed", "Oversized",
            "Structured", "Flowy", "Other",
            "Not Applicable"
        ],
        key="garment_silhouette"
    )

    subtype = st.text_input(
        "garment subtype",
        placeholder="e.g. baby tee, maxi skirt, loafers",
        key="garment_subtype"
    )

    layering_role = st.selectbox(
        "layering role",
        [
            "Not Applicable", "Base Layer",
            "Middle Layer", "Outer Layer", "Flexible"
        ]
    )

    aesthetic = st.multiselect(
        "associated aesthetics",
        list(AESTHETICS.keys()),
        key="garment_aesthetic"
    )

    season = st.multiselect(
        "suitable seasons",
        [
            "Spring", "Summer", "Fall",
            "Winter", "All Seasons"
        ]
    )

    formality = st.selectbox(
        "formality",
        [
            "Very Casual", "Casual", "Smart Casual",
            "Semi-Formal", "Formal"
        ]
    )

    if st.button("add to wardrobe", type="primary"):

        if clothing_name.strip() and clothing_image is not None:

            original_bytes = clothing_image.getvalue()
            processed_bytes = original_bytes

            if remove_manual_background:

                with st.spinner("removing background..."):

                    try:
                        processed_bytes = remove_clothing_background(
                            original_bytes
                        )

                    except Exception:
                        st.warning(
                            "background removal failed. using original photo."
                        )

            item = {
                "name": clothing_name.strip(),
                "category": category,
                "style": style,
                "colour": colour,
                "pattern": pattern,
                "material": material,
                "silhouette": silhouette,
                "subtype": subtype,
                "layering_role": layering_role,
                "aesthetic": aesthetic,
                "season": season,
                "formality": formality,
                "image": processed_bytes,
                "original_image": (
                    base64.b64encode(original_bytes).decode("ascii")
                    if processed_bytes != original_bytes
                    else None
                )
            }

            st.session_state.wardrobe.append(item)
            save_wardrobe()

            st.success(f"{clothing_name} added to your wardrobe!")

        else:
            st.warning(
                "please enter a name and upload a photo."
            )

with add_tab:
    with st.expander("add an item manually"):
        manual_upload()
with closet_tab:

    st.header("my closet")

    st.caption(
        f"{len(st.session_state.wardrobe)} pieces in your wardrobe"
    )

    with st.expander("save & restore your closet"):

        st.write("**export my closet**")

        st.caption(
            "download your wardrobe, including your photos "
            "and clothing details, to keep for next time."
        )

        if st.session_state.wardrobe:

            if st.button("prepare my backup"):

                backup = export_wardrobe()

                if len(backup) > 50 * 1024 * 1024:
                    st.warning("your backup exceeds 50 MB.")

                elif len(st.session_state.wardrobe) > 500:
                    st.warning("your closet exceeds 500 items.")

                else:
                    try:
                        check = BytesIO(backup)
                        check.size = len(backup)
                        import_wardrobe(check)
                        st.session_state.closet_backup = backup

                    except Exception:
                        st.error("could not verify your backup.")

            if "closet_backup" in st.session_state:

                st.download_button(
                    label="download my closet",
                    data=st.session_state.closet_backup,
                    file_name="restyled-closet.json",
                    mime="application/json",
                    type="primary"
                )

        else:
            st.caption("add some pieces to export your closet.")

        st.divider()

        st.write("**import my closet**")

        st.caption(
            "restore a previously downloaded restyled. wardrobe."
        )

        if "restore_version" not in st.session_state:
            st.session_state.restore_version = 0

        backup_file = st.file_uploader(
            "upload your saved closet",
            type=["json"],
            key=f"restore_{st.session_state.restore_version}"
        )

        if backup_file is not None:

            confirmed = True

            if st.session_state.wardrobe:

                st.warning(
                    "restoring a backup will replace your current closet."
                )

                confirmed = st.checkbox(
                    "i understand and want to replace my closet",
                    key=f"confirm_restore_{st.session_state.restore_version}"
                )

            if st.button(
                "restore my closet",
                type="primary",
                disabled=not confirmed
            ):

                try:
                    restored, restored_looks = import_wardrobe(
                        backup_file
                    )

                    if not restored:
                        raise ValueError("empty backup")

                except Exception:
                    st.error(
                        "could not restore this file. "
                        "please upload a valid restyled. backup."
                    )

                else:
                    st.session_state.wardrobe = restored
                    st.session_state.saved_outfits = restored_looks
                    st.session_state.generated_outfits = []

                    save_wardrobe()

                    st.session_state.restore_version += 1

                    st.session_state.closet_notice = (
                        f"successfully restored "
                        f"{len(restored)} pieces and "
                        f"{len(restored_looks)} saved "
                        f"{'look' if len(restored_looks) == 1 else 'looks'}!"
                    )

                    st.rerun()

    if "closet_notice" in st.session_state:
        st.success(st.session_state.pop("closet_notice"))

    if not st.session_state.wardrobe:

        st.info("your wardrobe is empty. add your first item!")

    else:

        search_query = st.text_input(
            "search your wardrobe",
            placeholder="e.g. jeans, cardigan, sneakers"
        )

        category_filter = st.selectbox(
            "filter by category",
            ["All Categories"] + list(GARMENT_SUBTYPES.keys())
        )

        filtered_items = [
            (index, item)
            for index, item in enumerate(st.session_state.wardrobe)
            if (
                category_filter == "All Categories"
                or item["category"] == category_filter
            )
            and (
                search_query.strip().lower() in item["name"].lower()
                or search_query.strip().lower() in item.get("subtype", "").lower()
            )
        ]

        st.caption(
            f"showing {len(filtered_items)} of "
            f"{len(st.session_state.wardrobe)} pieces"
        )

        if not filtered_items:
            st.info("no pieces match your search.")

        columns = st.columns(3)

        for display_index, (index, item) in enumerate(filtered_items):

            item.setdefault("id", str(uuid.uuid4()))
            item_id = item["id"]

            with columns[display_index % 3], st.container(border=True):

                st.image(
                    format_clothing_image(item["image"]),
                    width="stretch"
                )
                st.markdown(f"**{item['name']}**")
                st.caption(
                    " · ".join(
                        [item["category"].lower()]
                        + [c.lower() for c in item.get("colour", [])]
                    )
                )

                with st.expander("manage item"):

                    with st.form(key=f"edit_{item_id}"):

                        updates = {}

                        updates["name"] = st.text_input(
                            "name",
                            value=item["name"]
                        )

                        updates["subtype"] = st.text_input(
                            "garment subtype",
                            value=item.get("subtype", "")
                        )

                        single_fields = {
                            "category": list(GARMENT_SUBTYPES.keys()),
                            "style": [
                                "Casual", "School", "Going Out",
                                "Dressy", "Versatile"
                            ],
                            "pattern": [
                                "Solid", "Striped", "Plaid",
                                "Floral", "Graphic", "Polka Dot",
                                "Animal Print", "Abstract", "Other"
                            ],
                            "silhouette": [
                                "Fitted", "Relaxed", "Oversized",
                                "Structured", "Flowy", "Other",
                                "Not Applicable"
                            ],
                            "layering_role": [
                                "Not Applicable", "Base Layer",
                                "Middle Layer", "Outer Layer",
                                "Flexible"
                            ],
                            "formality": list(FORMALITY_LEVELS.keys())
                        }

                        for field, options in single_fields.items():

                            current = item.get(field, options[0])

                            updates[field] = st.selectbox(
                                field.replace("_", " "),
                                options,
                                index=(
                                    options.index(current)
                                    if current in options
                                    else 0
                                ),
                                key=f"edit_{item_id}_{field}"
                            )

                        multiple_fields = {
                            "colour": [
                                "Black", "White", "Grey", "Cream",
                                "Beige", "Brown", "Navy", "Blue",
                                "Pink", "Red", "Burgundy", "Orange",
                                "Yellow", "Green", "Purple",
                                "Silver", "Gold"
                            ],
                            "material": [
                                "Cotton", "Denim", "Leather",
                                "Linen", "Silk", "Satin", "Wool",
                                "Cashmere", "Polyester", "Suede",
                                "Lace", "Mesh", "Velvet",
                                "Other", "Unknown"
                            ],
                            "aesthetic": list(AESTHETICS.keys()),
                            "season": [
                                "Spring", "Summer", "Fall",
                                "Winter", "All Seasons"
                            ]
                        }

                        for field, options in multiple_fields.items():

                            updates[field] = st.multiselect(
                                field,
                                options,
                                default=[
                                    value
                                    for value in item.get(field, [])
                                    if value in options
                                ],
                                key=f"edit_{item_id}_{field}"
                            )

                        submitted = st.form_submit_button(
                            "save changes",
                            type="primary"
                        )

                    if submitted:

                        if updates["name"].strip():

                            updates["name"] = updates["name"].strip()
                            item.update(updates)

                            save_wardrobe()

                            st.session_state.closet_notice = (
                                "item successfully updated!"
                            )

                            st.rerun()

                        else:
                            st.warning("please enter a name.")

                    st.divider()

                    if st.button(
                        "remove from closet",
                        key=f"delete_{item_id}",
                        type="secondary"
                    ):
                        st.session_state.wardrobe.pop(index)
                        save_wardrobe()
                        st.rerun()


with stylist_tab:

    st.header("your personal stylist")

    st.write(
        "discover three curated looks from your own wardrobe."
    )

    target_aesthetic = st.selectbox(
        "choose your aesthetic",
        list(AESTHETICS.keys())
    )

    occasion = st.selectbox(
        "what are you dressing for?",
        ["Casual", "School", "Going Out", "Dressy"]
    )

    with st.expander("advanced styling preferences"):

        preferred_season = st.selectbox(
            "season",
            [
                "Any Season", "Spring",
                "Summer", "Fall", "Winter"
            ]
        )

        available_colours = [
            "Black", "White", "Grey", "Cream",
            "Beige", "Brown", "Navy", "Blue",
            "Pink", "Red", "Burgundy", "Orange",
            "Yellow", "Green", "Purple",
            "Silver", "Gold"
        ]

        preferred_colours = st.multiselect(
            "preferred colours",
            available_colours
        )

        excluded_colours = st.multiselect(
            "colours to avoid",
            available_colours
        )

        preferred_formality = st.selectbox(
            "preferred formality",
            [
                "Any", "Very Casual", "Casual",
                "Smart Casual", "Semi-Formal", "Formal"
            ]
        )

        wardrobe_options = st.session_state.wardrobe

        selected_piece = st.selectbox(
            "style around a specific piece",
            options=[-1] + list(range(len(wardrobe_options))),
            format_func=lambda i: (
                "no specific piece"
                if i == -1
                else wardrobe_options[i]["name"]
            )
        )

        surprise_me = st.checkbox("surprise me")

        include_layering = st.checkbox(
            "include layering",
            value=True
        )

        rediscover = st.checkbox(
            "rediscover my wardrobe",
            disabled=True,
            help="coming soon with wardrobe usage tracking."
        )

    if st.button("curate my looks", type="primary"):

        wardrobe = [
            item for item in st.session_state.wardrobe
            if matches_preferences(
                item,
                preferred_season,
                excluded_colours
            )
        ]

        if surprise_me:
            target_aesthetic = random.choice(
                list(AESTHETICS.keys())
            )

        tops = [
            i for i in wardrobe
            if i["category"] == "Tops"
        ]

        bottoms = [
            i for i in wardrobe
            if i["category"] == "Bottoms"
        ]

        shoes = [
            i for i in wardrobe
            if i["category"] == "Shoes"
        ]

        dresses = [
            i for i in wardrobe
            if i["category"] == "Dresses"
        ]

        sets = [
            i for i in wardrobe
            if i["category"] == "Matching Sets"
        ]

        outfits = []

        outfits.extend(product(tops, bottoms, shoes))
        outfits.extend(product(dresses, shoes))
        outfits.extend(product(sets, shoes))

        required_piece = (
            st.session_state.wardrobe[selected_piece]
            if selected_piece != -1
            else None
        )

        outfits = [
            enhance_outfit(
                outfit,
                wardrobe,
                target_aesthetic,
                occasion,
                include_layering,
                required_piece,
                preferred_colours,
                preferred_formality
            )
            for outfit in outfits
        ]

        if required_piece is not None:

            outfits = [
                outfit for outfit in outfits
                if any(
                    item is required_piece
                    for item in outfit
                )
            ]

        if outfits:

            ranked_outfits = sorted(
                outfits,
                key=lambda outfit: score_personalized_outfit(
                    outfit,
                    target_aesthetic,
                    occasion,
                    preferred_colours,
                    preferred_formality
                ),
                reverse=True
            )

            diverse_outfits = select_diverse_outfits(
                ranked_outfits,
                target_aesthetic,
                occasion,
                preferred_colours=preferred_colours,
                preferred_formality=preferred_formality
            )

            st.session_state.generated_outfits = [
                {
                    "items": outfit,
                    "aesthetic": target_aesthetic,
                    "occasion": occasion,
                    "score": score_personalized_outfit(
                        outfit,
                        target_aesthetic,
                        occasion,
                        preferred_colours,
                        preferred_formality
                    )
                }
                for outfit in diverse_outfits
            ]

        else:
            st.session_state.generated_outfits = []
            st.warning(
                "no outfits match your current preferences. "
                "try adjusting your filters or adding more pieces."
            )

    if st.session_state.generated_outfits:

        st.subheader("your curated lookbook")

        for rank, look in enumerate(
            st.session_state.generated_outfits, start=1
        ):

                outfit = look["items"]
                target_aesthetic = look["aesthetic"]
                occasion = look["occasion"]
                score = look["score"]


                st.markdown(
                    f"""
                    <div style="
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        flex-wrap: wrap;
                        gap: 12px;
                        margin-top: 24px;
                    ">
                        <div>
                            <div style="
                                font-family: Georgia, serif;
                                font-size: 32px;
                                font-style: italic;
                                color: #302923;
                            ">
                                look {rank:02d}
                            </div>
                            <div style="
                                font-size: 13px;
                                letter-spacing: 1.5px;
                                text-transform: uppercase;
                                color: #70635B;
                            ">
                                {target_aesthetic} · {occasion}
                            </div>
                        </div>
                        <div style="
                            background-color: #F0E5E5;
                            color: #763945;
                            padding: 8px 16px;
                            border-radius: 30px;
                            font-size: 14px;
                            font-weight: 600;
                        ">
                            {score:.1f}% match
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                columns = st.columns(len(outfit))

                for index, item in enumerate(outfit):

                    with columns[index], st.container(border=True):

                        st.image(
                            format_clothing_image(item["image"]),
                            width="stretch"
                        )

                        st.markdown(f"**{item['name']}**")

                        st.caption(
                            " · ".join(
                                [item["category"].lower()]
                                + [
                                    c.lower()
                                    for c in item.get("colour", [])
                                ]
                            )
                        )

                with st.expander("why this outfit works"):

                    explanations = explain_outfit(
                        outfit,
                        target_aesthetic,
                        occasion
                    )

                    for explanation in explanations:
                        st.write("• " + explanation)

                for piece in outfit:
                    piece.setdefault("id", str(uuid.uuid4()))

                outfit_signature = tuple(
                    sorted(piece["id"] for piece in outfit)
                )

                already_saved = any(
                    saved["signature"] == outfit_signature
                    for saved in st.session_state.saved_outfits
                )

                if already_saved:

                    st.button(
                        "♥ saved to lookbook",
                        key=f"saved_look_{rank}",
                        disabled=True
                    )

                else:

                    if st.button(
                        "♡ save outfit",
                        key=f"save_look_{rank}"
                    ):

                        st.session_state.saved_outfits.append({
                            "id": str(uuid.uuid4()),
                            "signature": outfit_signature,
                            "items": list(outfit),
                            "aesthetic": target_aesthetic,
                            "occasion": occasion,
                            "score": score
                        })

                        save_wardrobe()
                        st.rerun()

                st.divider()

with lookbook_tab:

    st.header("my lookbook")

    st.caption(
        f"{len(st.session_state.saved_outfits)} saved looks"
    )

    if not st.session_state.saved_outfits:

        st.info(
            "your lookbook is waiting. save outfits from "
            "your personal stylist to revisit them here."
        )

    else:

        for rank, look in enumerate(
            reversed(st.session_state.saved_outfits),
            start=1
        ):

            outfit = look["items"]

            with st.container(border=True):

                st.markdown(
                    f"### look {rank:02d}"
                )

                st.caption(
                    f"{look['aesthetic']} · "
                    f"{look['occasion']} · "
                    f"{look['score']:.1f}% match"
                )

                columns = st.columns(len(outfit))

                for index, item in enumerate(outfit):

                    with columns[index]:

                        st.image(
                            format_clothing_image(
                                item["image"]
                            ),
                            width="stretch"
                        )

                        st.markdown(
                            f"**{item['name']}**"
                        )

                        st.caption(
                            " · ".join(
                                [item["category"].lower()]
                                + [
                                    c.lower()
                                    for c in item.get(
                                        "colour", []
                                    )
                                ]
                            )
                        )

                with st.expander("why this outfit works"):

                    explanations = explain_outfit(
                        outfit,
                        look["aesthetic"],
                        look["occasion"]
                    )

                    for explanation in explanations:
                        st.write("• " + explanation)

                if st.button(
                    "♡ remove from lookbook",
                    key=f"remove_look_{look['id']}"
                ):

                    st.session_state.saved_outfits = [
                        saved
                        for saved in st.session_state.saved_outfits
                        if saved["id"] != look["id"]
                    ]

                    save_wardrobe()
                    st.rerun()
