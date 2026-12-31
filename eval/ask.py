"""questions.txt dagi savollarni llama-server ga beradi, javoblarni answers-<tag>.jsonl ga yozadi.
Ishlatish: python ask.py <tag> [port]
env SUBSET=5  -> har 5-savol (30 ta, tezlik testi uchun)
env RESUME=1  -> to'xtab qolgan testni davom ettiradi: javobi bor savollar qayta so'ralmaydi
env EXTRA='{"chat_template_kwargs":{"enable_thinking":false}}' -> so'rovga qo'shimcha maydonlar"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
TRIES = 3
SYSTEM = "Sen foydali yordamchisan. Har doim faqat o'zbek tilida (lotin yozuvida) javob ber."
EXTRA = json.loads(os.environ.get("EXTRA") or "{}")
SUBSET = int(os.environ.get("SUBSET") or 1)


def questions(path=HERE / "questions.txt"):
    qs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cat, q = (s.strip() for s in line.split("|", 1))
        qs.append({"id": len(qs) + 1, "cat": cat, "q": q})
    return qs


def ask(item, url):
    body = json.dumps({
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": item["q"]}],
        "max_tokens": 400, "temperature": 0.3, "top_p": 0.9, **EXTRA,
        **({"model": os.environ["MODEL"]} if os.environ.get("MODEL") else {}),
    }).encode()
    t = time.time()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        j = json.load(r)
    tm = j.get("timings") or {}
    return {**item, "a": (j["choices"][0]["message"].get("content") or "").strip(),
            "finish": j["choices"][0]["finish_reason"],
            "tok": j["usage"]["completion_tokens"], "sec": round(time.time() - t, 1),
            "gen_ms": tm.get("predicted_ms"), "draft": tm.get("draft_n"), "acc": tm.get("draft_n_accepted")}


def ask_again(item, url):
    """Server bir lahza javob bermasa, butun test yo'qolib ketmasin."""
    for n in range(1, TRIES + 1):
        try:
            return ask(item, url)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if n == TRIES:
                raise
            print(f"#{item['id']}: {e}, qayta uriniladi ({n}/{TRIES - 1})")
            time.sleep(2 * n)


def run(qs, out, url, resume=False):
    """Har bir javob kelishi bilan faylga yoziladi."""
    old = []
    if resume and out.exists():
        old = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
    done = {r["id"]: r for r in old}
    with open(out, "a" if resume else "w", encoding="utf-8") as f:
        for q in qs:
            if q["id"] in done:
                continue
            done[q["id"]] = ask_again(q, url)
            f.write(json.dumps(done[q["id"]], ensure_ascii=False) + "\n")
            f.flush()
    return [done[q["id"]] for q in qs]


def summary(tag, res):
    tok = sum(r["tok"] for r in res)
    gen = sum(r["gen_ms"] or 0 for r in res) / 1000
    d = sum(r["draft"] or 0 for r in res)
    a = sum(r["acc"] or 0 for r in res)
    wall = sum(r["sec"] for r in res)
    line = f"{tag}: {len(res)} savol, {tok} token"
    if gen:
        line += f", generatsiya {tok / gen:.0f} tok/s"
    if wall:
        line += f", umumiy {tok / wall:.0f} tok/s (so'rov boshidan oxirigacha)"
    if d:
        line += f", draft qabul {a}/{d} ({100 * a / d:.0f}%)"
    return line


def main(argv):
    tag = argv[0] if argv else "base"
    port = argv[1] if len(argv) > 1 else "8096"
    out = HERE / f"answers-{tag}.jsonl"
    try:
        res = run(questions()[::SUBSET], out, f"http://127.0.0.1:{port}/v1/chat/completions", bool(os.environ.get("RESUME")))
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        sys.exit(f"Server javob bermadi ({e}). Kelgan javoblar {out.name} da, davom ettirish: RESUME=1")
    line = summary(tag, res)
    print(line)
    with open(HERE / "speed.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
