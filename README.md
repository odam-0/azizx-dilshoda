# Azizx Dilshoda: Uzbek LLM on a single consumer GPU

An Uzbek-language assistant model trained at home on one RTX 4060 (8 GB), small enough to run on a laptop with a 4 GB GTX 1650.

Base model: Qwen3.5-4B. Training: 4-bit QLoRA (Unsloth), in two stages.

| Stage | Data | Steps | Time on RTX 4060 |
|---|---|---|---|
| 1. CPT (continued pre-training) | ~60M tokens of Uzbek text (Latin script): Wikipedia, news, web crawl, chat text | 1 779 | ~3.6 h of pure training |
| 2. SFT (instruction tuning) | 63 318 Uzbek instruction/answer pairs (alpaca-uz, uzinstruct) | 3 958 | ~3.7 h |

The model is exported to GGUF (Q4_K_M, 2.6 GB) and runs with llama.cpp.

## Results (150 Uzbek questions, 10 topics)

Same setup for every model: llama-server, Q4_K_M, temperature 0.3, max 400 tokens, RTX 4060.

| Model | Speed | Answers stuck in a repeat loop |
|---|---|---|
| Qwen3-VL-2B-Instruct | 175 tok/s | 117 / 150 |
| Qwen3-4B-Instruct-2507 | 75 tok/s | 83 / 150 |
| Qwen3.5-4B (base) | 64–76 tok/s | 20 / 150 |
| **Qwen3.5-4B + Uzbek CPT + SFT** | 74 tok/s | 21 / 150 |

Full notes in `eval/SOLISHTIRUV.md` (in Uzbek). VRAM at 8k context: ~3.0 GB, so it fits a 4 GB card.

## Layout

```
train/   prep.py (data mix) · train_uz.py (CPT / SFT) · run_train.sh (both stages) · merge_ckpt.py · to_gguf.sh · final_eval.sh
eval/    questions.txt (150 questions) · ask.py · score.py · bench_rt.sh (llama.cpp / LM Studio / Ollama speed)
tests/   tests of the evaluation scripts
tools/   holat.ps1 (live progress window) · start-to.ps1 / stop-at.ps1 (run the train up to a checkpoint)
```

## Run

```bash
python train/prep.py                 # builds data/cpt.jsonl and data/sft.jsonl from the raw sets
bash train/run_train.sh              # CPT, then SFT; "resume" continues from the last checkpoint
bash train/to_gguf.sh out/sft/merged uz-sft
python eval/ask.py uz-sft 8096       # 150 questions against a running llama-server; RESUME=1 goes on after a stop
python eval/score.py uz-sft          # repeat loops, Cyrillic, cut answers, speed
python eval/score.py --table base uz-sft   # several models as a Markdown table
```

```bash
python -m unittest discover tests     # tests of the evaluation scripts, no model or GPU needed
```

Paths in the scripts point to the author's machine (`E:\vl-train\...`); change them to yours. Notifications use `eval/tg_send.py` with `TG_BOT_TOKEN` and `TG_CHAT_ID` env vars.

Training data is not included: some sets cannot be redistributed. `prep.py` shows where each set comes from.

## Author

Azizbek Saidov, Tashkent. Projects: [aziz-works.pages.dev](https://aziz-works.pages.dev)
