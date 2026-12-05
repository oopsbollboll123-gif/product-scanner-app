import time
from urllib.parse import quote_plus

import numpy as np
import streamlit as st
from PIL import Image

from kwe_module import extract_keywords
from ocr_module import load_ocr_engine, run_ocr
from search_module import search_products

st.set_page_config(
    page_title="productlens. — Khám phá sản phẩm từ hình ảnh",
    page_icon=":material/center_focus_strong:",
    layout="centered",
)


@st.cache_resource
def get_ocr_engine():
    return load_ocr_engine()


# --- HEADER ---
st.html(
    """
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,500;0,600;1,400;1,500&display=swap" rel="stylesheet">
    <div style="display:flex; justify-content:space-between; align-items:center; padding-bottom:14px; border-bottom:1px solid #D7DDD2; margin-bottom:28px;">
        <div style="display:flex; align-items:center; gap:10px;">
            <div style="width:32px; height:32px; border-radius:8px; background:#163A2E; display:flex; align-items:center; justify-content:center; color:#F6F6EE; font-weight:700; font-size:16px;">
                ⌖
            </div>
            <span style="font-size:20px; font-weight:700; color:#163A2E; letter-spacing:-0.02em;">productlens.</span>
        </div>
        <span style="font-size:11px; font-weight:600; letter-spacing:0.12em; color:#5C6F65;">VISUAL INTELLIGENCE</span>
    </div>

    <div style="margin-bottom:28px;">
        <div style="font-size:11px; font-weight:600; letter-spacing:0.12em; color:#5C6F65; margin-bottom:10px;">
            A SMARTER WAY TO DISCOVER
        </div>
        <h1 style="font-family:'Fraunces', Georgia, serif; font-size:clamp(2.2rem, 5vw, 3.4rem); line-height:1.08; font-weight:500; color:#163A2E; margin:0;">
            Discover products.<br>
            <span style="font-style:italic; color:#6E8D7C; font-weight:400;">Beyond the image.</span>
        </h1>
        <p style="font-size:15px; color:#4A5D53; margin-top:14px; margin-bottom:0;">
            Khám phá thông tin sản phẩm từ một hình ảnh duy nhất với công nghệ nhận diện thông minh.
        </p>
    </div>
    """
)

# --- 01 / IMAGE SCANNER ---
with st.container(border=True):
    st.caption("01 / IMAGE SCANNER")
    st.subheader("Bắt đầu khám phá")

    input_mode = st.segmented_control(
        "Chọn nguồn ảnh",
        options=["Tải hình ảnh", "Camera"],
        default="Tải hình ảnh",
        label_visibility="collapsed",
        width="stretch",
    )

    uploaded_file = None
    if input_mode == "Camera":
        uploaded_file = st.camera_input("Đưa sản phẩm vào trước camera và bấm chụp")
    else:
        uploaded_file = st.file_uploader(
            "Thả hình ảnh của bạn tại đây (JPG, PNG, JPEG hoặc WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
        )

# --- 3-STEP PIPELINE STRIP ---
step_cols = st.columns(3)
steps = [
    ("01", ":material/center_focus_strong:", "Nhận diện", "OCR Technology"),
    ("02", ":material/fingerprint:", "Phân tích", "Keyword Extraction"),
    ("03", ":material/search:", "Khám phá", "Product Search"),
]
for col, (num, icon, title, subtitle) in zip(step_cols, steps):
    with col:
        with st.container(border=True):
            c_left, c_right = st.columns([3, 1])
            c_left.markdown(icon)
            c_right.caption(num)
            st.markdown(f"**{title}**")
            st.caption(subtitle)

# --- OCR & KEYWORD EXTRACTION ---
if uploaded_file is not None:
    image_pil = Image.open(uploaded_file).convert("RGB")
    image_rgb = np.array(image_pil)

    with st.spinner("Đang nhận diện chữ và trích xuất từ khóa..."):
        t0 = time.time()
        ocr_engine = get_ocr_engine()
        ocr_out = run_ocr(image_rgb, ocr_engine)
        kwe_out = extract_keywords(ocr_out["items"])
        elapsed = time.time() - t0

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**Ảnh gốc**")
            st.image(image_pil, alt="Ảnh sản phẩm gốc", width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown(f"**Vùng chữ nhận diện ({elapsed:.2f}s)**")
            st.image(
                Image.fromarray(ocr_out["annotated_image"]),
                alt="Ảnh sản phẩm đã đánh dấu vùng chữ OCR",
                width="stretch",
            )

    with st.expander("Xem văn bản OCR thô", expanded=False):
        st.text(ocr_out["full_text"] or "Không đọc được chữ nào.")

    with st.container(border=True):
        st.caption("KEYWORD EXTRACTION")
        row_input, row_btn = st.columns([3, 1], vertical_alignment="bottom")
        with row_input:
            query_input = st.text_input(
                "Từ khóa tìm kiếm (có thể sửa lại nếu cần)",
                value=kwe_out["query"],
                key=f"query_input_{hash(kwe_out['query'])}",
            )
        with row_btn:
            search_clicked = st.button(
                "Tìm sản phẩm",
                type="primary",
                icon=":material/search:",
                width="stretch",
            )

    # --- 02 / PRODUCT DISCOVERY ---
    if search_clicked:
        api_key = st.secrets.get("SERPER_API_KEY", "")

        if not api_key:
            st.error("Chưa cấu hình SERPER_API_KEY trong .streamlit/secrets.toml", title="Thiếu API Key")
        elif not query_input.strip():
            st.warning("Chưa có từ khóa để tìm kiếm.", title="Thiếu từ khóa")
        else:
            with st.spinner("Đang tìm kiếm sản phẩm..."):
                try:
                    results = search_products(query_input, api_key, num_results=6)
                except Exception as e:
                    st.error(f"Lỗi gọi Serper API: {e}", title="Không thể tìm kiếm")
                    results = []

            st.divider()
            st.caption("02 / PRODUCT DISCOVERY")
            head_left, head_right = st.columns([2, 1], vertical_alignment="center")
            with head_left:
                st.subheader("Sản phẩm phù hợp")
            with head_right:
                st.link_button(
                    "Tìm trên Google ↗",
                    f"https://www.google.com/search?q={quote_plus(query_input)}",
                    width="stretch",
                )

            if not results:
                st.info("Không tìm thấy sản phẩm phù hợp. Hãy thử chỉnh lại từ khóa rồi tìm lại.")
            else:
                cols = st.columns(2)
                for idx, prod in enumerate(results):
                    with cols[idx % 2]:
                        with st.container(border=True):
                            if prod["thumbnail"]:
                                st.image(
                                    prod["thumbnail"],
                                    alt=prod["title"],
                                    width="stretch",
                                )
                            if prod["snippet"]:
                                st.caption(prod["snippet"].upper())
                            st.markdown(f"**{prod['title']}**")
                            st.link_button(
                                "Xem sản phẩm ↗",
                                prod["link"],
                                width="stretch",
                            )

# --- FOOTER ---
st.html(
    """
    <div style="text-align:center; padding-top:28px; margin-top:24px; border-top:1px solid #D7DDD2; font-size:11px; letter-spacing:0.12em; color:#5C6F65;">
        PRODUCTLENS — INTELLIGENT PRODUCT DISCOVERY
    </div>
    """
)
