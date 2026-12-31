"""answers-<tag>.jsonl dagi javoblarni baholaydi: takrorlab qotib qolgani, kirill, xitoy, uzilgani, tezligi.
Ishlatish: python score.py <tag>        -> qisqa natija
           python score.py <tag> 200    -> yaxshi javoblarning ham boshidan 200 ta belgi
           python score.py --table <tag> <tag> ...  -> modellarni solishtiradigan Markdown jadval"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
CYRILLIC = re.compile("[\u0400-\u04ff]")  # ў қ ғ ҳ ё ham shu oraliqda
CHINESE = re.compile("[\u4e00-\u9fff]")


def is_loop(answer, finish):
    """Javobda har xil so'z juda kam bo'lsa, model bir gapni takrorlab qotib qolgan."""
    words = re.findall(r"[\w']+", answer.lower())
    variety = len(set(words)) / max(1, len(words))
    return variety < 0.35 or (finish == "length" and variety < 0.5)


def score(rows):
    by_cat = collections.Counter({r["cat"]: 0 for r in rows})
    for r in rows:
        r["loop"] = is_loop(r["a"], r["finish"])
        by_cat[r["cat"]] += r["loop"]
    seconds = sum(r["sec"] for r in rows)
    return {
        "total": len(rows),
        "loop": sum(r["loop"] for r in rows),
        "cyrillic": sum(bool(CYRILLIC.search(r["a"])) for r in rows),
        "chinese": sum(bool(CHINESE.search(r["a"])) for r in rows),
        "cut": sum(r["finish"] == "length" for r in rows),
        "speed": round(sum(r["tok"] for r in rows) / seconds) if seconds else 0,
        "by_cat": dict(by_cat),
    }


def load(tag):
    path = HERE / f"answers-{tag}.jsonl"
    if not path.exists():
        sys.exit(f"{path.name} topilmadi. Avval: python ask.py {tag}")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(scores):
    """scores: {tag: score()}. Eng kam qotib qolgan model birinchi turadi."""
    lines = ["| Model | Speed | Repeat loops | Cut off | Cyrillic |", "|---|---|---|---|---|"]
    for tag, s in sorted(scores.items(), key=lambda x: (x[1]["loop"] / max(1, x[1]["total"]), x[0])):
        lines.append(f"| {tag} | {s['speed']} tok/s | {s['loop']} / {s['total']} | {s['cut']} | {s['cyrillic']} |")
    return "\n".join(lines)


def main(argv):
    if not argv or argv == ["--table"]:
        sys.exit(__doc__)
    if argv[0] == "--table":
        print(table({tag: score(load(tag)) for tag in argv[1:]}))
        return
    rows = load(argv[0])
    s = score(rows)
    print(f"{argv[0]} loop: {s['loop']}/{s['total']} | kirill: {s['cyrillic']} | xitoy: {s['chinese']} "
          f"| uzildi: {s['cut']} | tok/s: {s['speed']}")
    print(" ".join(f"{cat}:{n}" for cat, n in s["by_cat"].items()))
    if len(argv) > 1:
        for r in rows:
            if not r["loop"]:
                print(f"#{r['id']} {r['q'][:60]}\n -> {' '.join(r['a'].split())[:int(argv[1])]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
