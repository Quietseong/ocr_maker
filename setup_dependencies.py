"""
PDF 변환 도구 의존성 설치 및 설정 스크립트
"""
import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(cmd: str) -> bool:
    """명령어 실행"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"OK: {cmd}")
            return True
        else:
            print(f"ERROR: {cmd}")
            print(f"  {result.stderr}")
            return False
    except Exception as e:
        print(f"ERROR: {cmd} - {e}")
        return False

def install_python_packages():
    """Python 패키지 설치"""
    print("\n=== Python 패키지 설치 ===")
    
    packages = [
        "PyMuPDF>=1.26.6",
        "Pillow>=12.0.0", 
        "pytesseract>=0.3.13"
    ]
    
    for package in packages:
        print(f"설치 중: {package}")
        if not run_command(f"uv add {package}"):
            print(f"uv 실패, pip로 재시도...")
            run_command(f"pip install {package}")

def check_tesseract():
    """Tesseract 설치 확인"""
    print("\n=== Tesseract OCR 확인 ===")
    
    # Windows에서 일반적인 설치 경로들
    if platform.system() == "Windows":
        possible_paths = [
            r'F:\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"OK: Tesseract 발견: {path}")
                return True
        
        print("WARNING: Tesseract가 설치되지 않았습니다.")
        print("\n=== Tesseract 설치 방법 ===")
        print("1. https://github.com/UB-Mannheim/tesseract/wiki 방문")
        print("2. Windows용 설치 파일 다운로드")
        print("3. 설치 시 'Additional language data' 에서 Korean 선택")
        print("4. 설치 완료 후 이 스크립트를 다시 실행하세요")
        
        return False
    
    else:
        # Linux/Mac
        result = subprocess.run("tesseract --version", shell=True, capture_output=True)
        if result.returncode == 0:
            print("OK: Tesseract 설치됨")
            return True
        else:
            print("WARNING: Tesseract가 설치되지 않았습니다.")
            print("\n=== Tesseract 설치 방법 ===")
            if platform.system() == "Darwin":  # macOS
                print("brew install tesseract")
                print("brew install tesseract-lang")
            else:  # Linux
                print("sudo apt-get install tesseract-ocr")
                print("sudo apt-get install tesseract-ocr-kor")
            
            return False

def test_conversion():
    """변환 테스트"""
    print("\n=== 변환 테스트 ===")
    
    pdf_path = Path("pdf/7-10.pdf")
    if pdf_path.exists():
        print(f"테스트 파일 발견: {pdf_path}")
        if run_command("python convert_pdf.py"):
            print("OK: 변환 테스트 성공!")
            return True
        else:
            print("ERROR: 변환 테스트 실패")
            return False
    else:
        print(f"WARNING: 테스트 파일이 없습니다: {pdf_path}")
        print("pdf/ 폴더에 PDF 파일을 넣고 convert_pdf.py의 경로를 수정하세요.")
        return False

def main():
    """메인 실행"""
    print("="*60)
    print("PDF 변환 도구 설정")
    print("="*60)
    
    # 1. Python 패키지 설치
    install_python_packages()
    
    # 2. Tesseract 확인
    tesseract_ok = check_tesseract()
    
    # 3. 변환 테스트
    if tesseract_ok:
        test_conversion()
    else:
        print("\nTesseract 설치 후 다시 실행하세요:")
        print("python setup_dependencies.py")
    
    print("\n" + "="*60)
    print("설정 완료!")
    print("="*60)

if __name__ == "__main__":
    main()
