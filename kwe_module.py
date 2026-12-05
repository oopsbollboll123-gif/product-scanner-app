import re
import yake

# Các từ khóa nhiễu thường dính trong ảnh chụp sản phẩm (phím bấm, nhãn cảnh báo, từ chung)
NOISE_WORDS = {
    "enter", "shift", "ctrl", "alt", "delete", "del", "insert", "ins",
    "pgdn", "pgup", "page", "home", "end", "tab", "esc", "caps", "capslock",
    "numlock", "fn", "space", "backspace", "prtscr", "scroll", "pause",
    "input", "output", "made", "china", "vietnam", "warning", "caution",
    "eco", "listed", "part", "rev", "center", "www", "http", "https",
    "technology", "experience", "protection", "better", "typing", "diverse",
    "usage", "hinge", "vents", "guard", "antimicrobial", "bacterial",
    "lay", "flat", "for", "with", "and", "the",
}


def clean_line(text: str) -> str:
    """Làm sạch ký tự rác trên từng dòng nhưng giữ chữ, số, dấu gạch ngang và dấu chấm."""
    text = re.sub(r"[^A-Za-z0-9\s\-\./]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _is_noise_phrase(phrase: str) -> bool:
    """Kiểm tra xem cụm từ có phải toàn từ rác / phím bấm / số đơn lẻ không."""
    tokens = [t.lower().strip("-./") for t in phrase.split() if t.strip("-./")]
    if not tokens:
        return True
    if len(phrase.strip()) < 2 or phrase.strip().isdigit():
        return True
    # Nếu tất cả các từ trong cụm đều nằm trong danh sách nhiễu -> bỏ
    if all(t in NOISE_WORDS or t.isdigit() for t in tokens):
        return True
    # Nếu có bất kỳ tên phím bấm phổ biến nào đứng riêng hoặc ghép đôi -> bỏ
    keyboard_keys = {"insert", "delete", "pgdn", "pgup", "shift", "ctrl", "alt", "caps", "numlock", "esc", "backspace"}
    if any(t in keyboard_keys for t in tokens):
        return True
    return False


def _product_score(phrase: str, yake_score: float) -> float:
    """
    Chấm điểm ưu tiên cụm từ giống tên/mã sản phẩm (điểm càng CAO càng tốt).
    Ưu tiên: mã có cả chữ + số (16X, 120P2A, STM32...), chữ IN HOA (tên hãng), cụm 2-3 từ.
    """
    score = 1.0 / (yake_score + 0.05)  # YAKE score càng nhỏ càng tốt -> đảo ngược
    tokens = phrase.split()

    # Thưởng mạnh nếu có token chứa cả chữ và số (mã model / dòng máy như 16X, G15, A17-120P2A)
    if any(re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in tokens):
        score += 25.0

    # Thưởng nếu có từ viết HOA toàn bộ >= 2 ký tự (tên hãng/dòng: ASUS, DELL, HP, VIVOBOOK...)
    upper_tokens = sum(1 for t in tokens if len(t) >= 2 and t.isupper() and any(c.isalpha() for c in t))
    score += upper_tokens * 8.0

    # Ưu tiên cụm 2-3 từ hơn từ đơn lẻ (giúp giữ trọn "ASUS Vivobook 16X")
    if 2 <= len(tokens) <= 3:
        score += 10.0

    return score


def extract_keywords(ocr_text: str, max_keywords: int = 2) -> dict:
    """
    Trích xuất cụm từ khóa đại diện cho sản phẩm từ văn bản OCR.
    Trả về: {"keywords": list[str], "query": str}
    """
    if not ocr_text or not ocr_text.strip():
        return {"keywords": [], "query": ""}

    # Giữ ranh giới từng dòng để YAKE không ghép nhầm chữ ở 2 vùng khác nhau
    lines = [clean_line(line) for line in ocr_text.splitlines()]
    lines = [line for line in lines if line and not _is_noise_phrase(line)]
    if not lines:
        return {"keywords": [], "query": ""}

    joined_text = ". ".join(lines)
    kw_extractor = yake.KeywordExtractor(
        lan="en",
        n=3,           # Bắt cụm tối đa 3 từ (vd: "ASUS Vivobook 16X")
        dedupLim=0.8,
        top=20,
    )
    raw_keywords = kw_extractor.extract_keywords(joined_text)

    # Thêm các dòng gốc ngắn (<= 4 từ) làm ứng viên để không bị mất tên model đầy đủ
    candidates = [(kw.strip(), score) for kw, score in raw_keywords]
    for line in lines:
        if 2 <= len(line.split()) <= 4:
            candidates.append((line, 0.05))

    ranked = []
    for phrase, y_score in candidates:
        if _is_noise_phrase(phrase):
            continue
        ranked.append((_product_score(phrase, y_score), phrase))

    ranked.sort(key=lambda x: x[0], reverse=True)

    selected = []
    for _score, phrase in ranked:
        p_low = phrase.lower()
        # Bỏ qua nếu cụm mới đã nằm gọn trong cụm đã chọn (hoặc ngược lại)
        if any(p_low in s.lower() or s.lower() in p_low for s in selected):
            continue
        selected.append(phrase)
        # Nếu cụm #1 đã đủ rõ (2-3 từ kèm mã chữ+số như "ASUS Vivobook 16X") thì dùng luôn làm query chính
        has_model_code = any(re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in phrase.split())
        if len(selected) == 1 and len(phrase.split()) >= 2 and has_model_code:
            break
        if len(selected) >= max_keywords:
            break

    query = " ".join(selected)
    return {"keywords": selected, "query": query}
