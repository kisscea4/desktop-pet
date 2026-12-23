@echo off
chcp 65001 >nul
cd /d "%~dp0"
python autostart.py off
echo 자동 시작을 껐습니다. 동물을 오른쪽 클릭해 종료한 뒤 이 폴더를 지우세요.
if not "%1"=="/quiet" pause
