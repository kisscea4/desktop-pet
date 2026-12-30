# exe에 함께 들어 있는 프로그램

| 프로그램 | 라이선스 | 소스 |
|---|---|---|
| Qt 6, PySide6, Shiboken6 | LGPL-3.0 | https://code.qt.io/cgit/pyside/pyside-setup.git , https://download.qt.io/ |
| Python | PSF License | https://www.python.org/ |
| Pillow | MIT-CMU | https://github.com/python-pillow/Pillow |
| PyInstaller 부트로더 | GPL-2.0 (배포 예외 조항) | https://github.com/pyinstaller/pyinstaller |

Qt와 PySide6는 고치지 않고 그대로 넣었습니다. `_internal/PySide6` 안의 DLL을 같은 버전의 다른 빌드로 바꿔 쓸 수 있습니다. 라이선스 전문은 `licenses` 폴더에 있습니다.

## 사용량 수집

| 프로그램 | 라이선스 | 소스 |
|---|---|---|
| Usage Monitor 0.1.1 (lepela) | MPL-2.0 | https://github.com/lepela/usage-monitor , 이 앱에 넣은 부분은 `source/usage_monitor` |
| FastAPI, Starlette, Uvicorn, Pydantic과 그 의존 패키지 | MIT, BSD, Apache-2.0 등 | https://pypi.org/ , 전문은 `licenses` 폴더 |

Usage Monitor의 수집 부분을 고치지 않고 넣었습니다(위젯, 트레이, 대시보드는 뺐습니다). 사용량 창(`source/panel.py`)의 문구와 계산 규칙은 Usage Monitor 위젯을 따랐고 MPL-2.0을 따릅니다. 라이선스 전문은 `source/usage_monitor/LICENSE`에 있습니다. Usage Monitor 제작자가 이 앱을 만들거나 보증한 것은 아닙니다.
