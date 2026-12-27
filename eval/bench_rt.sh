#!/bin/bash
# Bitta GGUF ni 3 dasturda solishtiradi: llama.cpp (llama-server), LM Studio, Ollama. Har biri 30 savol (SUBSET=5).
# Strata yo'q: u faqat o'z modellarini ochadi ("this model type is not supported by the Strata engine").
# Ishlatish: bash bench_rt.sh <gguf> <tag>   Natija: speed.log, answers-<tag>-<dastur>.jsonl, bench-<tag>.log
G=$(cygpath -aw "$1"); TAG=$2
cd /e/vl-train/uz/eval
LOG=bench-$TAG.log; note() { echo "$(date '+%F %T')  $*" >> $LOG; }
NT='{"chat_template_kwargs":{"enable_thinking":false},"reasoning_effort":"none"}'
wait_up() { for i in $(seq 240); do curl -sf "$1" > /dev/null && return 0; sleep 1; done; return 1; }
echo "=== $(date '+%F %H:%M') $TAG (bench_rt) ===" >> speed.log
note "start $G"

# 1) llama.cpp
"C:/AI/qwen4/llama/llama-server.exe" -m "$G" -ngl 99 -c 4096 -fa on --jinja --host 127.0.0.1 --port 8096 > server-$TAG-llamacpp.log 2>&1 &
pid=$!
if wait_up http://127.0.0.1:8096/health; then SUBSET=5 EXTRA="$NT" python -I ask.py $TAG-llamacpp 8096 >> $LOG 2>&1 || note "llama.cpp: so'rov xato"
else note "llama.cpp: server yonmadi"; fi
kill $pid; wait $pid 2>/dev/null; sleep 3

# 2) LM Studio (o'z llama.cpp engine'i, CUDA 12)
L="$USERPROFILE/.lmstudio/bin/lms.exe"
"$L" import "$G" --copy --yes --user-repo local/uzbek-qwen35-4b >> $LOG 2>&1
"$L" server start -p 1234 >> $LOG 2>&1
if "$L" load uzbek-qwen35-4b --gpu max -c 4096 --identifier uzbek-test --yes >> $LOG 2>&1; then
  SUBSET=5 EXTRA="$NT" MODEL=uzbek-test python -I ask.py $TAG-lmstudio 1234 >> $LOG 2>&1 || note "LM Studio: so'rov xato"
else note "LM Studio: model yuklanmadi"; fi
"$L" unload --all >> $LOG 2>&1; "$L" server stop >> $LOG 2>&1; sleep 3

# 3) Ollama
O="$LOCALAPPDATA/Programs/Ollama/ollama.exe"
"$O" serve > server-$TAG-ollama.log 2>&1 &
opid=$!
if wait_up http://127.0.0.1:11434/api/version; then
  printf 'FROM %s\nPARAMETER num_ctx 4096\n' "$G" > Modelfile-uzbek
  if "$O" create uzbek-test -f Modelfile-uzbek >> $LOG 2>&1; then
    SUBSET=5 EXTRA="$NT" MODEL=uzbek-test python -I ask.py $TAG-ollama 11434 >> $LOG 2>&1 || note "Ollama: so'rov xato"
  else note "Ollama: model yaratilmadi"; fi
else note "Ollama: server yonmadi"; fi
taskkill //PID $(cat /proc/$opid/winpid) //T //F > /dev/null 2>&1; wait $opid 2>/dev/null  # faqat o'zimiz yoqqan serve + uning runner'i
note "TAYYOR"
