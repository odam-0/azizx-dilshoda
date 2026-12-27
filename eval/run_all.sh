#!/bin/bash
# 3 modelni ketma-ket: server yoq -> 150 savol -> server o'chir
SRV=C:/AI/qwen4/llama/llama-server.exe
cd /e/vl-train/uz/eval
run() { tag=$1; model=$2
  "$SRV" -m "$model" -ngl 99 -c 4096 -fa on --host 127.0.0.1 --port 8096 > server-$tag.log 2>&1 &
  pid=$!
  for i in $(seq 120); do curl -s http://127.0.0.1:8096/health | grep -q ok && break; sleep 1; done
  python -I ask.py $tag 8096
  kill $pid; wait $pid 2>/dev/null; sleep 2
}
run base     /e/vl-train/models/gguf-base/model-Q4_K_M.gguf
run vl2b     /e/AI-models/official/Qwen3VL-2B-Instruct-Q4_K_M.gguf
run q4b      /e/AI-models/official/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
echo ALL DONE
