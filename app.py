import time
from urllib.parse import quote_plus
import numpy as np
import streamlit as st
from PIL import Image

from ocr_module import load_ocr_engine, run_ocr
from kwe_module import extract_keywords
from search_module import search_products

st.set_page_config(page_title="Tìm kiếm sản phẩm bằng hình ảnh", layout="wide")
st.title("🔎 Quét thông tin & Tìm kiếm sản phẩm")


@st.cache_resource
def get_ocr_engine():
    return load_ocr_engine()


# 1. Chọn nguồn ảnh
input_mode = st.radio("Chọn nguồn ảnh:", ["Tải ảnh từ máy", "Chụp trực tiếp bằng Camera"], horizontal=True)

uploaded_file = None
if input_mode == "Tải ảnh từ máy":
    uploaded_file = st.file_uploader("Chọn ảnh sản phẩm", type=["jpg", "jpeg", "png", "webp"])
else:
    uploaded_file = st.camera_input("Đưa sản phẩm vào trước camera và bấm chụp")

if uploaded_file is not None:
    image_pil = Image.open(uploaded_file).convert("RGB")
    image_rgb = np.array(image_pil)

    # 2. Chạy OCR + KWE
    with st.spinner("Đang nhận diện chữ và trích xuất từ khóa..."):
        t0 = time.time()
        ocr_engine = get_ocr_engine()
        ocr_out = run_ocr(image_rgb, ocr_engine)
        kwe_out = extract_keywords(ocr_out["full_text"])
        elapsed = time.time() - t0

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Ảnh gốc")
        st.image(image_rgb, use_container_width=True)
    with col2:
        st.subheader(f"Vùng chữ nhận diện ({elapsed:.2f}s)")
        st.image(Image.fromarray(ocr_out["annotated_image"]), use_container_width=True)

    with st.expander("Xem văn bản OCR thô", expanded=False):
        st.text(ocr_out["full_text"] or "Không đọc được chữ nào.")

    # 3. Cho phép chỉnh sửa từ khóa trước khi tìm kiếm
    st.subheader("Từ khóa trích xuất")
    query_input = st.text_input(
        "Từ khóa tìm kiếm (có thể sửa lại nếu cần):",
        value=kwe_out["query"],
        key=f"query_input_{hash(kwe_out['query'])}",
    )

    if st.button("Tìm kiếm sản phẩm trên Google", type="primary"):
        api_key = st.secrets.get("SERPER_API_KEY", "")

        if not api_key:
            st.error("Chưa cấu hình SERPER_API_KEY trong .streamlit/secrets.toml")
        elif not query_input.strip():
            st.warning("Chưa có từ khóa để tìm kiếm.")
        else:
            with st.spinner("Đang tìm kiếm sản phẩm..."):
                try:
                    results = search_products(query_input, api_key, num_results=6)
                except Exception as e:
                    st.error(f"Lỗi gọi Serper API: {e}")
                    results = []

            if not results:
                st.info("Không tìm thấy sản phẩm phù hợp.")
            else:
                st.link_button(
                    f"🌐 Mở tìm kiếm '{query_input}' trực tiếp trên Google",
                    f"https://www.google.com/search?q={quote_plus(query_input)}",
                )
                st.subheader(f"Kết quả gợi ý ({len(results)} sản phẩm)")
                cols = st.columns(3)
                for idx, prod in enumerate(results):
                    with cols[idx % 3]:
                        if prod["thumbnail"]:
                            st.image(prod["thumbnail"], use_container_width=True)
                        st.markdown(f"**{prod['title']}**")
                        st.caption(prod["snippet"])
                        st.link_button("Mở trên Google / Cửa hàng", prod["link"])