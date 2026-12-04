import os
import sys
from googlesearch import search

# Import các hàm xử lý từ 2 file phụ
try:
    from OCR_paddle import read_text_from_image
    from kwe_yake import extract_ic_keywords
except ImportError as e:
    print(f"❌ Lỗi Import: {e}")
    print("Vui lòng đảm bảo main.py nằm chung thư mục với OCR_paddle.py và kwe_yake.py!")
    sys.exit(1)

def search_google_free(keyword, num_results=5):
    """
    Tìm kiếm Google tự động không cần API Key hay Search Engine ID.
    """
    query = f"{keyword} datasheet"
    results = []
    try:
        # Lấy danh sách URL kết quả trực tiếp từ Google
        for url in search(query, num_results=num_results, lang="en"):
            results.append(url)
        return results
    except Exception as e:
        print(f"❌ Lỗi tìm kiếm Google: {e}")
        return []

def run_pipeline(image_path):
    """
    Quy trình Pipeline hoàn chỉnh:
    Ảnh -> PaddleOCR -> Text -> YAKE -> Keyword -> Google Search (Free) -> Link Datasheet
    """
    print("=" * 65)
    print("🚀 BẮT ĐẦU CHẠY HỆ THỐNG TÌM KIẾM LINH KIỆN BẰNG HÌNH ẢNH")
    print("=" * 65)

    # 1. Kiểm tra file ảnh
    if not os.path.exists(image_path):
        print(f"❌ Lỗi: Không tìm thấy file ảnh tại '{image_path}'!")
        return None

    # 2. BƯỚC 1: ĐỌC CHỮ BẰNG PADDLEOCR
    print(f"\n📷 [1/4] Đang phân tích chữ từ ảnh: {image_path}...")
    raw_text = read_text_from_image(image_path)

    if not raw_text or not raw_text.strip():
        print("⚠️ Không đọc được chữ nào từ ảnh này!")
        return None

    print("\n--- KẾT QUẢ VĂN BẢN THÔ (OCR OUTPUT) ---")
    print(raw_text)
    print("-" * 40)

    # 3. BƯỚC 2: TRÍCH XUẤT MÃ LINH KIỆN BẰNG YAKE + REGEX
    print("\n🔍 [2/4] Đang trích xuất mã linh kiện cốt lõi...")
    detected_codes = extract_ic_keywords(raw_text)

    if not detected_codes:
        print("⚠️ Không lọc được chuỗi mã linh kiện nào phù hợp.")
        return None

    primary_keyword = detected_codes[0]
    print(f"✅ Mã linh kiện tìm thấy: [{primary_keyword}]")
    print(f"   Danh sách mã phát hiện: {detected_codes}")

    # 4. BƯỚC 3 & 4: TÌM KIẾM GOOGLE VÀ IN KẾT QUẢ
    print(f"\n🌐 [3/4] Đang tìm kiếm trên Google cho từ khóa: '{primary_keyword}'...")
    links = search_google_free(primary_keyword, num_results=5)

    print(f"\n🎯 [4/4] KẾT QUẢ TÌM KIẾM GOOGLE (TOP {len(links)} LINKS):")
    print("=" * 65)
    
    if links:
        for idx, url in enumerate(links, start=1):
            print(f"{idx}. 🔗 Link: {url}")
            print("-" * 65)
    else:
        print("❌ Không tìm thấy kết quả từ Google.")

    return primary_keyword

# --- CHẠY THỬ NGHIỆM ---
if __name__ == "__main__":
    IMAGE_TEST = "chip_test.jpg"
    run_pipeline(IMAGE_TEST)