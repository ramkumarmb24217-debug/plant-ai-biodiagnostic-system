
import cv2
import numpy as np
import tensorflow as tf
import base64
from io import BytesIO
from PIL import Image


class KerasGradCAM:
    """
    TensorFlow/Keras Grad-CAM implementation.
    Uses gradients and feature activations from the trained CNN.
    """

    def __init__(self, model, target_layer_name="activation_8"):
        self.model = model

        try:
            self.target_layer = model.get_layer(target_layer_name)
        except ValueError as exc:
            raise ValueError(
                f"Grad-CAM layer '{target_layer_name}' not found."
            ) from exc

        self.grad_model = tf.keras.Model(
            inputs=model.inputs,
            outputs=[
                self.target_layer.output,
                model.outputs[0]
            ]
        )

    def generate_heatmap_overlay(
        self,
        input_array,
        target_class_idx,
        original_rgb
    ):
        """
        Generate a Grad-CAM overlay and return a Base64 JPEG data URI.
        input_array: float32 array with shape (1, 224, 224, 3)
        original_rgb: original RGB image as a NumPy array.
        """

        try:
            input_tensor = tf.convert_to_tensor(
                input_array,
                dtype=tf.float32
            )

            with tf.GradientTape() as tape:
                activations, predictions = self.grad_model(
                    input_tensor,
                    training=False
                )

                target_score = predictions[
                    0, target_class_idx
                ]

            gradients = tape.gradient(
                target_score,
                activations
            )

            if gradients is None:
                return self._fallback(original_rgb)

            # Global average pooling of gradients
            weights = tf.reduce_mean(
                gradients,
                axis=(1, 2)
            )

            # Weighted combination of feature maps
            # Weighted combination of feature maps
            cam = tf.reduce_sum(
                activations * weights[:, None, None, :],
                axis=-1
            )

# Remove batch dimension and convert to float32
            cam = np.asarray(
                cam[0].numpy(),
                dtype=np.float32
            )

# Validate heatmap dimensions
            if cam.ndim != 2 or cam.size == 0:
                raise ValueError(f"Invalid CAM shape: {cam.shape}")

            if not np.all(np.isfinite(cam)):
                raise ValueError("CAM contains NaN or infinite values.")

# Apply ReLU
            cam = np.maximum(cam, 0)

            max_value = float(np.max(cam))

            if max_value <= 0:
                return self._fallback(original_rgb)

# Normalize
            cam=cam/max_value
            cam = np.power(cam, 0.7)
            cam = np.clip(cam, 0, 1)
            

            # Resize to original image dimensions
            height, width = original_rgb.shape[:2]
            cam_resized = cv2.resize(
                cam.astype(np.float32),
                (int(width), int(height)),
                interpolation=cv2.INTER_LINEAR
            )

            # Generate JET heatmap
            heatmap_uint8 = np.uint8(
                255 * cam_resized
            )

            heatmap_bgr = cv2.applyColorMap(
                heatmap_uint8,
                cv2.COLORMAP_JET
            )

            heatmap_rgb = cv2.cvtColor(
                heatmap_bgr,
                cv2.COLOR_BGR2RGB
            )

            # Blend heatmap and original image
            original_rgb = np.asarray(
                original_rgb,
                dtype=np.uint8
            )

            overlay_rgb = cv2.addWeighted(
                original_rgb,
                0.55,
                heatmap_rgb,
                0.45,
                0
            )

            return self._to_base64(overlay_rgb)

        except Exception as exc:
            print(f"[Grad-CAM Warning] {exc}")
            return self._fallback(original_rgb)

    def _fallback(self, original_rgb):
        return self._to_base64(original_rgb)

    def _to_base64(self, rgb_image):
        pil_image = Image.fromarray(
            np.asarray(rgb_image, dtype=np.uint8)
        )

        buffered = BytesIO()
        pil_image.save(
            buffered,
            format="JPEG",
            quality=85
        )

        encoded = base64.b64encode(
            buffered.getvalue()
        ).decode("utf-8")

        return f"data:image/jpeg;base64,{encoded}"
