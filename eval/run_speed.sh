#!/bin/bash
# Tezlik (30 savol) + sifat (150 savol) testlari. Har biri: server yoq -> savollar -> server o'chir.
SRV=C:/AI/qwen4/llama/llama-server.exe
M=/e/AI-models/official
cd /e/vl-train/uz/eval
run() { tag=$1; subset=$2; extra=$3; shift 3
  "$SRV" "$@" -ngl 99 -c 4096 -fa on --host 127.0.0.1 --port 8096 > server-$tag.log 2>&1 &
  pid=$!
  for i in $(seq 180); do curl -s http://127.0.0.1:8096/health | grep -q ok && break
    kill -0 $pid 2>/dev/null || { echo "$tag: SERVER ISHGA TUSHMADI" | tee -a speed.log; return; }; sleep 1; done
  SUBSET=$subset EXTRA="$extra" python -I ask.py $tag 8096 || echo "$tag: SO'ROV XATO" | tee -a speed.log
  kill $pid; wait $pid 2>/dev/null; sleep 2
}
NT='{"chat_template_kwargs":{"enable_thinking":false}}'
Q4=$M/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
Q35=$M/Qwen3.5-4B-MTP-Q4_K_M.gguf
echo "=== $(date '+%F %H:%M') ===" >> speed.log
# --- tezlik, 30 savol ---
run s-q4          5 "" -m $Q4
run s-q4-draft06  5 "" -m $Q4 -md $M/Qwen3-0.6B-Q8_0.gguf -ngld 99 --spec-type draft-simple --spec-draft-n-max 6
run s-q4-ngram    5 "" -m $Q4 --spec-type ngram-simple
run s-q4-dflash2  5 "" -m $Q4 -md $M/qwen3-4b-dflash2-Q4_0.gguf -ngld 99 --spec-type draft-dflash2 --spec-draft-n-max 11 --spec-draft-p-min 0
run s-q3          5 "" -m $M/Qwen3-4B-Instruct-2507-Q3_K_M.gguf
run s-q8          5 "" -m $M/Qwen3-4B-Instruct-2507-Q8_0.gguf
run s-q35         5 "$NT" -m $Q35
run s-q35-mtp3    5 "$NT" -m $Q35 --spec-type draft-mtp --spec-draft-n-max 3
run s-q35-mtp6    5 "$NT" -m $Q35 --spec-type draft-mtp --spec-draft-n-max 6
# --- sifat, 150 savol ---
run q4b-q3        1 "" -m $M/Qwen3-4B-Instruct-2507-Q3_K_M.gguf
run q4b-q8        1 "" -m $M/Qwen3-4B-Instruct-2507-Q8_0.gguf
run q35           1 "$NT" -m $Q35 --spec-type draft-mtp --spec-draft-n-max 3
echo ALL DONE
