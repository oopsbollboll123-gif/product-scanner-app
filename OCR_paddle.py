from paddleocr import PaddleOCR

def read_text_from_image(image_path):
    """Nhận diện chữ trong ảnh bằng PaddleOCR"""
    ocr = PaddleOCR(use_angle_cls=True, lang='en')
    
    # Đã bỏ tham số cls=True ở đây để không bị lỗi unexpected keyword
    result = ocr.ocr(image_path)
    
    extracted_lines = []
    if result and result[0] is not None:
        for line in result[0]:
            text = line[1][0]
            confidence = line[1][1]
            if confidence > 0.6:
                extracted_lines.append(text)
                
    return "\n".join(extracted_lines)