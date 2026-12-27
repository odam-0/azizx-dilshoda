"""SFT checkpoint (LoRA) ni out/cpt/merged ga qo'shib, ishlatsa bo'ladigan oraliq model yasaydi. CPU da, GPU kerak emas.
Ishlatish: python merge_ckpt.py out/sft/checkpoints/checkpoint-3300 out/sft-3300/merged
Chat shablonida fikrlash (thinking) standart holda O'CHIQ: SFT shunday o'rgatilgan, LM Studio/Ollama ham to'g'ri ishlasin."""
import shutil
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText

ROOT = Path(__file__).parent
BASE = ROOT / "out" / "cpt" / "merged"
ck, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)

model = AutoModelForImageTextToText.from_pretrained(str(BASE), dtype=torch.bfloat16, device_map="cpu", low_cpu_mem_usage=True)
model = PeftModel.from_pretrained(model, str(ck)).merge_and_unload()
model.save_pretrained(str(dst), max_shard_size="5GB")
for f in ["tokenizer.json", "tokenizer_config.json", "processor_config.json", "generation_config.json", "chat_template.jinja"]:
    shutil.copy2(BASE / f, dst / f)

t = (dst / "chat_template.jinja").read_text(encoding="utf-8")
old = "{%- if enable_thinking is defined and enable_thinking is false %}"
assert old in t, "chat shablon kutilganidek emas"
(dst / "chat_template.jinja").write_text(t.replace(old, "{%- if enable_thinking is not defined or enable_thinking is false %}"), encoding="utf-8")
print(f"TAYYOR: {dst}")
