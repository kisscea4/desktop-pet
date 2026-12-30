"""모니터 스냅샷(/api/snapshot) → 고래가 할 행동. 화면·시계에 기대지 않는다."""

ASK_MAX_SEC, ERROR_MAX_SEC, DONE_SEC = 7200, 600, 20


def five_hour(snap):
    """5시간 한도 %. 모르거나 창이 끝났으면 None."""
    lim = ((snap or {}).get("limits") or {}).get("5h")
    return lim["pct"] if lim and lim.get("verdict") != "reset" else None


def decide(snap, now):
    """(행동, 관련 세션 항목 또는 None). 행동: offline|ask|error|done|full|work|sleep"""
    if not snap:
        return "offline", None
    items = [i for i in snap["live"]["items"] if not i.get("stale")]

    def pick(states, max_sec, unseen):
        hits = [i for i in items if i["state"] in states and now - i["state_ts"] < max_sec
                and not (unseen and i["seen"])]
        return max(hits, key=lambda i: i["state_ts"], default=None)

    for action, hit in (("ask", pick(("waiting",), ASK_MAX_SEC, False) or pick(("decision",), ASK_MAX_SEC, True)),
                        ("error", pick(("error",), ERROR_MAX_SEC, True)),
                        ("done", pick(("done",), DONE_SEC, False))):
        if hit:
            return action, hit
    if (five_hour(snap) or 0) >= 100:
        return "full", None
    return ("work" if any(i["state"] == "working" for i in items) else "sleep"), None


def finished(snap, now, within=15):
    """방금 답변을 마친 세션. 질문으로 끝나면 '결정 필요'가 되므로 함께 본다. 이미 열어 본 세션도 포함한다."""
    hits = [i for i in ((snap or {}).get("live") or {}).get("items", [])
            if i["state"] in ("done", "decision") and 0 <= now - i["state_ts"] < within]
    return max(hits, key=lambda i: i["state_ts"], default=None)


def pending(snap, now):
    """아직 확인하지 않은 가장 최근 세션(완료·결정·승인 대기·오류). 고래를 누르면 이 세션으로 간다."""
    hits = [i for i in ((snap or {}).get("live") or {}).get("items", [])
            if i["state"] in ("done", "decision", "waiting", "error") and not i["seen"] and not i.get("stale")
            and now - i["state_ts"] < ASK_MAX_SEC]
    return max(hits, key=lambda i: i["state_ts"], default=None)


def speed(pct):
    """초당 이동 거리(논리 픽셀). 한도를 쓸수록 몸이 커지고 느려진다."""
    return 24 if (pct or 0) >= 90 else 40 if (pct or 0) >= 50 else 60


STAGE_PCT = (30, 50, 90)        # 5시간 한도 사용률이 이만큼 되면 다음 단계로 진화


def stage(snap):
    """5시간 한도 사용률로 정하는 진화 단계(0~3). 스냅샷이 없으면 None, 한도가 초기화되면 0."""
    if not snap:
        return None
    return stage_of(five_hour(snap) or 0)


def stage_of(pct):
    return sum(pct >= limit for limit in STAGE_PCT)
