from pathlib import Path
import json
import os
import re

import fitz             # PyMuPDF
from PIL import Image, ImageEnhance
import pytesseract
from pytesseract import Output
from bs4 import BeautifulSoup as BS

# ===== Tesseract 자동 설정 (Windows) =====
if os.name == 'nt':  # Windows
    possible_paths = [
        r'F:\Tesseract-OCR\tesseract.exe',  # 사용자 경로
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe'.format(os.getenv('USERNAME', ''))
    ]
    
    tesseract_found = False
    for path in possible_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"OK: Tesseract 경로 설정: {path}")
            tesseract_found = True
            break
    
    if not tesseract_found:
        print("WARNING: Tesseract 실행 파일을 찾을 수 없습니다.")
        print("OCR 기능이 작동하지 않을 수 있습니다.")
else:
    # Linux/Mac은 PATH에서 자동으로 찾음
    print("OK: Tesseract 경로 확인 (Linux/Mac)")

# ===== 설정 =====
PDF_PATH = Path(r"F:\dev\KBSI\pdf\7-10.pdf")
OUT_DIR = Path(r"F:\dev\KBSI\pdf\7-10")

DPI = 500                                # 렌더링 해상도
ZOOM = DPI / 72.0
TESS_LANG = "kor+eng"

HEADER_TOP_RATIO = 0.25                  # 상단 25% → 카테고리 영역
BOTTOM_EXCLUDE_RATIO = 0.93              # 하단 7% → 페이지 번호 영역 제외


# =========================================
# OCR 전·후처리 유틸
# =========================================
def preprocess_for_ocr(img: Image.Image) -> Image.Image:
    """OCR 전에 이미지 전처리 (그레이스케일 + 확대 + 대비 강화)"""
    gray = img.convert("L")
    w, h = gray.size
    gray = gray.resize((int(w * 1.5), int(h * 1.5)), Image.LANCZOS)
    enhancer = ImageEnhance.Contrast(gray)
    gray = enhancer.enhance(1.5)
    return gray


def ocr_page_to_lines(pil_img: Image.Image, lang: str = TESS_LANG):
    """
    페이지 전체를 OCR 해서 줄(line) 리스트로 변환.
    각 원소: {"top": y_pixel, "text": "한 줄 텍스트"}
    """
    img_for_ocr = preprocess_for_ocr(pil_img)

    data = pytesseract.image_to_data(
        img_for_ocr,
        lang=lang,
        output_type=Output.DICT,
        config="--psm 6 --oem 1 -c preserve_interword_spaces=1",
    )

    n = len(data["level"])
    lines_map = {}  # key=(block, par, line) → {"top":..., "words":[(x, text), ...]}

    for i in range(n):
        text = data["text"][i].strip()
        if not text:
            continue

        block = data["block_num"][i]
        par = data["par_num"][i]
        line = data["line_num"][i]
        key = (block, par, line)

        top = data["top"][i]
        left = data["left"][i]

        entry = lines_map.get(key)
        if entry is None:
            entry = {"top": top, "words": []}
            lines_map[key] = entry
        else:
            entry["top"] = min(entry["top"], top)

        entry["words"].append((left, text))

    lines = []
    for entry in lines_map.values():
        words_sorted = sorted(entry["words"], key=lambda w: w[0])
        line_text = " ".join(w for (_, w) in words_sorted)
        if line_text.strip():
            lines.append({"top": entry["top"], "text": line_text})

    lines.sort(key=lambda ln: ln["top"])
    return lines


def clean_join(lines):
    """줄 리스트 → 여러 줄 문자열로 합치기"""
    texts = [ln["text"].strip() for ln in lines if ln["text"].strip()]
    return "\n".join(texts)


def korean_ratio(s: str) -> float:
    """문자열에서 한글 비율 대략 계산"""
    s = "".join(ch for ch in s if not ch.isspace())
    if not s:
        return 0.0
    total = len(s)
    kor = sum(1 for ch in s if "가" <= ch <= "힣")
    return kor / total


def filter_noisy_lines(text: str,
                       min_len: int = 2,          # ← 3글자(사용자)도 살리기 위해 2로 완화
                       min_kor_ratio: float = 0.3) -> str:
    """
    카테고리용 라인 필터:
    - 너무 짧은 라인 제거
    - 한글 비율이 너무 낮고 숫자도 없는 라인 제거
    """
    lines = text.splitlines()
    keep = []
    for ln in lines:
        t = ln.strip()
        if len(t) < min_len:
            continue
        if korean_ratio(t) < min_kor_ratio and not any(ch.isdigit() for ch in t):
            continue
        keep.append(t)
    return "\n".join(keep)


def squeeze_korean_spaces(text: str) -> str:
    """
    한글-한글 사이의 공백 제거.
    예) '분 석 신 청' → '분석신청'
    """
    return re.sub(r"(?<=[가-힣])\s+(?=[가-힣])", "", text)


# =========================================
# body_text 전용: 단계(step) 추출
# =========================================
ACTION_VERBS = ["클릭", "작성", "선택", "송부", "저장", "입력", "조회", "확인", "합니다"]


def build_body_text_from_steps(raw_body_text: str,
                               max_extra_lines: int = 2,
                               min_step_kor_ratio: float = 0.35):
    """
    raw_body_text:
      - '@ ...' 로 시작하는 줄을 step 시작점으로 보고
      - 그 뒤의 한글 위주 줄을 최대 max_extra_lines 개까지만 붙여서 step으로 묶음
      - 행동 동사가 전혀 없는 step이나 한글 비율이 너무 낮은 step은 제거
    """
    lines = [ln for ln in raw_body_text.splitlines() if ln.strip()]
    n = len(lines)
    i = 0
    raw_steps = []

    while i < n:
        line = lines[i].lstrip()
        if line.startswith("@"):
            # 이 줄에서 step 시작
            first = line.lstrip("@").strip()
            chunk_lines = [first]

            used_extra = 0
            i += 1
            while i < n:
                nxt = lines[i]
                s = nxt.strip()
                if not s:
                    i += 1
                    continue
                # 다음 step 시작이면 종료
                if s.lstrip().startswith("@"):
                    break
                # 한글 비율이 어느 정도 있는 줄만 step에 포함
                if korean_ratio(s) >= 0.3 and used_extra < max_extra_lines:
                    chunk_lines.append(s)
                    used_extra += 1
                i += 1

            chunk_text = " ".join(chunk_lines)
            # 한글 사이 공백 줄이고, 과도한 공백 정리
            chunk_text = squeeze_korean_spaces(chunk_text)
            chunk_text = re.sub(r"\s+", " ", chunk_text).strip()
            raw_steps.append(chunk_text)
        else:
            i += 1

    step_texts = []
    for txt in raw_steps:
        if korean_ratio(txt) < min_step_kor_ratio:
            continue
        # 행동 동사가 하나도 없으면 테이블 헤더일 가능성이 크므로 스킵
        if not any(v in txt for v in ACTION_VERBS):
            continue
        step_texts.append(txt)

    numbered = [f"{idx}. {txt}" for idx, txt in enumerate(step_texts, start=1)]
    body_text = "\n".join(numbered)
    return body_text, step_texts


# =========================================
# HTML 생성 유틸
# =========================================
def build_html(page_index: int,
               category_text: str,
               body_text: str,
               category_image_rel: str,
               page_image_rel: str) -> str:
    soup = BS(
        "<!doctype html><html><head><meta charset='utf-8'></head><body></body></html>",
        "lxml",
    )

    style_tag = soup.new_tag("style")
    style_tag.string = """
.kb-section {
    max-width: 960px;
    margin: 1.5rem auto;
    font-family: system-ui, -apple-system, BlinkMacSystemFont,
                 'Segoe UI', sans-serif;
}
.kb-category {
    display: flex;
    gap: 1rem;
    align-items: center;
    margin-bottom: 1rem;
}
.kb-category img {
    width: 180px;
    max-width: 30%;
    border-radius: 8px;
}
.kb-category-text {
    font-weight: 700;
    line-height: 1.4;
    white-space: pre-line;
}
.kb-main-image {
    border: 1px solid #ddd;
    border-radius: 8px;
    overflow: hidden;
    margin: 0.75rem 0;
}
.kb-main-image img {
    width: 100%;
    display: block;
}
.kb-body-text {
    margin-top: 0.75rem;
    line-height: 1.6;
    white-space: pre-line;  /* \\n 보존 */
}
    """
    soup.head.append(style_tag)

    body = soup.body
    section = soup.new_tag("div", **{"class": "kb-section"})

    # 상단 카테고리
    cat_div = soup.new_tag("div", **{"class": "kb-category"})
    cat_img = soup.new_tag(
        "img",
        src=category_image_rel,
        alt=f"page_{page_index:03d}_category",
    )
    cat_div.append(cat_img)

    cat_text_div = soup.new_tag("div", **{"class": "kb-category-text"})
    cat_text_div.string = category_text or f"페이지 {page_index}"
    cat_div.append(cat_text_div)
    section.append(cat_div)

    # 메인 이미지
    main_img_wrap = soup.new_tag("div", **{"class": "kb-main-image"})
    main_img = soup.new_tag(
        "img",
        src=page_image_rel,
        alt=f"page_{page_index:03d}_full",
    )
    main_img_wrap.append(main_img)
    section.append(main_img_wrap)

    # body_text (단계 설명)
    if body_text:
        body_div = soup.new_tag("div", **{"class": "kb-body-text"})
        body_div.string = body_text
        section.append(body_div)

    body.append(section)
    return str(soup)


# =========================================
# 출력 폴더 준비
# =========================================
OUT_DIR.mkdir(parents=True, exist_ok=True)
IMAGES_DIR = OUT_DIR / "images"
PAGES_DIR = OUT_DIR / "pages"
IMAGES_DIR.mkdir(exist_ok=True)
PAGES_DIR.mkdir(exist_ok=True)


# =========================================
# 메인 루프
# =========================================
doc = fitz.open(str(PDF_PATH))
meta_all = []

for page_index in range(len(doc)):
    page = doc[page_index]
    page_no = page_index + 1

    # ----- 1) 페이지 렌더링 -----
    mat = fitz.Matrix(ZOOM, ZOOM)
    pix = page.get_pixmap(matrix=mat, alpha=False)

    mode = "RGB" if pix.n < 4 else "RGBA"
    img_w, img_h = pix.width, pix.height
    pil_img = Image.frombytes(mode, (img_w, img_h), pix.samples)

    page_name = f"page_{page_no:03d}"
    page_img_path = IMAGES_DIR / f"{page_name}.png"
    pil_img.save(page_img_path)

    # 상단 카테고리 영역 이미지
    cat_bottom_px = int(img_h * HEADER_TOP_RATIO)
    cat_crop = pil_img.crop((0, 0, img_w, cat_bottom_px))
    cat_img_path = IMAGES_DIR / f"{page_name}_category.png"
    cat_crop.save(cat_img_path)

    # ----- 2) OCR → 줄 리스트 -----
    lines = ocr_page_to_lines(pil_img, lang=TESS_LANG)

    header_threshold = img_h * HEADER_TOP_RATIO
    bottom_threshold = img_h * BOTTOM_EXCLUDE_RATIO

    category_lines = [ln for ln in lines if ln["top"] < header_threshold]
    body_lines = [
        ln for ln in lines if header_threshold <= ln["top"] < bottom_threshold
    ]

    raw_category_text = clean_join(category_lines)
    raw_body_text = clean_join(body_lines)

    # ----- 3) 카테고리 텍스트 후처리 -----
    category_text = squeeze_korean_spaces(
        filter_noisy_lines(raw_category_text)
    )

    # ----- 4) body_text = step 리스트에서 구성 -----
    body_text, step_list = build_body_text_from_steps(raw_body_text)

    # ----- 5) HTML 생성 -----
    html_str = build_html(
        page_index=page_no,
        category_text=category_text,
        body_text=body_text,
        category_image_rel=f"../images/{cat_img_path.name}",
        page_image_rel=f"../images/{page_img_path.name}",
    )
    html_path = PAGES_DIR / f"{page_name}.html"
    html_path.write_text(html_str, encoding="utf-8")

    # ----- 6) 메타 데이터 -----
    meta = {
        "page": page_no,
        "page_image": f"images/{page_img_path.name}",
        "category_image": f"images/{cat_img_path.name}",
        "category_text": category_text,
        "body_text": body_text,
        "step_list": step_list,
        "raw_category_text": raw_category_text,
        "raw_body_text": raw_body_text,
        "height_px": img_h,
        "header_top_ratio": HEADER_TOP_RATIO,
        "bottom_exclude_ratio": BOTTOM_EXCLUDE_RATIO,
    }
    meta_all.append(meta)

# 전체 메타 저장
meta_path = OUT_DIR / "pages_meta.json"
meta_path.write_text(
    json.dumps(meta_all, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(f"완료! HTML: {PAGES_DIR}, 이미지: {IMAGES_DIR}, 메타: {meta_path}")