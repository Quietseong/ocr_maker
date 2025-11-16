from pathlib import Path
import json
from docx import Document
from docx.shared import Inches
from docx.oxml.ns import qn
from docx.shared import Pt

BASE = Path(r"F:\dev\KBSI\pdf\7-10")      # pages_meta.json, images/ 있는 폴더
META_PATH = BASE / "pages_meta.json"

data = json.loads(META_PATH.read_text(encoding="utf-8"))

# 새 문서
doc = Document()

# 기본 폰트(한글) 설정 – 선택사항이지만 가독성↑
style = doc.styles["Normal"]
style.font.name = "맑은 고딕"
style._element.rPr.rFonts.set(qn("w:eastAsia"), "맑은 고딕")
style.font.size = Pt(11)

for item in data:
    page = item["page"]
    category_text = (item.get("category_text") or "").strip()
    step_list = item.get("step_list") or []
    page_rel = item.get("page_image")  # 예: "images/page_002.png"

    # --- 제목 ---
    title = category_text if category_text else f"페이지 {page}"
    doc.add_heading(title, level=2)
    doc.add_paragraph("")  # 한 줄 띄우기

    # --- 단계(step) 텍스트 ---
    if step_list:
        for i, step in enumerate(step_list, 1):
            para = doc.add_paragraph(f"{i}. {step}")
    else:
        # step_list가 비었다면 body_text라도 넣기
        body_text = (item.get("body_text") or "").strip()
        if body_text:
            doc.add_paragraph(body_text)

    doc.add_paragraph("")  # 한 줄 띄우기

    # --- 스크린샷 이미지 1장 ---
    if page_rel:
        img_path = (BASE / page_rel).resolve()
        if img_path.exists():
            # 폭 5인치 정도로 삽입 (조절 가능)
            doc.add_picture(str(img_path), width=Inches(5))
            doc.add_paragraph("")

    # --- 섹션 구분용 빈 줄 두 개 ---
    doc.add_paragraph("")
    doc.add_paragraph("")

# 저장
out_path = BASE / "7-10.docx"
doc.save(str(out_path))
print("생성 완료:", out_path)
