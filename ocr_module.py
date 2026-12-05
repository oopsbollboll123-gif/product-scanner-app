import os

# Tắt MKLDNN / PIR trước khi import paddleocr để tránh lỗi NotImplementedError trên CPU Linux
os.environ.setdefault("FLAGS_use_mkldnn", "0")
os.environ.setdefault("PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT", "0")
os.environ.setdefault("FLAGS_enable_pir_api", "0")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import cv2
import numpy as np
from paddleocr import PaddleOCR


def load_ocr_engine():
    """Khởi tạo model PaddleOCR bản nhẹ (mobile) để không tràn RAM trên Streamlit Cloud."""
    return PaddleOCR(
        lang="en",
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
    )


def preprocess_image(image_rgb: np.ndarray, max_width: int = 960) -> np.ndarray:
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
    items = []
    annotated_bgr = image_bgr.copy()

    if result and result[0] is not None:
        first = result[0]
        # PaddleOCR 3.x (PaddleX) trả về dict-like với rec_texts, rec_scores, rec_polys/dt_polys
        if isinstance(first, dict) or (hasattr(first, "keys") and "rec_texts" in first):
            polys = first.get("rec_polys") if "rec_polys" in first else first.get("dt_polys", [])
            entries = zip(polys, first.get("rec_texts", []), first.get("rec_scores", []))
        else:
            # PaddleOCR 2.x trả về list các [box, (text, confidence)]
            entries = ((line[0], line[1][0], line[1][1]) for line in first)

        for raw_box, raw_text, raw_conf in entries:
            box = np.array(raw_box, dtype=np.int32)
            text = str(raw_text).strip()
            confidence = float(raw_conf)

            if confidence >= conf_threshold and text:
                # Tính chiều cao & diện tích khung chữ để ưu tiên chữ to (tên/mã sản phẩm)
                xs = box[:, 0]
                ys = box[:, 1]
                box_w = float(xs.max() - xs.min())
                box_h = float(ys.max() - ys.min())
                texts.append(text)
                boxes.append(box.tolist())
                items.append({
                    "text": text,
                    "height": box_h,
                    "area": box_w * box_h,
                    "conf": confidence,
                })
                # Vẽ khung xanh lá lên ảnh
                cv2.polylines(annotated_bgr, [box], isClosed=True, color=(0, 255, 0), thickness=2)

    annotated_rgb = np.ascontiguousarray(cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB))
    return {
        "texts": texts,
        "full_text": "\n".join(texts),
        "boxes": boxes,
        "items": items,
        "annotated_image": annotated_rgb,
    }