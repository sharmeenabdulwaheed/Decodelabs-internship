"""
Handwritten Text Extractor
==========================
A Streamlit app that lets you:
  1. Take a photo with your camera, OR
  2. Upload an image from your device
...and then extracts the (handwritten or printed) text from it,
showing the result in a clean, readable, and downloadable format.

Two OCR engines are supported:
  - EasyOCR   (deep-learning based, generally better for handwriting)
  - Tesseract (via pytesseract, faster, better for printed text)

Run with:
    streamlit run app.py
"""

import io
import re
from datetime import datetime

import numpy as np
import streamlit as st
from PIL import Image, ImageOps
import cv2

# ----------------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Handwritten Text Extractor",
    page_icon="📝",
    layout="centered",
)

st.title("📝 Handwritten Text Extractor")
st.caption(
    "Capture a photo or upload an image of handwritten (or printed) text "
    "and get clean, extracted text you can copy, edit, or download."
)

# ----------------------------------------------------------------------------
# Sidebar - settings
# ----------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")

    engine = st.selectbox(
        "OCR Engine",
        ["EasyOCR (better for handwriting)", "Tesseract (fast, printed text)"],
        index=0,
    )

    st.subheader("Image preprocessing")
    do_grayscale = st.checkbox("Convert to grayscale", value=True)
    do_denoise = st.checkbox("Denoise", value=True)
    do_threshold = st.checkbox("Adaptive thresholding (binarize)", value=True)
    do_deskew = st.checkbox("Auto deskew", value=True)
    upscale_factor = st.slider("Upscale factor (helps small text)", 1.0, 3.0, 1.5, 0.1)

    st.subheader("Output formatting")
    auto_paragraph = st.checkbox("Auto-format into paragraphs", value=True)
    fix_spacing = st.checkbox("Clean up extra spaces/line breaks", value=True)

    st.markdown("---")
    st.caption(
        "Tip: good lighting, a flat surface, and a straight-on angle "
        "give the best OCR results."
    )

# ----------------------------------------------------------------------------
# Cached model loader (EasyOCR is slow to initialize, so cache it)
# ----------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading OCR engine (first run only)...")
def load_easyocr_reader():
    import easyocr
    return easyocr.Reader(["en"], gpu=False)


# ----------------------------------------------------------------------------
# Image preprocessing pipeline
# ----------------------------------------------------------------------------
def preprocess_image(pil_img: Image.Image) -> np.ndarray:
    """Apply a configurable preprocessing pipeline to improve OCR accuracy."""
    # Correct orientation from EXIF data (common with phone camera photos)
    pil_img = ImageOps.exif_transpose(pil_img)

    img = np.array(pil_img.convert("RGB"))
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    # Upscale
    if upscale_factor != 1.0:
        img = cv2.resize(
            img, None, fx=upscale_factor, fy=upscale_factor,
            interpolation=cv2.INTER_CUBIC
        )

    if do_grayscale or do_threshold:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = None

    if do_denoise:
        base = gray if gray is not None else img
        base = cv2.fastNlMeansDenoising(base, h=10) if gray is not None else \
            cv2.fastNlMeansDenoisingColored(base, None, 10, 10, 7, 21)
        if gray is not None:
            gray = base
        else:
            img = base

    if do_deskew and gray is not None:
        gray = _deskew(gray)

    if do_threshold:
        processed = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 15
        )
    elif do_grayscale:
        processed = gray
    else:
        processed = img

    return processed


def _deskew(gray_img: np.ndarray) -> np.ndarray:
    """Estimate and correct small rotation angles using the text's bounding box."""
    inverted = cv2.bitwise_not(gray_img)
    thresh = cv2.threshold(inverted, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))
    if coords.shape[0] < 20:
        return gray_img  # not enough signal to safely deskew
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    if abs(angle) < 0.5 or abs(angle) > 20:
        return gray_img  # ignore negligible or unreliable angles
    (h, w) = gray_img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        gray_img, M, (w, h), flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )


# ----------------------------------------------------------------------------
# OCR
# ----------------------------------------------------------------------------
def run_easyocr(processed_img: np.ndarray) -> str:
    reader = load_easyocr_reader()
    if len(processed_img.shape) == 2:
        rgb = cv2.cvtColor(processed_img, cv2.COLOR_GRAY2RGB)
    else:
        rgb = cv2.cvtColor(processed_img, cv2.COLOR_BGR2RGB)
    results = reader.readtext(rgb, detail=1, paragraph=True)
    lines = [text.strip() for (_bbox, text) in results if text.strip()]
    return "\n".join(lines)


def run_tesseract(processed_img: np.ndarray) -> str:
    import pytesseract
    return pytesseract.image_to_string(processed_img)


# ----------------------------------------------------------------------------
# Output formatting
# ----------------------------------------------------------------------------
def format_text(raw_text: str) -> str:
    text = raw_text.strip()

    if fix_spacing:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = "\n".join(line.strip() for line in text.split("\n"))

    if auto_paragraph:
        # Merge single line breaks within what looks like the same paragraph,
        # but keep breaks that end with sentence punctuation or are blank.
        lines = text.split("\n")
        merged = []
        buffer = ""
        for line in lines:
            if not line.strip():
                if buffer:
                    merged.append(buffer.strip())
                    buffer = ""
                merged.append("")
                continue
            buffer = (buffer + " " + line).strip() if buffer else line
            if re.search(r"[.!?:]$", line.strip()):
                merged.append(buffer.strip())
                buffer = ""
        if buffer:
            merged.append(buffer.strip())
        text = "\n\n".join(p for p in merged if p != "")

    return text.strip()


# ----------------------------------------------------------------------------
# Image input: camera or upload
# ----------------------------------------------------------------------------
tab_camera, tab_upload = st.tabs(["📷 Use Camera", "📁 Upload Image"])

pil_image = None

with tab_camera:
    camera_file = st.camera_input("Take a photo of the handwritten text")
    if camera_file is not None:
        pil_image = Image.open(camera_file)

with tab_upload:
    uploaded_file = st.file_uploader(
        "Upload an image", type=["png", "jpg", "jpeg", "bmp", "webp"]
    )
    if uploaded_file is not None:
        pil_image = Image.open(uploaded_file)

# ----------------------------------------------------------------------------
# Process and display
# ----------------------------------------------------------------------------
if pil_image is not None:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Original")
        st.image(pil_image, use_container_width=True)

    with st.spinner("Preprocessing image..."):
        processed = preprocess_image(pil_image)

    with col2:
        st.subheader("Preprocessed")
        st.image(processed, use_container_width=True, clamp=True)

    if st.button("🔍 Extract Text", type="primary", use_container_width=True):
        with st.spinner("Running OCR — this can take a moment..."):
            try:
                if engine.startswith("EasyOCR"):
                    raw_text = run_easyocr(processed)
                else:
                    raw_text = run_tesseract(processed)
            except Exception as e:
                st.error(
                    f"OCR failed: {e}\n\n"
                    "If using Tesseract, make sure the Tesseract binary is "
                    "installed on your system (see README.md). "
                    "If using EasyOCR, ensure it installed correctly "
                    "(`pip install easyocr`)."
                )
                raw_text = ""

        if raw_text.strip():
            final_text = format_text(raw_text)
            st.success("Text extracted successfully!")
            st.subheader("📄 Extracted Text")
            st.text_area("Editable result", final_text, height=300)

            word_count = len(final_text.split())
            char_count = len(final_text)
            st.caption(f"{word_count} words · {char_count} characters")

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.download_button(
                "⬇️ Download as .txt",
                data=final_text,
                file_name=f"extracted_text_{timestamp}.txt",
                mime="text/plain",
                use_container_width=True,
            )
        else:
            st.warning(
                "No text was detected. Try better lighting, a closer shot, "
                "or toggling different preprocessing options in the sidebar."
            )
else:
    st.info("Take a photo or upload an image above to get started.")
