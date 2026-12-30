// 시험용 가짜 전달소: Code.gs를 구글 없이 이 PC에서 돌린다. node fake.js 포트 [ONLINE KEEP]
const http = require("http"), fs = require("fs"), vm = require("vm"), path = require("path");
const store = new Map(), out = t => ({ t, setMimeType() { return this; } });
const box = vm.createContext({ console, CacheService: { getScriptCache: () => ({ get: k => store.get(k) ?? null, put: (k, v) => { if (v.length > 100000) throw new Error("big"); store.set(k, v); } }) },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) }, ContentService: { MimeType: { JSON: 1 }, createTextOutput: out } });
vm.runInContext(fs.readFileSync(path.join(__dirname, "Code.gs"), "utf8"), box);
if (process.argv[3]) { box.ONLINE = +process.argv[3]; box.KEEP = +process.argv[4]; }
const kept = new Map(); let n = 0;
http.createServer((q, s) => {
  if (q.url.startsWith("/echo/")) { s.end(kept.get(q.url)); return; }       // 진짜처럼 답은 다른 주소로 돌려준다(302)
  if (q.url === "/peek") { s.end(JSON.stringify([...store])); return; }
  let b = ""; q.on("data", d => b += d).on("end", () => {
    const at = "/echo/" + ++n; kept.set(at, (q.method === "POST" ? box.doPost({ postData: { contents: b } }) : box.doGet()).t);
    s.writeHead(302, { Location: at }); s.end();
  });
}).listen(+process.argv[2], "127.0.0.1", () => console.log("ready"));
