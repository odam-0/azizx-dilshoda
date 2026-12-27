"""raw/ dagi datalardan data/cpt.jsonl (xom matn) va data/sft.jsonl (savol-javob) yasaydi.
Tozalash: apostroflar bitta "'", faqat lotin o'zbekcha, takrorlar olib tashlanadi, uzun matn bo'laklanadi.
Ishlatish: python prep.py [--cpt-tokens 60000000]"""
import argparse
import ast
import glob
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import pandas as pd
from tokenizers import Tokenizer

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
ROOT = Path(__file__).parent
RAW = ROOT / "raw"
OUT = ROOT / "data"
TOK = Tokenizer.from_file(r"E:\vl-train\models\qwen3.5-4b\tokenizer.json")

APOS = re.compile(r"[ʻʼ‘’`´ʹ′]")
CYR = re.compile(r"[\u0400-\u04FF]")
LAT = re.compile(r"[A-Za-z]")
UZ_MARK = re.compile(r"\b(va|bu|bilan|uchun|ham|esa|bo'lgan|qilib|emas|edi|kerak|lekin|yoki)\b|o'|g'", re.I)
URLS = re.compile(r"https?://\S+|www\.\S+|@\w+|#\w+")
seen = set()


def norm(t):
    t = APOS.sub("'", str(t)).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def is_uz(t, min_marks=3):
    c, l = len(CYR.findall(t)), len(LAT.findall(t))
    if l < 20 or c > 0.02 * (c + l):
        return False
    return len(UZ_MARK.findall(t)) >= min(min_marks, 1 + len(t) // 200)


def new(t):
    h = hashlib.md5(t[:300].lower().encode()).hexdigest()
    if h in seen:
        return False
    seen.add(h)
    return True


def chunks(t, size=6000):
    if len(t) <= size:
        return [t]
    out, cur = [], ""
    for p in t.split("\n"):
        if len(cur) + len(p) > size and cur:
            out.append(cur.strip())
            cur = ""
        cur += p + "\n"
    if cur.strip():
        out.append(cur.strip())
    return [c for c in out if len(c) > 200]


def read(pattern):
    for f in sorted(glob.glob(str(RAW / pattern), recursive=True)):
        if ".cache" in f:
            continue
        yield f, (pd.read_parquet(f) if f.endswith(".parquet") else pd.read_json(f, lines=True))


def ntok(texts):
    return sum(len(e.ids) for e in TOK.encode_batch(texts))


def build_cpt(budget):
    pools = {}
    # 1) Vikipediya: faktlar, madaniyat (qisqa bot-maqolalar tashlanadi)
    w = []
    for _, df in read("wiki-uz/**/*.parquet"):
        for title, text in zip(df.title, df.text):
            t = norm(text)
            if len(t) >= 600 and is_uz(t):
                w += [f"{norm(title)}\n\n{c}" if i == 0 else c for i, c in enumerate(chunks(t))]
    pools["wiki"] = w
    # 2) Yangiliklar
    n = []
    for _, df in read("news/**/*.parquet"):
        for title, text in zip(df.title, df.text):
            t = norm(text)
            if len(t) >= 300 and is_uz(t):
                n += [f"{norm(title)}\n\n{t}"[:6000]]
    pools["news"] = n
    # 3) Jonli suhbat tili (Telegram izohlari, faqat matn sifatida)
    g = []
    for _, df in read("llab-uz/**/*.parquet"):
        for a, b in zip(df.instruction, df.output):
            for t in (norm(URLS.sub("", a)), norm(URLS.sub("", b))):
                if len(t) >= 150 and is_uz(t):
                    g.append(t)
    pools["chat"] = g
    # 4) Saytlar (uz-crawl): qolgan byudjetni to'ldiradi
    c = []
    for _, df in read("uz-crawl/**/*.parquet"):
        col = "text" if "text" in df.columns else df.columns[0]
        for text in df[col]:
            t = norm(text)
            if len(t) >= 400 and is_uz(t):
                c += chunks(t)
        if len(c) > 1_500_000:
            break
    pools["crawl"] = c

    rows, total = [], 0
    for name in ["wiki", "news", "chat", "crawl"]:
        items = [t for t in pools[name] if new(t)]
        random.shuffle(items)
        sample = items[:2000]
        per = ntok(sample) / max(1, len(sample))
        room = budget - total
        take = items if name != "crawl" else items[: int(room / max(per, 1))]
        if name != "crawl" and per * len(take) > room * 0.6:  # bitta manba byudjetning 60% dan oshmasin
            take = items[: int(room * 0.6 / per)]
        t_tok = int(per * len(take))
        total += t_tok
        rows += [{"text": t, "src": name} for t in take]
        print(f"CPT {name:6s}: {len(take):>8} matn, ~{t_tok / 1e6:.1f}M token (o'rtacha {per:.0f})")
    random.shuffle(rows)
    with open(OUT / "cpt.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"CPT jami: {len(rows)} matn, ~{total / 1e6:.1f}M token")


def build_sft():
    rows = []

    def add(user, assistant, src):
        u, a = norm(user), norm(assistant)
        if len(a) < 2 or not is_uz(u + " " + a, 1) or not new(u + "||" + a):
            return
        rows.append({"messages": [{"role": "user", "content": u}, {"role": "assistant", "content": a}], "src": src})

    for _, df in read("alpaca-uz/**/*.parquet"):
        for i, x, o in zip(df.instruction, df.input, df.output):
            add(f"{i}\n\n{x}" if str(x).strip() else i, o, "alpaca")
    for _, df in read("uzinstruct/**/*.jsonl"):
        for m in df.messages:
            m = m if isinstance(m, list) else ast.literal_eval(m)
            u = [x["content"] for x in m if x["role"] == "user"]
            a = [x["content"] for x in m if x["role"] == "assistant"]
            if u and a:
                add(u[0], a[0], "uzinstruct")
    for _, df in read("aya/data/*.parquet"):
        uz = df[df.language_code.isin(["uzn", "uzb"])]
        for i, t in zip(uz.inputs, uz.targets):
            add(i, t, "aya")
    random.shuffle(rows)
    with open(OUT / "sft.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    by = {}
    for r in rows:
        by[r["src"]] = by.get(r["src"], 0) + 1
    print(f"SFT jami: {len(rows)} ta {by}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpt-tokens", type=float, default=60e6)
    ap.add_argument("--only", choices=["cpt", "sft"])
    a = ap.parse_args()
    random.seed(3407)
    OUT.mkdir(exist_ok=True)
    if a.only != "cpt":
        build_sft()
    if a.only != "sft":
        build_cpt(a.cpt_tokens)
