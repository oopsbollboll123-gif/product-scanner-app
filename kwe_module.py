import re
import yake

# Từ khóa nhiễu: phím bấm, nhãn cảnh báo, địa chỉ, thông số phụ không giúp tìm tên sản phẩm
NOISE_WORDS = {
    "enter", "shift", "ctrl", "alt", "delete", "del", "insert", "ins",
    "pgdn", "pgup", "page", "home", "end", "tab", "esc", "caps", "capslock",
    "numlock", "fn", "space", "backspace", "prtscr", "scroll", "pause",
    "input", "output", "made", "china", "vietnam", "warning", "caution",
    "eco", "listed", "part", "rev", "center", "www", "http", "https",
    "technology", "experience", "protection", "better", "typing", "diverse",
    "usage", "hinge", "vents", "guard", "antimicrobial", "bacterial",
    "lay", "flat", "for", "with", "and", "the", "pcs", "use", "tin",
    "dia", "chi", "phuong", "quan", "thanh", "pho", "tinh", "xuat", "xu",
    "ngay", "san", "nam", "so", "luong", "kich", "thuoc", "dien", "ap",
    "cong", "suat", "dung", "pin", "huong", "dan", "canh", "bao", "tranh",
    "cong", "ty", "tnhh", "thuong", "mai",
}

# Từ khóa mang ngữ nghĩa loại sản phẩm (tiếng Việt không dấu/có dấu & tiếng Anh)
PRODUCT_HINTS = {
    "loa", "bluetooth", "speaker", "laptop", "vivobook", "zenbook", "macbook",
    "thinkpad", "ideapad", "inspiron", "pavilion", "adapter", "charger", "sac",
    "mouse", "chuot", "keyboard", "ban phim", "headphone", "earphone", "tai nghe",
    "camera", "webcam", "monitor", "man hinh", "router", "watch", "dong ho",
    "mic", "micro", "microphone", "fan", "quat", "lamp", "den", "ssd", "ram",
}


def clean_line(text: str) -> str:
    """Làm sạch ký tự rác nhưng giữ chữ (kể cả tiếng Việt), số, dấu gạch ngang và dấu chấm."""
    text = re.sub(r"[^\w\s\-\./]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _is_noise_phrase(phrase: str) -> bool:
    """Kiểm tra xem cụm từ có phải toàn từ rác / phím bấm / đơn vị điện áp / số đơn lẻ không."""
    cleaned = phrase.strip()
    if len(cleaned) < 2 or cleaned.isdigit():
        return True
    # Bỏ các thông số điện/kích thước đơn lẻ như 3.7V, 1200mAh, 30pcs, 173.2*71*100
    if re.fullmatch(r"[\d\.\*\-xX]+(v|w|a|ma|mah|hz|mm|cm|g|kg|pcs)?", cleaned.lower()):
        return True

    tokens = [t.lower().strip("-./") for t in cleaned.split() if t.strip("-./")]
    if not tokens:
        return True
    if all(t in NOISE_WORDS or t.isdigit() for t in tokens):
        return True

    keyboard_keys = {"insert", "delete", "pgdn", "pgup", "shift", "ctrl", "alt", "caps", "numlock", "esc", "backspace"}
    if any(t in keyboard_keys for t in tokens):
        return True
    return False


def _product_score(phrase: str, yake_score: float, rel_height: float = 0.0) -> float:
    """
    Chấm điểm ưu tiên cụm từ đại diện sản phẩm:
    1. Kích thước chữ TO trên ảnh (rel_height gần 1.0 -> thưởng cực lớn).
    2. Có từ ngữ nghĩa loại sản phẩm (loa, bluetooth, laptop, vivobook...).
    3. Có tên hãng viết HOA hoặc mã model chữ+số (AB4103-black-GJ, 16X, GOOJODOQ).
    """
    score = 1.0 / (yake_score + 0.05)
    tokens = phrase.split()
    phrase_low = phrase.lower()

    # Ưu tiên mạnh chữ TO (dựa theo chiều cao bounding box so với chữ to nhất trong ảnh)
    if rel_height >= 0.75:
        score += 45.0
    elif rel_height >= 0.55:
        score += 25.0

    # Thưởng nếu chứa từ khóa ngữ nghĩa loại sản phẩm ("loa bluetooth", "speaker"...)
    if any(hint in phrase_low for hint in PRODUCT_HINTS):
        score += 30.0

    # Thưởng nếu có token chứa cả chữ và số (cụm có ít nhất 2 chữ cái để tránh mã kệ kiểu K-38-02)
    alpha_count = sum(1 for c in phrase if c.isalpha())
    if alpha_count >= 2 and any(re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in tokens):
        score += 22.0

    # Thưởng nếu có từ viết HOA toàn bộ >= 3 ký tự (tên hãng/model: ASUS, GOOJODOQ...)
    upper_tokens = sum(1 for t in tokens if len(t) >= 3 and t.isupper() and any(c.isalpha() for c in t))
    score += upper_tokens * 18.0

    if 2 <= len(tokens) <= 4:
        score += 8.0

    return score


def extract_keywords(ocr_input, max_keywords: int = 2) -> dict:
    """
    Trích xuất cụm từ khóa đại diện sản phẩm.
    ocr_input có thể là list[dict] từ ocr_module (có 'text', 'height') hoặc str thuần.
    """
    if not ocr_input:
        return {"keywords": [], "query": ""}

    # Chuẩn hóa đầu vào về danh sách (text, rel_height)
    if isinstance(ocr_input, str):
        raw_items = [{"text": line, "height": 1.0} for line in ocr_input.splitlines()]
    else:
        raw_items = list(ocr_input)

    max_h = max((float(it.get("height", 0.0)) for it in raw_items), default=1.0) or 1.0

    lines_with_height = []
    for it in raw_items:
        cleaned = clean_line(str(it.get("text", "")))
        if cleaned and not _is_noise_phrase(cleaned):
            rel_h = float(it.get("height", 0.0)) / max_h
            lines_with_height.append((cleaned, rel_h))

    if not lines_with_height:
        return {"keywords": [], "query": ""}

    joined_text = ". ".join(line for line, _ in lines_with_height)
    kw_extractor = yake.KeywordExtractor(lan="en", n=3, dedupLim=0.8, top=20)
    raw_keywords = kw_extractor.extract_keywords(joined_text)

    # Map từ khóa YAKE về chiều cao chữ tương ứng của dòng chứa nó
    candidates = []
    for kw, y_score in raw_keywords:
        kw_clean = kw.strip()
        matched_h = max(
            (rh for line, rh in lines_with_height if kw_clean.lower() in line.lower()),
            default=0.0,
        )
        candidates.append((kw_clean, y_score, matched_h))

    # Đưa trực tiếp các dòng gốc ngắn (<= 5 từ) làm ứng viên (giữ nguyên mã/tên sản phẩm trên nhãn to)
    for line, rel_h in lines_with_height:
        if 1 <= len(line.split()) <= 5:
            candidates.append((line, 0.05, rel_h))

    ranked = []
    for phrase, y_score, rel_h in candidates:
        if _is_noise_phrase(phrase):
            continue
        ranked.append((_product_score(phrase, y_score, rel_h), phrase))

    ranked.sort(key=lambda x: x[0], reverse=True)

    selected = []
    for _score, phrase in ranked:
        p_low = phrase.lower()
        if any(p_low in s.lower() or s.lower() in p_low for s in selected):
            continue
        selected.append(phrase)
        has_model_code = any(re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in phrase.split())
        if len(selected) == 1 and len(phrase.split()) >= 2 and has_model_code:
            break
        if len(selected) >= max_keywords:
            break

    query = " ".join(selected)
    return {"keywords": selected, "query": query}
