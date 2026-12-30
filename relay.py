"""쪽지 전달소의 규칙. sync 하나로 끝난다: 보낼 것을 맡기고, 내 앞으로 온 것과 방 사람들을 받아 간다.

Folder는 같은 PC의 여러 펫이 폴더 하나로 주고받게 한다(시험용). 인터넷 전달소도 같은 규칙으로 만든다.
쪽지는 받는 사람이 잘 받았다고 하면(ack) 지운다. 답이 오다가 끊겨도 잃지 않으려는 것이다.
apps-script/Code.gs가 같은 규칙이다. 여기를 고치면 그쪽도 고친다.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ONLINE_SEC, KEEP_SEC = 8, 12         # 이만큼 소식이 없으면 꺼진 것으로 본다, 안 가져간 쪽지를 돌려보내기까지
PEOPLE_MAX, TEXT_MAX, NAME_MAX, BOX_MAX = 10, 60, 10, 30


def sync(room, req, now, online=ONLINE_SEC, keep=KEEP_SEC, limit=TEXT_MAX):
    """room: {"people": {id: {name, look, seen}}, "box": {id: [쪽지]}} 를 고치고 답을 돌려준다."""
    people, box = room.setdefault("people", {}), room.setdefault("box", {})
    me, name = req["id"], req["name"]
    here = lambda i: now - people[i]["seen"] <= online
    for i in [i for i in people if now - people[i]["seen"] > 7 * 86400]:       # 일주일 안 온 사람은 잊는다
        people.pop(i), box.pop(i, None)
    if req.get("leave"):
        people.pop(me, None), box.pop(me, None)
        return {"ok": True, "people": [], "in": []}
    for i in [i for i in people if i != me and people[i]["name"] == name]:
        if here(i):
            return {"ok": False, "why": "name"}
        people.pop(i), box.pop(i, None)
    if me not in people and sum(map(here, people)) >= PEOPLE_MAX:
        return {"ok": False, "why": "full"}
    people[me] = {"name": name, "look": req["look"], "seen": now}

    ack = set(req.get("ack", []))
    box[me] = [m for m in box.get(me, []) if m["mid"] + m["kind"] not in ack]

    def back(msg, to):                       # 못 전한 쪽지는 보낸 사람에게 알린다
        if msg["kind"] != "missed" and msg["from"] in people:
            box.setdefault(msg["from"], []).append({"mid": msg["mid"], "kind": "missed", "from": to, "at": now})

    for msg in req.get("out", []):
        if any(m["mid"] == msg["mid"] and m["kind"] == msg["kind"] for m in box.get(msg["to"], [])):
            continue                         # 끊겨서 두 번 온 같은 쪽지
        msg = {"mid": msg["mid"], "kind": msg["kind"], "to": msg["to"], "re": msg.get("re"), "text": msg["text"][:limit], "from": me, "at": now}
        if msg["to"] in people and here(msg["to"]) and len(box.setdefault(msg["to"], [])) < BOX_MAX:
            box[msg["to"]].append(msg)
        else:
            back(msg, msg["to"])
    for i in list(box):
        old = [m for m in box[i] if now - m["at"] > keep]
        box[i] = [m for m in box[i] if now - m["at"] <= keep]
        for m in old:
            if not m.get("given"):
                back(m, i)
    who = lambda m: people.get(m["from"], {"name": "", "look": {}})             # 그사이 나간 사람일 수도 있다
    mine = [dict(m, name=who(m)["name"], look=who(m)["look"]) for m in box[me]]
    for m in box[me]:
        m["given"] = True
    return {"ok": True, "in": mine, "people": [{"id": i, "name": p["name"], "look": p["look"], "on": here(i)} for i, p in people.items() if i != me]}


class Folder:
    """같은 PC 안의 전달소. 방마다 파일 하나이고, 여러 펫이 동시에 고치지 못하게 잠근다."""
    every, wait = 1, 20                  # 들르는 간격(초), 배달 나간 동물이 답장을 기다리는 시간

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def post(self, room, req):
        name = "".join(f"{b:02x}" for b in room.encode())[:80]
        file, lock = self.folder / f"{name}.json", self.folder / f"{name}.lock"
        end = time.time() + 3
        while True:
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
                break
            except OSError:                  # 다른 펫이 쓰는 중. 쓰다가 꺼진 펫의 잠금은 푼다
                try:
                    if time.time() - lock.stat().st_mtime > 5:
                        lock.unlink()
                except OSError:
                    pass
                if time.time() > end:
                    raise TimeoutError("전달소가 바빠요")
                time.sleep(.02)
        try:
            try:
                data = json.loads(file.read_text("utf-8"))
            except (OSError, ValueError):
                data = {}
            out = sync(data, req, time.time())
            tmp = file.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
            os.replace(tmp, file)
            return out
        finally:
            try:
                lock.unlink()
            except OSError:
                pass


FOUND = re.compile(r"[가-힣]{1,6}-[A-Z0-9]{6,12}@[A-Za-z0-9_-]{20,120}")


def pick(text):
    """받은 메시지에서 초대 코드만 골라낸다. 없으면 빈 글"""
    m = FOUND.search(text or "")
    return m[0] if m else ""


INVITE = re.compile(r"^(.{6,24})@([A-Za-z0-9_-]{20,120})$")


class Web:
    """구글 Apps Script 전달소. 주소는 초대 코드(방 코드@전달소 번호) 안에 있다.

    이름, 모습, 글은 방 코드로 만든 열쇠로 잠가서 보낸다. 전달소에는 누가 누구에게 언제 보냈는지(임의의 번호)만 보인다.
    """
    every, wait = 8, 45

    def __init__(self, base="https://script.google.com/macros/s/{}/exec"):
        self.base, self.keys = base, {}

    def key(self, room):
        if room not in self.keys:            # 방 코드를 하나씩 넣어 보며 맞히기 어렵게 일부러 느리게 만든다
            raw = hashlib.pbkdf2_hmac("sha256", room.encode(), b"desktop-pet-note-v1", 300_000, 96)
            self.keys[room] = raw[:32], raw[32:64], raw[64:].hex()
        return self.keys[room]

    @staticmethod
    def stream(key, nonce, n):
        out = b"".join(hmac.digest(key, nonce + i.to_bytes(4, "big"), "sha256") for i in range(n // 32 + 1))
        return out[:n]

    def lock(self, room, about, data):
        enc, mac, _ = self.key(room)
        raw, nonce = json.dumps(data, ensure_ascii=False).encode(), os.urandom(16)
        raw += b" " * (-len(raw) % 64)       # 길이로 내용을 짐작하지 못하게 64바이트씩 맞춘다
        body = nonce + bytes(a ^ b for a, b in zip(raw, self.stream(enc, nonce, len(raw))))
        return base64.urlsafe_b64encode(hmac.digest(mac, about.encode() + b"|" + body, "sha256") + body).decode()

    def unlock(self, room, about, blob):
        """열쇠가 다르거나 누가 고친 것이면 None"""
        try:
            enc, mac, _ = self.key(room)
            raw = base64.urlsafe_b64decode(blob)
            tag, body = raw[:32], raw[32:]
            if len(body) < 16 or not hmac.compare_digest(tag, hmac.digest(mac, about.encode() + b"|" + body, "sha256")):
                return None
            return json.loads(bytes(a ^ b for a, b in zip(body[16:], self.stream(enc, body[:16], len(body) - 16))))
        except (ValueError, TypeError):
            return None

    def post(self, invite, req):
        room, number = INVITE.match(invite).groups()
        _, mac, where = self.key(room)
        wire = {"room": where, "id": req["id"], "name": hmac.digest(mac, b"name|" + req["name"].encode(), "sha256").hex()[:24],
                "look": self.lock(room, "card|" + req["id"], {"name": req["name"], "look": req["look"]}), "ack": req.get("ack", []), "leave": bool(req.get("leave")),
                "out": [{**{k: m.get(k) for k in ("mid", "to", "kind", "re")}, "text": self.lock(room, f"text|{req['id']}|{m['mid']}", m["text"])} for m in req.get("out", [])]}
        call = urllib.request.Request(self.base.format(number), json.dumps(wire).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(call, timeout=25) as r:
            answer = json.loads(r.read(400_000))
        if not answer["ok"]:
            if answer["why"] not in ("name", "full"):
                raise OSError(answer["why"])
            return answer
        people, got = [], []
        for p in answer["people"]:
            card = self.unlock(room, "card|" + p["id"], p["look"])
            if card:
                people.append({"id": p["id"], "on": p["on"], **card})
        for m in answer["in"]:
            card = self.unlock(room, "card|" + m["from"], m.get("look")) or {"name": "", "look": {}}
            text = "" if m["kind"] == "missed" else self.unlock(room, f"text|{m['from']}|{m['mid']}", m["text"])
            if text is not None:
                got.append({**m, **card, "text": text})
        return {"ok": True, "people": people, "in": got}
