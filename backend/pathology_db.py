
"""
PlantAI BioDiagnostic - Pathology and Recovery Guidance Database
===============================================================

IMPORTANT:
- CLASSES_LIST preserves the 71 class labels in model output order.
- PLANT_PATHOLOGY_DB uses those exact labels as dictionary keys.
- Guidance is a cautious first-response guide, not a laboratory diagnosis.
- Chemical products and doses are intentionally not prescribed here.
  Use only products registered for the crop and disease in your region,
  following the label and local agricultural-extension advice.
"""

from typing import Dict


# Keep this order synchronized with the Keras model's class index order.
CLASSES_LIST = [
    'Algal Leaf Spot (Jackfruit)',
    'Anthracnose (Mango)',
    'Aphids (Cotton)',
    'Apple scab (Apple)',
    'Bacterial Blight (Cotton)',
    'Bacterial Canker (Mango)',
    'Bacterial Leaf Spot (Pumpkin)',
    'Bacterial spot (Peach)',
    'Bacterial spot (Pepper, bell)',
    'Bacterial spot (Tomato)',
    'BacterialBlights (Sugarcane)',
    'Black Rot (Cauliflower)',
    'Black Spot (Jackfruit)',
    'Black rot (Apple)',
    'Black rot (Grape)',
    'BrownSpot (Rice)',
    'Cedar apple rust (Apple)',
    'Cercospora leaf spot Gray leaf spot (Corn (maize))',
    'Common rust (Corn (maize))',
    'Cutting Weevil (Mango)',
    'Die Back (Mango)',
    'Downy Mildew (Pumpkin)',
    'Early blight (Potato)',
    'Early blight (Tomato)',
    'Esca (Black Measles) (Grape)',
    'Gall Midge (Mango)',
    'Haunglongbing (Citrus greening) (Orange)',
    'Healthy (Cauliflower)',
    'Healthy (Cotton)',
    'Healthy (Jackfruit)',
    'Healthy (Mango)',
    'Healthy (Rice)',
    'Healthy (Sugarcane)',
    'Healthy Leaf (Pumpkin)',
    'Hispa (Rice)',
    'Late blight (Potato)',
    'Late blight (Tomato)',
    'Leaf Mold (Tomato)',
    'Leaf blight (Isariopsis Leaf Spot) (Grape)',
    'Leaf scorch (Strawberry)',
    'LeafBlast (Rice)',
    'Mosaic (Sugarcane)',
    'Mosaic Disease (Pumpkin)',
    'Northern Leaf Blight (Corn (maize))',
    'Powdery Mildew (Cotton)',
    'Powdery Mildew (Mango)',
    'Powdery Mildew (Pumpkin)',
    'Powdery mildew (Cherry (including sour))',
    'RedRot (Sugarcane)',
    'Rust (Sugarcane)',
    'Septoria leaf spot (Tomato)',
    'Sooty Mould (Mango)',
    'Spider mites Two-spotted spider mite (Tomato)',
    'Target Spot (Tomato)',
    'Target spot (Cotton)',
    'Tomato Yellow Leaf Curl Virus (Tomato)',
    'Tomato mosaic virus (Tomato)',
    'Unknown Disease',
    'Yellow (Sugarcane)',
    'healthy (Apple)',
    'healthy (Blueberry)',
    'healthy (Cherry (including sour))',
    'healthy (Corn (maize))',
    'healthy (Grape)',
    'healthy (Peach)',
    'healthy (Pepper, bell)',
    'healthy (Potato)',
    'healthy (Raspberry)',
    'healthy (Soybean)',
    'healthy (Strawberry)',
    'healthy (Tomato)',
]

UNKNOWN_CLASS = "Unknown Disease"


def _plant_from_label(label: str) -> str:
    if "(" in label and ")" in label:
        return label.rsplit("(", 1)[-1].rstrip(")")

    if label.lower().startswith("healthy"):
        return label.split(" ", 1)[-1]

    return "Unknown crop"


def _disease_from_label(label: str) -> str:
    if label == UNKNOWN_CLASS:
        return "Unclassified leaf condition"

    if label.lower().startswith("healthy"):
        return "Healthy"

    return label.rsplit("(", 1)[0].strip() if "(" in label else label


def _category(label: str) -> str:
    s = label.lower()

    if "healthy" in s:
        return "healthy"

    if any(k in s for k in ("virus", "mosaic", "greening")):
        return "viral"

    if any(k in s for k in (
        "aphid", "weevil", "midge", "hispa", "mite"
    )):
        return "insect"

    if any(k in s for k in ("bacterial", "canker")):
        return "bacterial"

    if any(k in s for k in ("algal", "sooty mould")):
        return "algal"

    if "rust" in s:
        return "rust"

    if "downy mildew" in s:
        return "downy_mildew"

    if "powdery mildew" in s:
        return "powdery_mildew"

    if any(k in s for k in (
        "blight", "blast", "spot", "rot", "scab",
        "anthracnose", "esca", "die back", "scorch"
    )):
        return "fungal_or_oomycete"

    return "other"


# ============================================================
# RECOVERY GUIDANCE TEMPLATES
# ============================================================

GUIDANCE = {

    "healthy": {
        "status": "Healthy",
        "severity": "None",
        "description": (
            "The model classified this leaf as healthy. "
            "Continue routine crop care and monitor new growth."
        ),
        "causes": [
            "No disease signature was assigned by the model."
        ],
        "symptoms": [
            "No target disease symptoms are expected; "
            "confirm by checking the whole plant."
        ],
        "organic_treatment": [
            "No disease treatment is required. Maintain clean "
            "cultivation and use well-decomposed compost according "
            "to soil needs."
        ],
        "chemical_treatment": [
            "No pesticide or fungicide is indicated for a healthy plant."
        ],
        "fertilizers": [
            "Base fertilizer choice and quantity on soil testing "
            "and crop growth stage; avoid excess nitrogen."
        ],
        "pesticides": [
            "Do not apply pesticides routinely without identifying a pest."
        ],
        "prevention": [
            "Use clean planting material, suitable spacing, balanced "
            "irrigation, field sanitation, and regular scouting."
        ]
    },

    "fungal_or_oomycete": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a leaf-disease class commonly "
            "associated with fungal or oomycete pathogens. "
            "Confirm symptoms on the plant before treatment."
        ),
        "causes": [
            "Potential fungal/oomycete infection; risk often increases "
            "with prolonged leaf wetness, humidity, infected residues, "
            "or splash dispersal."
        ],
        "symptoms": [
            "Depending on the named disease: leaf spots, lesions, "
            "blight, mould, rot, or premature yellowing/leaf drop."
        ],
        "organic_treatment": [
            "Remove badly affected leaves where practical and dispose "
            "of them away from the crop; do not compost diseased material "
            "unless composting is properly managed.",
            "Improve airflow and avoid overhead irrigation; "
            "water near the soil in the morning.",
            "A locally registered biological product may be considered "
            "after confirming the pathogen and checking crop-label directions."
        ],
        "chemical_treatment": [
            "There is no single fungicide suitable for every disease "
            "in this group. Confirm the diagnosis and use only a locally "
            "registered product labelled for this crop and disease; "
            "follow the label, pre-harvest interval, protective-equipment "
            "instructions, and resistance-management guidance."
        ],
        "fertilizers": [
            "Maintain balanced nutrition based on soil testing. "
            "Fertilizer does not cure an established infection."
        ],
        "pesticides": [
            "Insecticides are not a treatment for fungal or oomycete "
            "diseases unless a separate insect pest is confirmed."
        ],
        "prevention": [
            "Remove crop residues and volunteer host plants where appropriate.",
            "Use healthy seed/planting material and resistant varieties when available.",
            "Maintain recommended spacing, drainage, and irrigation practices; scout regularly."
        ]
    },

    "bacterial": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a bacterial-disease class. "
            "Bacterial symptoms can resemble fungal injury or abiotic "
            "damage, so confirm before applying treatments."
        ),
        "causes": [
            "Potential bacterial infection spread by rain splash, "
            "contaminated tools, infected planting material, or handling; "
            "entry may occur through wounds or natural openings."
        ],
        "symptoms": [
            "Possible water-soaked or angular leaf spots, yellow halos, "
            "blight, ooze, or cankers depending on the crop and disease."
        ],
        "organic_treatment": [
            "Remove severely infected plant parts when feasible "
            "and avoid handling plants while wet.",
            "Disinfect pruning tools between plants with an appropriate tool disinfectant.",
            "Reduce leaf wetness and prevent irrigation water from splashing between plants."
        ],
        "chemical_treatment": [
            "Copper-based bactericides are used for some crop/disease "
            "combinations but may cause phytotoxicity and may not control "
            "established infections. Use only if locally registered and "
            "label-approved for this crop and disease; obtain local agronomic advice."
        ],
        "fertilizers": [
            "Maintain balanced nutrition based on soil testing; "
            "avoid excessive nitrogen and do not use fertilizer as a disease cure."
        ],
        "pesticides": [
            "Do not use insecticides unless a vector or separate insect pest is confirmed."
        ],
        "prevention": [
            "Use certified disease-free seed and planting material.",
            "Sanitize tools, trays, and equipment; avoid working in wet foliage.",
            "Remove crop debris and manage volunteer host plants."
        ]
    },

    "viral": {
        "status": "Diseased",
        "severity": "High",
        "description": (
            "The model detected a viral-disease class. Plant viruses "
            "generally have no curative pesticide treatment; early "
            "containment and vector management are important."
        ),
        "causes": [
            "Potential plant-virus infection; spread may occur through "
            "insect vectors, infected planting material, sap, or "
            "contaminated tools depending on the virus."
        ],
        "symptoms": [
            "Possible mosaic or mottling, yellowing, leaf curling, "
            "distortion, stunting, or reduced growth; symptoms vary "
            "by virus and crop."
        ],
        "organic_treatment": [
            "There is no reliable organic spray that cures a virus-infected plant.",
            "Mark and isolate suspect plants; remove severely symptomatic "
            "plants when advised by local crop specialists.",
            "Clean hands and tools between plants and avoid moving sap "
            "from suspect to healthy plants."
        ],
        "chemical_treatment": [
            "No fungicide or bactericide cures a plant virus. "
            "Vector-control products may reduce spread for some viruses "
            "but must be selected for the confirmed vector and crop, "
            "and used only according to local labels."
        ],
        "fertilizers": [
            "Maintain normal balanced nutrition to reduce additional "
            "plant stress; fertilizer does not eliminate the virus."
        ],
        "pesticides": [
            "Scout for the relevant vector (for example aphids or whiteflies) "
            "and use integrated pest management; do not assume a vector "
            "from the image prediction alone."
        ],
        "prevention": [
            "Use certified virus-free seed or planting material and resistant varieties where available.",
            "Control volunteer host plants and weeds that may harbour vectors or viruses.",
            "Disinfect tools and monitor vector populations."
        ]
    },

    "insect": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a class associated with insect or mite damage. "
            "Confirm the pest by inspecting leaf undersides and growing points."
        ),
        "causes": [
            "Feeding or injury by an insect or mite; pest pressure can be "
            "affected by weather, crop stage, and nearby host plants."
        ],
        "symptoms": [
            "Possible feeding marks, stippling, leaf curling, scraping, "
            "holes, webbing, galls, or damaged growing points depending on the pest."
        ],
        "organic_treatment": [
            "Inspect several plants and the undersides of leaves to confirm the pest and its life stage.",
            "For suitable soft-bodied pests, a labelled insecticidal soap "
            "or horticultural oil may help; test a small area first and "
            "avoid heat-stressed plants, pollinators, and beneficial insects.",
            "Remove heavily infested plant parts where practical."
        ],
        "chemical_treatment": [
            "Use an insecticide/miticide only after confirming the pest "
            "and checking that the product is registered for this crop "
            "and pest. Follow label directions, rotate modes of action "
            "where applicable, and protect pollinators."
        ],
        "fertilizers": [
            "Avoid excessive nitrogen, which can encourage soft growth "
            "and some sap-feeding pests; follow soil-test recommendations."
        ],
        "pesticides": [
            "Use integrated pest management: monitoring, conservation "
            "of natural enemies, physical removal, and a registered "
            "selective product only when thresholds justify treatment."
        ],
        "prevention": [
            "Scout regularly, especially leaf undersides and tender growth.",
            "Remove heavily infested weeds/alternate hosts where appropriate.",
            "Use clean planting material and conserve beneficial insects."
        ]
    },

    "rust": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a rust-disease class, commonly associated "
            "with powdery orange, brown, or reddish spore pustules. "
            "Confirm the crop and pathogen."
        ),
        "causes": [
            "Potential rust fungus; spores may spread by wind and infection "
            "is influenced by crop susceptibility and weather."
        ],
        "symptoms": [
            "Possible orange, yellow, reddish-brown, or dark powdery pustules "
            "on leaves or stems, sometimes followed by yellowing and leaf drying."
        ],
        "organic_treatment": [
            "Remove heavily affected leaves only where practical and avoid spreading spores during handling.",
            "Maintain airflow and monitor nearby plants; resistant cultivars "
            "are often the most reliable preventive option."
        ],
        "chemical_treatment": [
            "If treatment is warranted, use only a fungicide registered "
            "for the specific crop and rust disease locally. Confirm "
            "the disease first and follow label and resistance-management directions."
        ],
        "fertilizers": [
            "Maintain balanced nutrition based on soil testing; avoid excess nitrogen."
        ],
        "pesticides": [
            "Insecticides do not control rust fungi."
        ],
        "prevention": [
            "Use resistant varieties where available, remove volunteer hosts where recommended, and scout early for pustules."
        ]
    },

    "downy_mildew": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a downy-mildew class, generally associated "
            "with oomycete pathogens and prolonged moisture."
        ),
        "causes": [
            "Potential oomycete infection favoured by high humidity, "
            "leaf wetness, and poor air movement."
        ],
        "symptoms": [
            "Possible yellow or angular lesions on upper leaf surfaces "
            "with grey, purple, or downy growth beneath leaves."
        ],
        "organic_treatment": [
            "Remove badly affected foliage and dispose of it safely.",
            "Improve spacing and airflow, avoid overhead irrigation, and water early in the day."
        ],
        "chemical_treatment": [
            "Downy mildew requires products specifically labelled for oomycetes; "
            "ordinary powdery-mildew products may not work. Confirm locally "
            "and follow registered product labels."
        ],
        "fertilizers": [
            "Maintain balanced nutrition; fertilizer does not cure downy mildew."
        ],
        "pesticides": [
            "Insecticides are not a treatment for downy mildew."
        ],
        "prevention": [
            "Use resistant varieties where available, manage humidity and leaf wetness, and remove infected residues."
        ]
    },

    "powdery_mildew": {
        "status": "Diseased",
        "severity": "Medium",
        "description": (
            "The model detected a powdery-mildew class, commonly associated "
            "with white powder-like fungal growth on foliage."
        ),
        "causes": [
            "Potential powdery mildew infection; dense canopy and susceptible "
            "varieties can increase risk, although free water is not always "
            "required for infection."
        ],
        "symptoms": [
            "White or grey powdery patches on leaf surfaces, leaf distortion, "
            "yellowing, and premature leaf drop in severe cases."
        ],
        "organic_treatment": [
            "Remove heavily infected leaves where practical and improve airflow.",
            "A locally approved horticultural or biological product may be "
            "considered after confirming the disease; test for crop sensitivity "
            "and follow the label."
        ],
        "chemical_treatment": [
            "Use only a fungicide registered for powdery mildew on the specific "
            "crop. Rotate modes of action as directed on the label and avoid "
            "repeated use of the same group."
        ],
        "fertilizers": [
            "Avoid excessive nitrogen and maintain balanced soil-test-based nutrition."
        ],
        "pesticides": [
            "Insecticides do not control powdery mildew."
        ],
        "prevention": [
            "Use resistant varieties where available, maintain spacing, remove infected residues, and scout new growth."
        ]
    },

    "algal": {
        "status": "Diseased",
        "severity": "Low to Medium",
        "description": (
            "The model detected an algal or sooty-mould-like leaf condition. "
            "The underlying cause should be confirmed; sooty mould may grow "
            "on insect honeydew."
        ),
        "causes": [
            "Possible algal leaf colonization favoured by wet, humid conditions, "
            "or sooty mould growing on honeydew produced by sap-feeding insects."
        ],
        "symptoms": [
            "Possible green, orange, brown, or dark superficial patches "
            "or coating on leaf surfaces."
        ],
        "organic_treatment": [
            "Improve canopy ventilation and reduce prolonged leaf wetness.",
            "If a sticky honeydew source is present, identify and manage "
            "the responsible sap-feeding insect using integrated pest management."
        ],
        "chemical_treatment": [
            "Do not apply a fungicide solely from this image label. Confirm "
            "whether the problem is an alga, fungus, or honeydew-associated "
            "mould and consult local crop guidance."
        ],
        "fertilizers": [
            "Maintain balanced nutrition; fertilizer is not a direct treatment."
        ],
        "pesticides": [
            "Only consider a registered selective product if the underlying insect pest is confirmed."
        ],
        "prevention": [
            "Prune for airflow where appropriate, avoid excessive shade and "
            "leaf wetness, and monitor for scale insects, aphids, and other honeydew producers."
        ]
    },

    "other": {
        "status": "Needs review",
        "severity": "Undetermined",
        "description": (
            "The model returned this class, but image classification alone "
            "is insufficient to establish the precise cause or treatment."
        ),
        "causes": [
            "The cause may be biological, environmental, nutritional, "
            "or physical; field confirmation is needed."
        ],
        "symptoms": [
            "Compare the whole plant, both leaf surfaces, new growth, "
            "and surrounding plants before deciding on a diagnosis."
        ],
        "organic_treatment": [
            "Remove only clearly dead or severely affected material; "
            "avoid broad treatments until the cause is identified.",
            "Check irrigation, drainage, recent spray history, and nutrient conditions."
        ],
        "chemical_treatment": [
            "No chemical treatment is recommended until the cause is "
            "confirmed by a qualified crop specialist."
        ],
        "fertilizers": [
            "Use soil or tissue testing before correcting suspected nutrient deficiencies."
        ],
        "pesticides": [
            "Do not apply pesticides without confirming a target pest or pathogen."
        ],
        "prevention": [
            "Maintain sanitation, balanced irrigation, suitable spacing, and regular monitoring."
        ]
    },

    "unknown": {
        "status": "Uncertain",
        "severity": "Undetermined",
        "description": (
            "The model classified the image as Unknown Disease. "
            "No specific disease or recovery treatment can be safely inferred."
        ),
        "causes": [
            "Unrecognized disease, pest damage, nutrient disorder, chemical "
            "injury, environmental stress, or an image outside the training classes."
        ],
        "symptoms": [
            "Not established. Obtain clear images of both leaf surfaces and the whole plant."
        ],
        "organic_treatment": [
            "Do not apply a disease-specific treatment yet. Isolate suspect "
            "planting material if a contagious disease is plausible and seek local diagnosis."
        ],
        "chemical_treatment": [
            "No chemical treatment recommended without diagnosis."
        ],
        "fertilizers": [
            "Do not add fertilizer as a diagnostic guess; use soil testing if nutrient stress is suspected."
        ],
        "pesticides": [
            "Do not apply pesticides without identifying a pest."
        ],
        "prevention": [
            "Take clear photographs, note crop variety and symptom progression, "
            "and consult a local agricultural extension officer or plant clinic."
        ]
    }
}


# ============================================================
# BUILD THE 71 CLASS DATABASE
# ============================================================

def _build_entry(label: str) -> dict:
    category = _category(label)
    plant = _plant_from_label(label)
    disease = _disease_from_label(label)

    template = GUIDANCE.get(category, GUIDANCE["other"]).copy()

    # Copy lists so callers cannot mutate shared templates.
    for field, value in template.items():
        if isinstance(value, list):
            template[field] = value.copy()

    if category == "healthy":
        template["severity"] = "None"

    elif category == "unknown":
        template["severity"] = "Undetermined"

    template.update({
        "plant_name": plant,
        "disease_name": disease,
        "scientific_name": (
            "Not specified in the model label; verify with a crop specialist."
        ),
        "model_class": label,
        "guidance_note": (
            "General first-response guidance. Confirm the diagnosis "
            "and local crop recommendations before treatment."
        )
    })

    return template


PLANT_PATHOLOGY_DB: Dict[str, dict] = {
    label: _build_entry(label)
    for label in CLASSES_LIST
}


# Compatibility alias for code that expects the previous fallback key.
PLANT_PATHOLOGY_DB["Unknown_Disease"] = PLANT_PATHOLOGY_DB[UNKNOWN_CLASS]


def get_pathology_details(model_class: str) -> dict:
    """Return guidance for an exact Keras class label, or unknown fallback."""
    return PLANT_PATHOLOGY_DB.get(
        model_class,
        PLANT_PATHOLOGY_DB[UNKNOWN_CLASS]
    )


# Fail fast if someone accidentally changes the model label list.
assert len(CLASSES_LIST) == 71, (
    f"Expected 71 model classes, found {len(CLASSES_LIST)}"
)

assert len(set(CLASSES_LIST)) == 71, (
    "Duplicate model class labels detected"
)
