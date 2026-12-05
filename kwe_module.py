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


def _is_product_code(token: str) -> bool:
    """Nhận diện token là mã sản phẩm (vd: AB4103-black-GJ, AB4103, A17-120P2A), tránh mã kệ K-38-02."""
    clean = token.strip("-./")
    if len(clean) < 4:
        return False
    has_digit = any(c.isdigit() for c in clean)
    alpha_count = sum(1 for c in clean if c.isalpha())
    # Ít nhất 2 chữ cái + có số (loại trừ đơn vị 1200mAh, 3.7V, 30pcs)
    if not (has_digit and alpha_count >= 2):
        return False
    if re.fullmatch(r"[\d\.]+(mah|hz|pcs|mm|cm|kg)", clean.lower()):
        return False
    return True


def _product_score(phrase: str, yake_score: float, rel_height: float = 0.0) -> float:
    """Chấm điểm ưu tiên cụm từ đại diện tên/loại sản phẩm."""
    score = 1.0 / (yake_score + 0.05)
    tokens = phrase.split()
    phrase_low = phrase.lower()

    if rel_height >= 0.75:
        score += 45.0
    elif rel_height >= 0.55:
        score += 25.0

    if any(hint in phrase_low for hint in PRODUCT_HINTS):
        score += 35.0

    alpha_count = sum(1 for c in phrase if c.isalpha())
    if alpha_count >= 2 and any(re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in tokens):
        score += 20.0

    upper_tokens = sum(1 for t in tokens if len(t) >= 3 and t.isupper() and any(c.isalpha() for c in t))
    score += upper_tokens * 15.0

    if 2 <= len(tokens) <= 4:
        score += 8.0

    return score


def _find_best_product_code(lines_with_height: list[tuple[str, float]], exclude_phrase: str) -> str:
    """Tìm mã sản phẩm nổi bật nhất (ưu tiên mã chữ to, dài, có >=2 chữ cái + số)."""
    best_code = ""
    best_score = -1.0
    exclude_low = exclude_phrase.lower()

    for line, rel_h in lines_with_height:
        for token in line.split():
            if not _is_product_code(token):
                continue
            if token.lower() in exclude_low:
                continue
            code_score = rel_h * 50.0 + len(token) * 2.0 + (10.0 if "-" in token else 0.0)
            if code_score > best_score:
                best_score = code_score
                best_code = token

    return best_code


def extract_keywords(ocr_input, max_keywords: int = 2) -> dict:
    """
    Trích xuất kết hợp: [Từ khóa chính / Tên sản phẩm] + [Mã sản phẩm nếu có].
    ocr_input có thể là list[dict] từ ocr_module (có 'text', 'height') hoặc str thuần.
    """
    if not ocr_input:
        return {"keywords": [], "query": ""}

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

    candidates = []
    for kw, y_score in raw_keywords:
        kw_clean = kw.strip()
        matched_h = max(
            (rh for line, rh in lines_with_height if kw_clean.lower() in line.lower()),
            default=0.0,
        )
        candidates.append((kw_clean, y_score, matched_h))

    for line, rel_h in lines_with_height:
        if 1 <= len(line.split()) <= 5:
            candidates.append((line, 0.05, rel_h))

    ranked = []
    for phrase, y_score, rel_h in candidates:
        if _is_noise_phrase(phrase):
            continue
        ranked.append((_product_score(phrase, y_score, rel_h), phrase))

    ranked.sort(key=lambda x: x[0], reverse=True)
    if not ranked:
        return {"keywords": [], "query": ""}

    # 1. Chọn từ khóa chính (ưu tiên cụm mô tả tên/loại sản phẩm)
    main_keyword = ranked[0][1]
    selected = [main_keyword]

    # 2. Nếu có thêm mã sản phẩm riêng (vd: AB4103-black-GJ) chưa nằm trong từ khóa chính -> ghép thêm
    if max_keywords >= 2:
        product_code = _find_best_product_code(lines_with_height, main_keyword)
        if product_code:
            selected.append(product_code)
        else:
            # Nếu không có mã sản phẩm riêng, kiểm tra nếu main_keyword chưa có mã model thì lấy thêm ứng viên #2
            has_code_in_main = any(
                re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t) for t in main_keyword.split()
            )
            if not has_code_in_main:
                for _score, phrase in ranked[1:]:
                    p_low = phrase.lower()
                    if p_low not in main_keyword.lower() and main_keyword.lower() not in p_low:
                        selected.append(phrase)
                        break

    query = " ".join(selected)
    return {"keywords": selected, "query": query}
