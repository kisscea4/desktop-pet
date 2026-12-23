"""언제 무엇을 알릴지 정한다. 화면을 모르고, 지금 시각을 받아 문구만 돌려준다."""
from datetime import datetime, timedelta

WORK = 9, 18                       # 정각 알림을 하는 시간(평일)
REST_MIN, IDLE_MIN = 50, 5         # 이만큼 이어서 쓰면 쉬라고 하고, 이만큼 손을 떼면 쉰 것으로 본다
GRACE = timedelta(minutes=5)       # 점심·퇴근 알림이 이보다 늦었으면 하지 않는다
TIMERS = 5, 10, 25
DEFAULT = {"hourly": True, "lunch": False, "lunch_at": "12:00", "leave": False, "leave_at": "18:00", "rest": False, "teams": False,
           "notes": [], "timer": None, "quiet": 0}


def at(now, hhmm):
    h, m = map(int, hhmm.split(":"))
    return now.replace(hour=h, minute=m, second=0, microsecond=0)


def hour_name(h):
    return "자정" if h == 0 else "정오" if h == 12 else f"{(h - 1) % 12 + 1}시"


class Reminders:
    """data는 그대로 설정 파일에 저장된다. 시각은 모두 초 단위 타임스탬프."""

    def __init__(self, data=None):
        self.data = {**DEFAULT, "notes": [], **{k: v for k, v in (data or {}).items() if k in DEFAULT}}
        self.last, self.used = None, 0         # 지난번에 확인한 시각, 쉬지 않고 쓴 시간(초)

    # ── 바꾸기 ──
    def start_timer(self, now, minutes):
        self.data["timer"] = {"end": now.timestamp() + minutes * 60, "min": minutes}

    def add_note(self, now, hhmm, text):
        """이미 지난 시각이면 내일로 잡는다."""
        when = at(now, hhmm)
        if when <= now:
            when += timedelta(days=1)
        self.data["notes"] = sorted(self.data["notes"] + [{"at": when.timestamp(), "text": text}], key=lambda n: n["at"])
        return when

    def quiet_for(self, now, hours=None):
        """hours가 없으면 오늘 하루"""
        end = now + timedelta(hours=hours) if hours else at(now, "00:00") + timedelta(days=1)
        self.data["quiet"] = end.timestamp()

    def is_quiet(self, now):
        return now.timestamp() < self.data["quiet"]

    # ── 확인 ──
    def check(self, now, visible=True, idle=0):
        """지금 알릴 것들 [(문구, 누를 때까지 남길까)]. 타이머와 메모는 숨어 있거나 조용히 하는 동안 미뤄 두고, 나머지는 건너뛴다."""
        last, self.last = self.last or now, now
        gap = (now - last).total_seconds()
        d, out = self.data, []
        rest = self.count_use(gap, idle)
        if not visible or self.is_quiet(now):
            return []

        if d["timer"] and now.timestamp() >= d["timer"]["end"]:
            out.append((f"{d['timer']['min']}분 타이머가 끝났어요!", True))
            d["timer"] = None
        for note in [n for n in d["notes"] if now.timestamp() >= n["at"]]:
            d["notes"].remove(note)
            out.append((f"{datetime.fromtimestamp(note['at']):%H:%M} {note['text']}", True))

        def passed(when, grace=GRACE):
            return last < when <= now and now - when < grace

        if now.weekday() < 5:
            daily = []
            if d["lunch"] and passed(at(now, d["lunch_at"])):
                daily.append("점심시간이에요! 맛있게 드세요")
            if d["leave"]:
                end = at(now, d["leave_at"])
                if passed(end):
                    daily.append("퇴근 시간이에요! 수고했어요")
                elif passed(end - timedelta(minutes=10)):
                    daily.append("퇴근 10분 전이에요!")
            if d["hourly"] and not daily and WORK[0] <= now.hour <= WORK[1] and passed(at(now, f"{now.hour}:00"), timedelta(minutes=1)):
                daily.append(f"{hour_name(now.hour)}예요!")
            out += [(x, False) for x in daily]
        if rest and d["rest"]:
            out.append((f"{REST_MIN}분이나 집중했어요. 기지개 한번 켜요!", False))
        return out

    def count_use(self, gap, idle):
        """쉬지 않고 쓴 시간을 센다. 다 찼으면 True를 돌려주고 처음부터 다시 센다. 절전 등으로 오래 비면 쉰 것이다."""
        if idle >= IDLE_MIN * 60 or gap >= IDLE_MIN * 60:
            self.used = 0
            return False
        self.used += gap
        if self.used >= REST_MIN * 60:
            self.used = 0
            return True
        return False
