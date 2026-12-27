#!/bin/bash
# Yakuniy SFT model (3958): GGUF -> 150 savol (llama.cpp) -> score -> Telegram. Log: final_eval.log
cd /e/vl-train/uz
PY=/e/vl-train/.venv/Scripts/python.exe; LOG=final_eval.log
note() { echo "$(date '+%F %T')  $*" >> $LOG; }
tg() { printf '%s\n' "$1" > tg-train.txt; $PY -I eval/tg_send.py tg-train.txt; }
note "GGUF boshlandi"
bash to_gguf.sh out/sft/merged uz-sft-final || { note "XATO: GGUF"; tg "❌ Yakuniy model GGUF xato. Log: E:\\vl-train\\uz\\out\\gguf\\uz-sft-final.log"; exit 1; }
rm -f out/gguf/uz-sft-final-bf16.gguf
G=$(cygpath -aw out/gguf/uz-sft-final-Q4_K_M.gguf)
cd eval
"C:/AI/qwen4/llama/llama-server.exe" -m "$G" -ngl 99 -c 4096 -fa on --jinja --host 127.0.0.1 --port 8096 > server-sft-final.log 2>&1 &
pid=$!
for i in $(seq 240); do curl -sf http://127.0.0.1:8096/health > /dev/null && break; sleep 1; done
note "150 savol boshlandi"
EXTRA='{"chat_template_kwargs":{"enable_thinking":false},"reasoning_effort":"none"}' python -I ask.py sft-final 8096 >> ../$LOG 2>&1
kill $pid; wait $pid 2>/dev/null
python -I score.py sft-final > score-sft-final.txt 2>&1
note "TAYYOR"
tg "✅ Yakuniy o'zbekcha model 150 savoldan o'tdi. $(head -c 600 score-sft-final.txt)"