# exe에 함께 들어 있는 프로그램

| 프로그램 | 라이선스 | 소스 |
|---|---|---|
| Qt 6, PySide6, Shiboken6 | LGPL-3.0 | https://code.qt.io/cgit/pyside/pyside-setup.git , https://download.qt.io/ |
| Python | PSF License | https://www.python.org/ |
| Pillow | MIT-CMU | https://github.com/python-pillow/Pillow |
| PyInstaller 부트로더 | GPL-2.0 (배포 예외 조항) | https://github.com/pyinstaller/pyinstaller |

Qt와 PySide6는 고치지 않고 그대로 넣었습니다. `_internal/PySide6` 안의 DLL을 같은 버전의 다른 빌드로 바꿔 쓸 수 있습니다. 라이선스 전문은 `licenses` 폴더에 있습니다.
