"""함께 넣은 usage_monitor(MPL-2.0, 고치지 않음)를 이 앱 안에서 돌린다.

값의 흐름: Claude Code ─(OTel 로그, um-hook.exe)─▶ 이 앱의 수신기(127.0.0.1) ─▶ 사용량 창
이미 Usage Monitor를 따로 쓰는 PC에서는 그쪽 수신기와 연결을 그대로 쓴다.
"""
import logging
import re
import threading
import time
from pathlib import Path

from usage_monitor import config, connect as claude

_server = None                         # 수신기 스레드
_link = (0, "none")                    # (확인한 때, 연결 상태). 설정 파일을 그리기마다 읽지 않게


def snapshot_url():
    cfg = config.load()
    return config.with_token(f"http://127.0.0.1:{cfg.port}/api/snapshot", cfg.auth_token)


def session_url(app_session_id):
    """Claude 앱의 그 세션을 여는 링크. 모르는 세션이면 앱만 연다."""
    if re.fullmatch(r"local_[A-Za-z0-9-]{1,64}", app_session_id or ""):
        return f"claude://code/continue?session={app_session_id}"
    return "claude://"


def hook_command():
    """설정에 등록된 우리 쪽 hook 명령. 없으면 None. 설정을 읽지 못하면 ValueError·OSError"""
    hooks = claude._load(claude.default_paths()["settings"]).get("hooks") or {}
    return next((h["command"] for groups in hooks.values() for g in groups or [] for h in g.get("hooks") or []
                 if claude._ours(h.get("command"))), None)


def _state():
    try:
        cmd = hook_command()
    except (OSError, ValueError, AttributeError, TypeError):
        return "none"
    if not cmd:
        return "none"
    exe = claude.default_hook_exe()
    return "ours" if exe and exe.as_posix().lower() in cmd.lower() else "other"


def link(fresh=True):
    """none: 연결 안 됨 / ours: 이 앱이 연결함 / other: 따로 설치한 Usage Monitor가 연결함"""
    global _link
    if fresh or time.monotonic() - _link[0] > 5:
        _link = time.monotonic(), _state()
    return _link[1]


def hint():
    """사용량을 아직 받지 못할 때 창에 보일 두 줄"""
    return ("Claude와 연결해 주세요", "오른쪽 클릭 → Claude와 다시 연결") if link(False) == "none" else ("준비하고 있어요", "잠시만 기다려 주세요")


def connect():
    """Claude Code 설정에 등록하고, 건너뛴 항목의 설명을 돌려준다."""
    hook_command()                     # 설정 파일이 깨졌으면 여기서 멈춘다. 아무것도 바꾸지 않은 상태다
    return claude.connect(port=config.load().port)["skipped"]


def disconnect():
    claude.disconnect()


def repair():
    """연결해 둔 뒤 앱 폴더를 옮겼으면 새 위치로 고친다. 다른 프로그램의 연결은 건드리지 않는다."""
    try:
        cmd = hook_command()
        old = re.match(r'"([^"]+um-hook\.exe)"', cmd or "")
        if old and claude.FROZEN and not Path(old[1]).exists():
            connect()
    except (OSError, ValueError, AttributeError, TypeError):
        pass


def keep_receiving(snap):
    """연결되어 있는데 응답하는 수신기가 없으면 이 앱 안에서 띄운다."""
    global _server
    if snap or link(False) == "none" or _server and _server.is_alive():
        return
    _server = threading.Thread(target=_serve, name="receiver", daemon=True)
    _server.start()


def _serve():
    import urllib.request
    try:
        urllib.request.urlopen(snapshot_url(), timeout=3).close()
        return                         # 다른 수신기가 이미 있다
    except OSError:
        pass
    import uvicorn
    from usage_monitor import receiver
    cfg = config.load()
    if not logging.getLogger().handlers:
        receiver.setup_logging(cfg)
    try:
        uvicorn.Server(uvicorn.Config(receiver.create_app(cfg), host=cfg.bind, port=cfg.port, log_level="warning")).run()
    except BaseException as e:         # 포트가 겹치면 uvicorn이 SystemExit을 낸다
        receiver.log.error("수신기 종료: %r", e)
        time.sleep(5)
