"""questions.txt dagi savollarni llama-server ga beradi, javoblarni answers-<tag>.jsonl ga yozadi.
Ishlatish: python ask.py <tag> [port]
env SUBSET=5  -> har 5-savol (30 ta, tezlik testi uchun)
env EXTRA='{"chat_template_kwargs":{"enable_thinking":false}}' -> so'rovga qo'shimcha maydonlar"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
TAG = sys.argv[1] if len(sys.argv) > 1 else "base"
PORT = sys.argv[2] if len(sys.argv) > 2 else "8096"
URL = f"http://127.0.0.1:{PORT}/v1/chat/completions"
SYSTEM = "Sen foydali yordamchisan. Har doim faqat o'zbek tilida (lotin yozuvida) javob ber."
EXTRA = json.loads(os.environ.get("EXTRA") or "{}")
SUBSET = int(os.environ.get("SUBSET") or 1)

qs = []
for line in (HERE / "questions.txt").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    cat, q = (s.strip() for s in line.split("|", 1))
    qs.append({"id": len(qs) + 1, "cat": cat, "q": q})
qs = qs[::SUBSET]


def ask(item):
    body = json.dumps({
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": item["q"]}],
        "max_tokens": 400, "temperature": 0.3, "top_p": 0.9, **EXTRA,
        **({"model": os.environ["MODEL"]} if os.environ.get("MODEL") else {}),
    }).encode()
    t = time.time()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        j = json.load(r)
    tm = j.get("timings") or {}
    return {**item, "a": (j["choices"][0]["message"].get("content") or "").strip(),
            "finish": j["choices"][0]["finish_reason"],
            "tok": j["usage"]["completion_tokens"], "sec": round(time.time() - t, 1),
            "gen_ms": tm.get("predicted_ms"), "draft": tm.get("draft_n"), "acc": tm.get("draft_n_accepted")}


res = [ask(q) for q in qs]
out = HERE / f"answers-{TAG}.jsonl"
out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in res) + "\n", encoding="utf-8")
tok = sum(r["tok"] for r in res)
gen = sum(r["gen_ms"] or 0 for r in res) / 1000
d = sum(r["draft"] or 0 for r in res)
a = sum(r["acc"] or 0 for r in res)
line = f"{TAG}: {len(res)} savol, {tok} token, generatsiya {tok / gen:.0f} tok/s" if gen else f"{TAG}: {len(res)} savol, {tok} token"
wall = sum(r["sec"] for r in res)
line += f", umumiy {tok / wall:.0f} tok/s (so'rov boshidan oxirigacha)"
if d:
    line += f", draft qabul {a}/{d} ({100 * a / d:.0f}%)"
print(line)
with open(HERE / "speed.log", "a", encoding="utf-8") as f:
    f.write(line + "\n")
