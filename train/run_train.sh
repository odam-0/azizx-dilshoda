#!/bin/bash
# To'liq train: CPT (60M token) -> SFT (63k savol-javob) -> Telegram xabar.
# To'xtab qolsa qayta ishga tushirish: bash run_train.sh resume   (oxirgi checkpoint'dan davom etadi)
cd /e/vl-train/uz
PY=/e/vl-train/.venv/Scripts/python.exe
R=""; [ "$1" = "resume" ] && R="--resume"
tg() { printf '%s\n' "$1" > tg-train.txt; $PY -I eval/tg_send.py tg-train.txt; }

if [ ! -f out/cpt/merged/config.json ]; then
  $PY -I train_uz.py --mode cpt --save-steps 200 $R >> train_cpt.log 2>&1 \
    || { tg "❌ CPT train xato bilan to'xtadi. Log: E:\\vl-train\\uz\\train_cpt.log"; exit 1; }
  tg "✅ 1-bosqich (CPT, 60M token) tugadi. $(tr '\r' '\n' < train_cpt.log | grep QADAM | tail -1). SFT boshlandi."
  R=""
fi
$PY -I train_uz.py --mode sft --base out/cpt/merged --save-steps 300 $R >> train_sft.log 2>&1 \
  || { tg "❌ SFT train xato bilan to'xtadi. Log: E:\\vl-train\\uz\\train_sft.log"; exit 1; }
tg "🎉 Train to'liq tugadi! CPT + SFT. $(tr '\r' '\n' < train_sft.log | grep QADAM | tail -1). Model: E:\\vl-train\\uz\\out\\sft\\merged"
echo TRAIN DONE
