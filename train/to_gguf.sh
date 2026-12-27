#!/bin/bash
# HF merged model -> GGUF (bf16 -> Q4_K_M) + mmproj (rasm ko'rish). CPU da ishlaydi, GPU kerak emas.
# Ishlatish: bash to_gguf.sh <merged papka> <nom>     masalan: bash to_gguf.sh out/cpt/merged uz-cpt
# Natija: out/gguf/<nom>-Q4_K_M.gguf, out/gguf/<nom>-mmproj-f16.gguf. Log: out/gguf/<nom>.log
cd /e/vl-train/uz
SRC=$1; NAME=$2; PY=/e/vl-train/.venv/Scripts/python.exe; CONV=/e/vl-train/llama.cpp/convert_hf_to_gguf.py
Q=C:/AI/qwen4/llama/llama-quantize.exe; OUT=out/gguf; mkdir -p $OUT; LOG=$OUT/$NAME.log
note() { echo "$(date '+%F %T')  $*" >> $LOG; }
note "start $SRC"
$PY $CONV "$SRC" --outtype bf16 --outfile $OUT/$NAME-bf16.gguf >> $LOG 2>&1 || { note "XATO: text convert"; exit 1; }
note "bf16 tayyor"
$PY $CONV "$SRC" --mmproj --outtype f16 --outfile $OUT/$NAME-mmproj-f16.gguf >> $LOG 2>&1 || note "XATO: mmproj (rasm qismi), text model baribir bor"
$Q $OUT/$NAME-bf16.gguf $OUT/$NAME-Q4_K_M.gguf Q4_K_M >> $LOG 2>&1 || { note "XATO: quantize"; exit 1; }
note "TAYYOR: $OUT/$NAME-Q4_K_M.gguf ($(du -h $OUT/$NAME-Q4_K_M.gguf | cut -f1))"
