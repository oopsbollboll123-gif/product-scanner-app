import os
import csv
from jiwer import cer, wer
from OCR_paddle import read_text_from_image

def evaluate_system(image_folder, csv_path):
    print("="*65)
    print("📊 BẮT ĐẦU ĐÁNH GIÁ THỰC NGHIỆM ĐỘ CHÍNH XÁC OCR")
    print("="*65)

    # 1. Đọc file đáp án (Ground Truth)
    ground_truths = {}
    try:
        with open(csv_path, mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            for row in reader:
                ground_truths[row['File_Name']] = row['Ground_Truth_OCR']
    except FileNotFoundError:
        print(f"❌ Không tìm thấy file {csv_path}. Vui lòng tạo file CSV theo hướng dẫn.")
        return

    total_cer = 0
    total_wer = 0
    valid_images = 0

    # 2. Duyệt qua từng ảnh trong thư mục
    for filename in os.listdir(image_folder):
        if filename not in ground_truths:
            continue

        image_path = os.path.join(image_folder, filename)
        
        # Chuẩn hóa đáp án: In hoa và xóa khoảng trắng thừa
        truth_text = ground_truths[filename].upper().strip() 

        print(f"\n📷 Đang xử lý: {filename}...")
        
        # 3. Gọi PaddleOCR đọc ảnh thực tế
        predicted_text = read_text_from_image(image_path)
        
        # Chuẩn hóa dự đoán
        predicted_text = predicted_text.upper().strip().replace('\n', ' ') if predicted_text else "EMPTY"

        # 4. Tính toán sai số
        current_cer = cer(truth_text, predicted_text)
        current_wer = wer(truth_text, predicted_text)

        total_cer += current_cer
        total_wer += current_wer
        valid_images += 1

        print(f"   [+] Đáp án chuẩn (GT): '{truth_text}'")
        print(f"   [+] OCR dự đoán (PR): '{predicted_text}'")
        print(f"   -> CER: {current_cer:.4f} | WER: {current_wer:.4f}")

    # 5. Tổng kết báo cáo
    if valid_images > 0:
        avg_cer = total_cer / valid_images
        avg_wer = total_wer / valid_images
        print("\n" + "="*65)
        print(f"📈 KẾT QUẢ TỔNG QUAN TRÊN {valid_images} ẢNH:")
        print(f" - Điểm CER trung bình: {avg_cer:.4f} (Càng gần 0 càng tốt, < 0.15 là xuất sắc)")
        print(f" - Điểm WER trung bình: {avg_wer:.4f} (Càng gần 0 càng tốt)")
        print("="*65)
    else:
        print("\n⚠️ Không có ảnh nào được đánh giá. Hãy kiểm tra lại tên file trong thư mục và CSV.")

if __name__ == "__main__":
    # Cấu hình đường dẫn thư mục và file
    IMAGE_DIR = "dataset"            # Thư mục chứa 30 ảnh thực tế
    CSV_FILE = "ground_truth.csv"    # File lưu đáp án chuẩn
    
    # Tạo sẵn thư mục nếu chưa có
    if not os.path.exists(IMAGE_DIR):
        os.makedirs(IMAGE_DIR)
        print(f"Đã tạo thư mục '{IMAGE_DIR}'. Hãy copy 30 ảnh test vào đây.")
        
    evaluate_system(IMAGE_DIR, CSV_FILE)