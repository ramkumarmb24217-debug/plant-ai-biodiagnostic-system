
import time
from typing import Dict, Any

import numpy as np
import tensorflow as tf

from backend.class_names import CLASS_NAMES
from backend.pathology_db import PLANT_PATHOLOGY_DB
from backend.preprocessing import preprocess_image_pipeline
from backend.gradcam import KerasGradCAM


class PlantDiseaseClassifier:
    """
    PlantAI classifier using the trained 71-class Keras CNN.
    """

    def __init__(self, architecture: str = "keras_cnn"):
        self.architecture = architecture
        self.class_names = CLASS_NAMES
        self.num_classes = len(self.class_names)

        model_path = "backend/plant_disease_model.keras"

        print("[*] Loading trained PlantAI Keras model...")

        self.model = tf.keras.models.load_model(
            model_path,
            compile=False
        )

        if self.model.output_shape[-1] != self.num_classes:
            raise ValueError(
                f"Model outputs {self.model.output_shape[-1]} classes, "
                f"but class_names.py contains {self.num_classes}."
            )

        if tuple(self.model.input_shape[1:]) != (224, 224, 3):
            raise ValueError(
                f"Unexpected model input shape: {self.model.input_shape}"
            )

        self.grad_cam = KerasGradCAM(
            self.model,
            target_layer_name="activation_8"
        )

        print(
            f"[+] PlantAI Keras model ready: "
            f"{self.num_classes} classes."
        )
    
    def _is_plant_image(self, pil_image):
        import cv2

        image = np.array(pil_image.convert("RGB"))
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

        vegetation_mask = cv2.inRange(
            hsv,
            np.array([25, 35, 25]),
            np.array([100, 255, 255])
        )

        vegetation_ratio = (
            np.count_nonzero(vegetation_mask)
            / vegetation_mask.size
        )

        print(
            f"[IMAGE VALIDATION] Vegetation ratio: "
            f"{vegetation_ratio:.3f}"
        )

        return vegetation_ratio >= 0.12


    def _get_pathology_details(self, class_name: str) -> Dict[str, Any]:
        """
        Retrieve matching database information.
        Use safe fallback details when a class is not in the database.
        """

        details = PLANT_PATHOLOGY_DB.get(class_name)

        if details is None:
            details = {
                "plant_name": self._extract_plant_name(class_name),
                "disease_name": self._extract_disease_name(class_name),
                "scientific_name": "Not available",
                "status": "Requires further assessment",
                "severity": "Unknown",
                "description": (
                    "The trained model identified this class, but "
                    "detailed pathology information is not yet "
                    "available in the PlantAI database."
                ),
                "causes": [],
                "symptoms": [],
                "organic_treatment": [],
                "chemical_treatment": [],
                "fertilizers": [],
                "pesticides": [],
                "prevention": []
            }

        return details

    @staticmethod
    def _extract_plant_name(class_name: str) -> str:
        if "(" in class_name and ")" in class_name:
            return class_name.rsplit("(", 1)[-1].rstrip(")")
        return "Unknown plant"

    @staticmethod
    def _extract_disease_name(class_name: str) -> str:
        if "(" in class_name:
            return class_name.rsplit("(", 1)[0].strip()
        return class_name

    @staticmethod
    def _get_probabilities(raw_output: np.ndarray) -> np.ndarray:
        """
        Return probabilities without artificially modifying scores.
        Supports either softmax probabilities or raw logits.
        """

        scores = np.asarray(raw_output, dtype=np.float64).reshape(-1)

        if not np.all(np.isfinite(scores)):
            raise ValueError("Model produced invalid prediction values.")

        if (
            np.all(scores >= 0)
            and np.all(scores <= 1)
            and np.isclose(np.sum(scores), 1.0, atol=1e-3)
        ):
            return scores

        # Apply softmax only when model output is logits.
        scores = scores - np.max(scores)
        exp_scores = np.exp(scores)
        return exp_scores / np.sum(exp_scores)

    def _estimate_leaf_health_score(self, pil_image):
        """
        Estimate visual greenness of the leaf.
        This is a heuristic score, not a clinical recovery measurement.
        """
        import cv2

        image = np.array(pil_image.convert("RGB"))
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

        # Identify green and yellow-green vegetation
        vegetation_mask = cv2.inRange(
            hsv,
            np.array([15, 35, 25]),
            np.array([100, 255, 255])
        )

        # Identify green pixels
        green_mask = cv2.inRange(
            hsv,
            np.array([35, 35, 25]),
            np.array([85, 255, 255])
        )

        vegetation_pixels = np.count_nonzero(vegetation_mask)

        if vegetation_pixels == 0:
            return 0.0

        green_pixels = np.count_nonzero(
            cv2.bitwise_and(green_mask, vegetation_mask)
        )

        health_score = (
            green_pixels / vegetation_pixels
        ) * 100

        return round(float(health_score), 2)

    def predict(
        self,
        pil_image,
        filename: str = ""
    ) -> Dict[str, Any]:

        start_time = time.time()

# Reject obvious non-plant images before classification.
        if not self._is_plant_image(pil_image):
            return {
                "is_confident": False,
                "raw_class": "Unknown Disease",
                "disease_name": "Unknown Disease",
                "plant_name": "Unknown",
                "confidence_score": 0.0,
                "threshold": 45.0,
                "status": "Unknown Image",
                "severity": "Unknown",
                "description": (
                    "The uploaded image does not meet the "
                    "initial plant-image screening criteria. "
                    "Please upload a clear plant leaf image."
                ),
                "top3_predictions": [],
                "gradcam_heatmap": None,
                "status_code": "UNKNOWN_IMAGE",
                "message": "Image rejected by plant-image screening."
            }

        

        # 1. Preprocess image exactly as in the training notebook.
        prep_result = preprocess_image_pipeline(pil_image)

        input_array = prep_result["input_array"]
        enhanced_rgb = prep_result["enhanced_rgb"]

        # 2. Actual trained Keras model prediction.
        raw_output = self.model.predict(
            input_array,
            verbose=0
        )[0]

        probabilities = self._get_probabilities(raw_output)

        if len(probabilities) != self.num_classes:
            raise ValueError(
                "Prediction output does not match the 71 class names."
            )

        # 3. Get top three actual model predictions.
        sorted_indices = np.argsort(probabilities)[::-1]
        top_indices = sorted_indices[:3]

        top1_idx = int(top_indices[0])
        predicted_class = self.class_names[top1_idx]
        top1_prob = float(probabilities[top1_idx])

        confidence_pct = round(top1_prob * 100, 2)

        top3_predictions = []

        for idx in top_indices:
            class_name = self.class_names[int(idx)]
            class_details = self._get_pathology_details(class_name)

            top3_predictions.append({
                "class": str(
                    class_details.get("disease_name", class_name)
                ),
                "raw_class": class_name,
                "confidence": round(
                    float(probabilities[int(idx)]) * 100,
                    2
                )
            })

        # 4. Generate Keras Grad-CAM.
        gradcam_overlay_base64 = (
            self.grad_cam.generate_heatmap_overlay(
                input_array=input_array,
                target_class_idx=top1_idx,
                original_rgb=enhanced_rgb
            )
        )

        # 5. Retrieve pathology report.
        pathology_details = self._get_pathology_details(
            predicted_class
        )

        inference_time_ms = round(
            (time.time() - start_time) * 1000,
            2
        )

        # The notebook used 0.45 as its sample prediction threshold.
        confidence_threshold = 45.0
        is_confident = confidence_pct >= confidence_threshold

        response = {
            "is_confident": bool(is_confident),
            "health_score": self._estimate_leaf_health_score(pil_image),
            "raw_class": str(predicted_class),
            "confidence_score": float(confidence_pct),
            "threshold": float(confidence_threshold),
            "is_leaf_detected": None,
            "inference_time_ms": float(inference_time_ms),
            "plant_name": str(
                pathology_details.get(
                    "plant_name",
                    self._extract_plant_name(predicted_class)
                )
            ),
            "disease_name": str(
                pathology_details.get(
                    "disease_name",
                    self._extract_disease_name(predicted_class)
                )
            ),
            "scientific_name": str(
                pathology_details.get("scientific_name", "Not available")
            ),
            "status": str(
                pathology_details.get(
                    "status",
                    "Requires further assessment"
                )
            ),
            "severity": str(
                pathology_details.get("severity", "Unknown")
            ),
            "description": str(
                pathology_details.get(
                    "description",
                    "No detailed pathology report available."
                )
            ),
            "causes": pathology_details.get("causes", []),
            "symptoms": pathology_details.get("symptoms", []),
            "organic_treatment": pathology_details.get(
                "organic_treatment", []
            ),
            "chemical_treatment": pathology_details.get(
                "chemical_treatment", []
            ),
            "fertilizers": pathology_details.get("fertilizers", []),
            "pesticides": pathology_details.get("pesticides", []),
            "prevention": pathology_details.get("prevention", []),
            "top3_predictions": top3_predictions,
            "gradcam_heatmap": gradcam_overlay_base64
        }

        if not is_confident:
            response["status_code"] = "LOW_CONFIDENCE"
            response["message"] = (
                "The model prediction confidence is below the "
                "configured threshold. Please upload a clearer "
                "plant leaf image."
            )
        else:
            response["status_code"] = "SUCCESS"
            response["message"] = (
                "The model generated a prediction. "
                "Please verify the result before treatment."
            )

        return response

def _is_plant_image(self, pil_image):
    """
    Conservative visual screening for obvious non-plant images.
    This is a heuristic, not a guaranteed leaf detector.
    """
    import cv2

    image = np.array(pil_image.convert("RGB"))
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

    # Green and yellow-green vegetation pixels
    vegetation_mask = cv2.inRange(
        hsv,
        np.array([25, 35, 25]),
        np.array([100, 255, 255])
    )

    vegetation_ratio = np.count_nonzero(
        vegetation_mask
    ) / vegetation_mask.size

    print(
        f"[IMAGE VALIDATION] "
        f"Vegetation ratio: {vegetation_ratio:.3f}"
    )

    # Initial conservative screening threshold.
    return vegetation_ratio >= 0.12
