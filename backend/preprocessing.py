
import numpy as np
from PIL import Image


IMG_SIZE = (224, 224)


def preprocess_image_pipeline(pil_image: Image.Image, target_size=IMG_SIZE):
    """
    Preprocessing pipeline matching the PlantAI Keras inference workflow.

    1. Convert image to RGB.
    2. Resize to 224 x 224.
    3. Convert to float32 NumPy array.
    4. Preserve pixel values in the 0-255 range.
    5. Add batch dimension.

    No ImageNet normalization or PyTorch transformations.
    """

    if not isinstance(pil_image, Image.Image):
        raise TypeError("Input must be a PIL Image.")

    # Preserve original RGB image for visualization
    original_rgb = np.array(pil_image.convert("RGB"))

    # Resize using bilinear interpolation
    resized_image = pil_image.convert("RGB").resize(
        target_size,
        Image.Resampling.BILINEAR
    )

    # Convert to NumPy float32 without normalization
    image_array = np.asarray(
        resized_image,
        dtype=np.float32
    )

    # Add batch dimension: (1, 224, 224, 3)
    input_array = np.expand_dims(image_array, axis=0)

    return {
        "input_array": input_array,
        "enhanced_rgb": original_rgb,
        "is_leaf": None,
        "leaf_ratio": None
    }
def calculate_severity_score(disease_name: str, confidence_score: float) -> float:
      """
      Calculate disease severity based on diagnosis confidence and known severity
      """
      # Define severity thresholds based on disease name
      severity_map = {
          "early_blight": 0.3,
          "late_blight": 0.7,
          "leaf_mosaic_virus": 0.5,
          "rust": 0.4,
          "powdery_mildew": 0.3,
          "bacterial_spot": 0.6,
          "target_spot": 0.4,
          "septoria_leaf_spot": 0.5,
          "spider_mites": 0.8,
          "harvesting_rot": 0.9
      }

      # Get base severity from disease name
      base_severity = severity_map.get(disease_name.lower(), 0.5)

      # Adjust based on confidence (lower confidence = higher severity)
      confidence_adjustment = (1.0 - confidence_score) * 0.3

      return min(1.0, base_severity + confidence_adjustment)
def get_treatment_recommendation(disease_name: str) -> str:
      """Return treatment recommendations based on disease"""
      recommendations = {
          "early_blight": "Apply copper-based fungicide and prune affected leaves",
          "late_blight": "Use systemic fungicide and remove severely infected plants",
          "leaf_mosaic_virus": "Remove infected plants immediately, avoid overhead watering",
          "rust": "Apply neem oil spray and increase air circulation",
          "powdery_mildew": "Treat with sulfur-based fungicide and avoid dense planting",
          "bacterial_spot": "Apply copper spray and remove affected foliage",
          "target_spot": "Use organic fungicide and avoid overhead irrigation",
          "septoria_leaf_spot": "Apply copper spray and remove lower leaves",
          "spider_mites": "Spray with insecticidal soap and increase humidity",
          "harvesting_rot": "Improve drainage and avoid waterlogging"
      }

      return recommendations.get(disease_name.lower(), "Monitor plant health and maintain good cultural practices")

