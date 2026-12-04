import cv2
import numpy as np
from paddleocr import PaddleOCR


def load_ocr_engine():
    """Khởi tạo model PaddleOCR một lần để Streamlit cache lại."""
    return PaddleOCR(use_angle_cls=True, lang="en")


def preprocess_image(image_rgb: np.ndarray, max_width: int = 1280) -> np.ndarray:
    """Resize ảnh quá lớn để OCR nhanh hơn nhưng vẫn giữ độ nét."""
    h, w = image_rgb.shape[:2]
    if w > max_width:
        scale = max_width / w
        image_rgb = cv2.resize(image_rgb, (int(w * scale), int(h * scale)))
    return image_rgb


def run_ocr(image_rgb: np.ndarray, ocr_engine, conf_threshold: float = 0.6) -> dict:
    """
    Nhận ảnh RGB (numpy array), chạy PaddleOCR và vẽ bounding box.
    Trả về: {"texts": list[str], "full_text": str, "boxes": list, "annotated_image": np.ndarray}
    """
    processed_rgb = preprocess_image(image_rgb)
    # PaddleOCR / OpenCV làm việc chuẩn với BGR
    image_bgr = cv2.cvtColor(processed_rgb, cv2.COLOR_RGB2BGR)

    result = ocr_engine.ocr(image_bgr)

    texts = []
    boxes = []
    annotated_bgr = image_bgr.copy()

    if result and result[0] is not None:
        for line in result[0]:
            box = np.array(line[0], dtype=np.int32)
            text = line[1][0].strip()
            confidence = float(line[1][1])

            if confidence >= conf_threshold and text:
                texts.append(text)
                boxes.append(box.tolist())
                # Vẽ khung xanh lá lên ảnh
                cv2.polylines(annotated_bgr, [box], isClosed=True, color=(0, 255, 0), thickness=2)

    annotated_rgb = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)
    return {
        "texts": texts,
        "full_text": "\n".join(texts),
        "boxes": boxes,
        "annotated_image": annotated_rgb,
    }