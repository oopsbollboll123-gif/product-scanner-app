import yake
import re

def extract_ic_keywords(ocr_text):
    """Trích xuất mã linh kiện điện tử từ văn bản OCR"""
    if not ocr_text or not ocr_text.strip():
        return []

    # Khởi tạo YAKE
    kw_extractor = yake.KeywordExtractor(lan="en", n=1, dedupLim=0.9, top=10)
    keywords = kw_extractor.extract_keywords(ocr_text)

    # Filter Regex: Chuỗi gồm cả Chữ HOA + Số, độ dài từ 5 ký tự trở lên
    ic_pattern = r'^(?=.*[A-Z])(?=.*[0-9])[A-Z0-9-]{5,}$'
    
    ic_codes = []
    for kw, score in keywords:
        if re.match(ic_pattern, kw.upper()):
            ic_codes.append(kw)
            
    return ic_codes