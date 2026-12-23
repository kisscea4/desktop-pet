@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 바탕화면 동물을 설치합니다.
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python 3.11 이상이 필요합니다. https://www.python.org/downloads/ 에서 설치하세요.
  echo 설치 첫 화면에서 "Add python.exe to PATH"를 꼭 체크한 뒤 이 파일을 다시 실행하세요.
  goto end
)
python -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo.
  echo 필요한 파일을 받지 못했습니다. 인터넷 연결이나 회사 보안 정책을 확인하세요.
  goto end
)
python autostart.py on
python autostart.py run
echo.
echo 끝났습니다. 작업 표시줄 위를 보세요. 이 폴더를 옮기거나 지우면 동물이 뜨지 않습니다.
:end
if not "%1"=="/quiet" pause
