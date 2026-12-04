import re
import yake


def clean_ocr_text(text: str) -> str:
    """Làm sạch ký tự rác nhưng giữ lại chữ, số, dấu gạch ngang và dấu chấm."""
    text = re.sub(r"[^A-Za-z0-9\s\-\./]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_keywords(ocr_text: str, max_keywords: int = 5) -> dict:
    """
    Trích xuất từ khóa sản phẩm từ văn bản OCR.
    Trả về: {"keywords": list[str], "query": str}
    """
    cleaned = clean_ocr_text(ocr_text)
    if not cleaned:
        return {"keywords": [], "query": ""}

    kw_extractor = yake.KeywordExtractor(
        lan="en",
        n=2,           # Lấy cụm 1-2 từ để giữ được tên sản phẩm (vd: ASUS VIVOBOOK)
        dedupLim=0.85,
        top=15,
    )
    raw_keywords = kw_extractor.extract_keywords(cleaned)

    selected = []
    for kw, _score in raw_keywords:
        kw_clean = kw.strip()
        # Bỏ từ quá ngắn (< 2 ký tự) hoặc chuỗi chỉ có 1 con số đơn lẻ
        if len(kw_clean) < 2 or kw_clean.isdigit():
            continue
        # Tránh trùng lặp không phân biệt hoa/thường
        if kw_clean.lower() not in [s.lower() for s in selected]:
            selected.append(kw_clean)
        if len(selected) >= max_keywords:
            break

    query = " ".join(selected)
    return {"keywords": selected, "query": query}