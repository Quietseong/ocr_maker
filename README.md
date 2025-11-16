# PDF to HTML Converter

이미지가 포함된 PDF 파일을 HTML로 변환하는 간단한 도구입니다.

## 주요 기능

- PDF의 텍스트와 이미지를 HTML로 변환
- 이미지는 base64로 인코딩되어 HTML에 직접 포함
- Tesseract OCR을 통한 이미지 텍스트 추출 (선택사항)
- 간단하고 직관적인 사용법

## 설치 및 설정

### 1. 자동 설정 (권장)

```bash
python setup_dependencies.py
```

### 2. 수동 설정

```bash
# Python 패키지 설치
uv add PyMuPDF Pillow pytesseract

# 또는 pip 사용
pip install PyMuPDF Pillow pytesseract
```

### 3. Tesseract OCR 설치 (선택사항)

**Windows:**
1. https://github.com/UB-Mannheim/tesseract/wiki 방문
2. Windows용 설치 파일 다운로드
3. 설치 시 'Additional language data'에서 Korean 선택

**macOS:**
```bash
brew install tesseract tesseract-lang
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-kor
```

## 사용법

### 🚀 두 가지 변환 옵션

#### 1. 기본 변환 (convert_pdf.py)
- 빠른 변환
- 모든 이미지 포함
- 기본적인 레이아웃

```bash
python convert_pdf.py
```

#### 2. 고급 변환 (convert_pdf_advanced.py) ⭐ 추천
- 더 나은 레이아웃과 디자인
- OCR 텍스트 추출 (Tesseract 필요)
- 이미지 최적화
- 반응형 디자인
- 네비게이션 포함

```bash
python convert_pdf_advanced.py
```

### 프로그래밍 방식 사용

```python
# 기본 변환
from convert_pdf import PDFToHTMLConverter
converter = PDFToHTMLConverter("input.pdf")
converter.convert_to_html("문서 제목")
converter.close()

# 고급 변환
from convert_pdf_advanced import AdvancedPDFConverter
converter = AdvancedPDFConverter("input.pdf", "output.html")
converter.convert_to_html("문서 제목")
converter.close()
```

### 파일 경로 수정

각 파일의 `main()` 함수에서 경로를 수정하세요:

```python
def main():
    pdf_path = r"F:\dev\KBSI\pdf\your-file.pdf"  # 여기를 수정
    # ...
```

## 출력 결과

### 기본 변환
- 단순한 HTML 레이아웃
- 모든 이미지 포함 (파일 크기 큼)
- 기본적인 텍스트 추출

### 고급 변환 ⭐
- **현대적인 디자인**: 깔끔하고 전문적인 레이아웃
- **OCR 텍스트**: 이미지에서 추출된 텍스트 표시
- **이미지 최적화**: JPEG 압축으로 파일 크기 최적화
- **반응형**: 모바일/태블릿에서도 잘 보임
- **네비게이션**: 페이지 간 빠른 이동
- **인쇄 최적화**: 프린트할 때 깔끔하게 출력

### 파일 크기 비교 (예시)
- 기본 변환: `7-10.html` (4.6MB)
- 고급 변환: `7-10_advanced.html` (941KB) - **80% 절약!**

## 문제 해결

### 파일명 오류
```
can't open file 'convert_pdf.py': No such file or directory
```
→ 파일명이 `convert_pdf.py`인지 확인하세요.

### Tesseract 오류
```
WARNING: Tesseract가 설치되지 않았습니다
```
→ OCR 기능은 비활성화되지만 이미지 변환은 정상 작동합니다.

### 유니코드 오류
```
UnicodeEncodeError: 'cp949' codec can't encode character
```
→ 이미 수정되었습니다. 최신 버전을 사용하세요.

## 기술 스택

- **PyMuPDF**: PDF 파싱 및 이미지 추출
- **Pillow**: 이미지 처리 및 리사이징
- **pytesseract**: OCR (선택사항)
- **Python 3.12+**: 타입 힌팅 및 최신 기능 활용

## 라이센스

MIT License
