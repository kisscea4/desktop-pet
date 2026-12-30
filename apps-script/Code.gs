/**
 * 바탕화면 동물 쪽지 전달소.
 * 펫이 몇 초마다 들러 보낼 쪽지를 맡기고 자기 앞으로 온 것을 가져간다.
 * 이름과 내용은 잠긴 채로만 지나가고, 캐시에만 잠깐 둔다(길어야 6시간). 시트·드라이브·메일은 쓰지 않는다.
 * 규칙은 relay.py의 sync와 같다.
 */
var ONLINE = 45, KEEP = 60, PEOPLE_MAX = 10, BOX_MAX = 30, TEXT_LIMIT = 700;

function doGet() {
  return reply_({ ok: true, hello: "desktop-pet-note" });
}

function doPost(e) {
  var req;
  try {
    if (e.postData.contents.length > 60000) throw new Error("big");
    req = check_(JSON.parse(e.postData.contents));
  } catch (err) {
    return reply_({ ok: false, why: "bad" });
  }
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(8000)) return reply_({ ok: false, why: "busy" });
  try {
    var cache = CacheService.getScriptCache(), key = "room-" + req.room;
    var room = JSON.parse(cache.get(key) || "{}");
    var answer = sync_(room, req, Date.now() / 1000);
    cache.put(key, JSON.stringify(room), 21600);
    return reply_(answer);
  } catch (err) {
    return reply_({ ok: false, why: "error" });
  } finally {
    lock.releaseLock();
  }
}

function reply_(data) {
  return ContentService.createTextOutput(JSON.stringify(data)).setMimeType(ContentService.MimeType.JSON);
}

/** 모양이 맞는 것만 통과시킨다. */
function check_(r) {
  function id(v) { if (typeof v !== "string" || !/^[A-Za-z0-9_-]{1,64}$/.test(v)) throw new Error("id"); return v; }
  function blob(v) { if (typeof v !== "string" || v.length > TEXT_LIMIT || !/^[A-Za-z0-9_=-]*$/.test(v)) throw new Error("blob"); return v; }
  return {
    room: id(r.room), id: id(r.id), name: id(r.name), look: blob(r.look), leave: r.leave === true,
    ack: (r.ack || []).slice(0, 60).map(id),
    out: (r.out || []).slice(0, 20).map(function (m) {
      if (m.kind !== "note" && m.kind !== "reply") throw new Error("kind");
      return { mid: id(m.mid), to: id(m.to), kind: m.kind, re: m.re ? id(m.re) : null, text: blob(m.text) };
    })
  };
}

function sync_(room, req, now) {
  var people = room.people = room.people || {}, box = room.box = room.box || {}, me = req.id;
  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function here(i) { return now - people[i].seen <= ONLINE; }
  if (req.leave) {
    delete people[me]; delete box[me];
    return { ok: true, people: [], "in": [] };
  }
  var same = Object.keys(people).filter(function (i) { return i !== me && people[i].name === req.name; });
  for (var s = 0; s < same.length; s++) {
    if (here(same[s])) return { ok: false, why: "name" };
    delete people[same[s]]; delete box[same[s]];
  }
  if (!has(people, me)) {
    if (Object.keys(people).filter(here).length >= PEOPLE_MAX) return { ok: false, why: "full" };
    var away = Object.keys(people).filter(function (i) { return !here(i); }).sort(function (a, b) { return people[a].seen - people[b].seen; });
    while (Object.keys(people).length >= 2 * PEOPLE_MAX && away.length) { var o = away.shift(); delete people[o]; delete box[o]; }
  }
  people[me] = { name: req.name, look: req.look, seen: now };
  box[me] = (box[me] || []).filter(function (m) { return req.ack.indexOf(m.mid + m.kind) < 0; });

  function back(msg, to) {
    if (msg.kind !== "missed" && has(people, msg.from)) {
      (box[msg.from] = box[msg.from] || []).push({ mid: msg.mid, kind: "missed", from: to, at: now });
    }
  }
  req.out.forEach(function (m) {
    if ((box[m.to] || []).some(function (x) { return x.mid === m.mid && x.kind === m.kind; })) return;
    var msg = { mid: m.mid, kind: m.kind, to: m.to, re: m.re, text: m.text, from: me, at: now };
    if (has(people, m.to) && here(m.to) && (box[m.to] = box[m.to] || []).length < BOX_MAX) box[m.to].push(msg);
    else back(msg, m.to);
  });
  Object.keys(box).forEach(function (i) {
    var old = box[i].filter(function (m) { return now - m.at > KEEP; });
    box[i] = box[i].filter(function (m) { return now - m.at <= KEEP; });
    old.forEach(function (m) { if (!m.given) back(m, i); });
  });
  var mine = (box[me] || []).map(function (m) {
    var who = has(people, m.from) ? people[m.from] : { name: "", look: "" }, c = JSON.parse(JSON.stringify(m));
    c.name = who.name; c.look = who.look;
    return c;
  });
  (box[me] || []).forEach(function (m) { m.given = true; });
  return {
    ok: true, "in": mine,
    people: Object.keys(people).filter(function (i) { return i !== me; }).map(function (i) { return { id: i, name: people[i].name, look: people[i].look, on: here(i) }; })
  };
}
