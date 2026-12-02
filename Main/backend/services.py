import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications.resnet import preprocess_input
from tensorflow.keras.models import load_model

# Path to the trained ResNet50 classification model
MODEL_PATH = os.path.join(
    os.path.dirname(__file__), "models", "ResNet50_Final.keras"
)

# Paths for OpenCV Haar Cascade models
FACE_CASCADE_PATH = os.path.join(
    cv2.data.haarcascades, "haarcascade_frontalface_default.xml"
)
PROFILE_CASCADE_PATH = os.path.join(
    cv2.data.haarcascades, "haarcascade_profileface.xml"
)
ALT_CASCADE_PATH = os.path.join(
    cv2.data.haarcascades, "haarcascade_frontalface_alt.xml"
)
ALT2_CASCADE_PATH = os.path.join(
    cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml"
)

# Global lazy-loaded singletons
_MODEL = None
_CASCADES = None


def get_model():
    """Lazy-loads and returns the trained ResNet50 model."""
    global _MODEL
    if _MODEL is None:
        if os.path.exists(MODEL_PATH):
            print(f"Loading real AI model from {MODEL_PATH}...")
            _MODEL = load_model(MODEL_PATH, compile=False)
        else:
            print(
                f"Warning: Trained model not found at {MODEL_PATH}. "
                "Using fallback logic."
            )
    return _MODEL


def get_face_cascades() -> list:
    """Lazy-loads and returns all available OpenCV face cascade classifiers."""
    global _CASCADES
    if _CASCADES is None:
        _CASCADES = []
        cascade_paths = [
            FACE_CASCADE_PATH,
            ALT_CASCADE_PATH,
            ALT2_CASCADE_PATH,
            PROFILE_CASCADE_PATH,
        ]
        for path in cascade_paths:
            if os.path.exists(path):
                cascade = cv2.CascadeClassifier(path)
                if not cascade.empty():
                    _CASCADES.append(cascade)
    return _CASCADES


def crop_center(image: np.ndarray, crop_fraction: float = 0.6) -> np.ndarray:
    """Crops the central region of the image to analyze only the soil,

    excluding hands, fingers, or background borders.
    """
    h, w, _ = image.shape
    start_x = int(w * ((1 - crop_fraction) / 2))
    start_y = int(h * ((1 - crop_fraction) / 2))
    end_x = start_x + int(w * crop_fraction)
    end_y = start_y + int(h * crop_fraction)
    return image[start_y:end_y, start_x:end_x]
def _local_std_map(gray: np.ndarray, ksize: int = 9) -> np.ndarray:
    """Computes per-pixel local standard deviation over a ksize x ksize window.

    Used to measure fine-grained, particle-level intensity variation —
    the signature of granular soil versus a locally uniform surface
    (wall, bedsheet, table) even if that surface has some macro texture.
    """
    gray_f = gray.astype(np.float32)
    mean = cv2.blur(gray_f, (ksize, ksize))
    mean_sq = cv2.blur(gray_f * gray_f, (ksize, ksize))
    variance = np.maximum(mean_sq - mean * mean, 0.0)
    return np.sqrt(variance)


def _hue_entropy(hsv: np.ndarray, mask: np.ndarray, bins: int = 30) -> float:
    """Shannon entropy (bits) of the hue distribution within masked pixels.

    Soil samples typically show a spread of tones (organic matter, mineral
    content, small stones). A painted wall, bedsheet, or table is close to
    a single dominant hue and produces low entropy even if its overall
    color falls inside the soil hue range.
    """
    hue_vals = hsv[:, :, 0][mask > 0]
    if hue_vals.size < 50:
        return 0.0
    hist, _ = np.histogram(hue_vals, bins=bins, range=(0, 180))
    p = hist.astype(np.float64)
    p = p[p > 0] / p.sum()
    return float(-np.sum(p * np.log2(p)))

def contains_face(image: np.ndarray) -> bool:
    """Uses pre-trained OpenCV Haar Cascades to reliably detect human faces.

    FIXED: The original implementation used tiny minSize=(40,40) boxes with a
    low minNeighbors=4, which caused Haar cascades to fire constantly on
    granular soil texture (false positives are a well-known Haar cascade
    weakness on textured/grainy surfaces). It then tried to "verify" those
    boxes using YCrCb skin-tone chrominance, but brown soil and human skin
    occupy almost the same chrominance range, so that check never actually
    rejected the false positives (skin_ratio came back ~1.00 on pure soil).

    This version instead requires a candidate face region to be BOTH:
      1. Reasonably large relative to the image (real faces in close-up
         sample photos are not tiny 40px specks), and
      2. Confirmed by a stricter minNeighbors threshold (fewer spurious hits).
    The unreliable skin-chrominance verification step has been dropped since
    it cannot distinguish skin from soil.
    """
    cascades = get_face_cascades()
    if not cascades:
        return False

    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_eq = cv2.equalizeHist(gray)

    min_dim = min(w, h)
    min_size = (int(min_dim * 0.15), int(min_dim * 0.15))
    min_area_ratio = 0.03  # a real face should occupy at least ~3% of the frame

    for cascade in cascades:
        faces = cascade.detectMultiScale(
            gray_eq, scaleFactor=1.1, minNeighbors=8, minSize=min_size
        )
        for x, y, fw, fh in faces:
            area_ratio = (fw * fh) / (w * h)
            if area_ratio >= min_area_ratio:
                print(
                    f"[FACE DETECTED] Human face rejected (box area ratio: {area_ratio:.2f})"
                )
                return True

    return False


def is_soil(image: np.ndarray) -> bool:
    """Validates if the image contains a natural soil sample.

    Uses a weighted scoring system over five signals rather than requiring
    all of them simultaneously — real soil photos vary (dry/wet, sandy/dark,
    lighting), so a rigid AND-of-everything rejects valid soil whenever a
    single metric dips slightly. Non-soil surfaces (walls, bedsheets, tables)
    reliably score low across MOST signals at once, so a score threshold
    still filters them out.
    """
    if contains_face(image):
        print("[VALIDATION] Human face detected! Rejecting face image.")
        return False

    soil_region = crop_center(image, crop_fraction=0.75)
    total_pixels = soil_region.shape[0] * soil_region.shape[1]

    hsv = cv2.cvtColor(soil_region, cv2.COLOR_BGR2HSV)
    mask1 = cv2.inRange(hsv, (5, 20, 12), (35, 255, 220))
    mask2 = cv2.inRange(hsv, (160, 20, 12), (180, 255, 220))
    soil_mask = cv2.bitwise_or(mask1, mask2)
    soil_pixel_ratio = np.sum(soil_mask > 0) / total_pixels

    gray = cv2.cvtColor(soil_region, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    edges = cv2.Canny(gray, 30, 100)
    edge_ratio = np.sum(edges > 0) / total_pixels

    local_std_map = _local_std_map(gray, ksize=9)
    mean_local_std = float(np.mean(local_std_map))

    hue_entropy = _hue_entropy(hsv, soil_mask, bins=30)

    # Individual pass/fail at more lenient thresholds
    color_ok = soil_pixel_ratio >= 0.20
    laplacian_ok = laplacian_var >= 40.0
    edge_ok = edge_ratio >= 0.01
    heterogeneity_ok = mean_local_std >= 6.0
    diversity_ok = hue_entropy >= 2.2

    score = sum([color_ok, laplacian_ok, edge_ok, heterogeneity_ok, diversity_ok])

    print(
        f"[VALIDATION] SoilRatio={soil_pixel_ratio:.2f}({color_ok}) "
        f"Laplacian={laplacian_var:.1f}({laplacian_ok}) "
        f"EdgeRatio={edge_ratio:.4f}({edge_ok}) "
        f"LocalStd={mean_local_std:.2f}({heterogeneity_ok}) "
        f"HueEntropy={hue_entropy:.2f}({diversity_ok}) "
        f"Score={score}/5"
    )

    # Color match is close to a hard requirement (soil must look soil-colored),
    # combined with a majority of the other four texture/diversity signals.
    return color_ok and score >= 4


def predict_soil_type(image: np.ndarray) -> str:
    """Estimates soil type based on texture variance of the central soil region."""
    soil_region = crop_center(image, crop_fraction=0.65)
    gray = cv2.cvtColor(soil_region, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

    # Heuristics for texture
    if laplacian_var > 500:
        return "Sandy (High granularity)"
    elif laplacian_var > 150:
        return "Loamy (Well-balanced)"
    else:
        return "Clayey (Smooth, fine particles)"


def estimate_som(image_bytes: bytes) -> dict:
    """Estimates Soil Organic Matter category (Low, Medium, High) using ResNet50.

    Focuses strictly on the central soil sample (cropping out hands/background).
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        raise ValueError(
            "Could not decode image: invalid or corrupted image data."
        )

    if not is_soil(img):
        return {
            "error": "No soil detected",
            "message": "No soil detected. Please capture or upload a clear image of soil only.",
        }

    # 1. Soil Type Analysis on central crop (excluding hands)
    soil_type = predict_soil_type(img)

    # Class labels matching training order
    class_labels = ["Low", "Medium", "High"]

    # 2. SOM Prediction (ML Model) on central soil crop (isolating soil from hands/fingers)
    model = get_model()
    soil_crop = crop_center(img, crop_fraction=0.65)

    if model:
        img_rgb = cv2.cvtColor(soil_crop, cv2.COLOR_BGR2RGB)
        img_resized = cv2.resize(img_rgb, (224, 224)).astype("float32")
        input_img = np.expand_dims(img_resized, axis=0)
        input_img = preprocess_input(input_img)

        prediction = model.predict(input_img)
        pred_idx = int(np.argmax(prediction[0]))
        som_category = class_labels[pred_idx]
        confidence = float(prediction[0][pred_idx])
    else:
        # Fallback heuristic on central soil crop
        avg_color = np.average(np.average(soil_crop, axis=0), axis=0)
        brightness = np.mean(avg_color)
        if brightness < 80:
            som_category = "High"
        elif brightness < 150:
            som_category = "Medium"
        else:
            som_category = "Low"
        confidence = 0.70

    # Map category to representative numerical values and recommendations
    if som_category == "High":
        som_percentage = 3.5
        health_score = 85
        recommendation = (
            "Optimal soil conditions. High organic matter detected (>2.8%). "
            "Maintain current organic practices."
        )
    elif som_category == "Medium":
        som_percentage = 2.0
        health_score = 60
        recommendation = (
            "Acceptable soil health. Moderate organic matter detected (1.2%–2.8%). "
            "Consider adding compost or green manure."
        )
    else:  # Low
        som_percentage = 0.8
        health_score = 30
        recommendation = (
            "Poor soil health. Low organic matter detected (<1.2%). "
            "Apply organic matter and compost immediately."
        )

    # Adjust health score based on soil texture
    if "Loamy" in soil_type:
        health_score += 10
    elif "Clayey" in soil_type:
        health_score += 5

    health_score = max(0, min(100, health_score))

    return {
        "som_category": som_category,
        "som_percentage": som_percentage,
        "confidence_score": round(confidence, 2),
        "status": f"{som_category} SOM",
        "recommendation": recommendation,
        "is_real_ai": (model is not None),
        "health_score": health_score,
        "soil_type": soil_type,
    }