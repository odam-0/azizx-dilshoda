"""Qwen3.5-4B ni o'zbekchaga LoRA bilan o'qitish (Unsloth, matn).

  --mode cpt : data/cpt.jsonl  {"text": "..."}             -> o'zbekcha matnni o'qib tilni o'rganadi
  --mode sft : data/sft.jsonl  {"messages": [...]}         -> savol-javob (faqat javob qismidan o'rganadi)
Misollar:
  python train_uz.py --mode cpt --max-steps 20            (tezlik sinovi)
  python train_uz.py --mode cpt                            (to'liq)
  python train_uz.py --mode sft --base out/cpt/merged      (CPT dan keyin)
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
ROOT = Path(__file__).parent
SYSTEM = "Sen foydali yordamchisan. Har doim faqat o'zbek tilida (lotin yozuvida) javob ber."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cpt", "sft"], required=True)
    ap.add_argument("--base", default=r"E:\vl-train\models\qwen3.5-4b")
    ap.add_argument("--data", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--seq", type=int, default=2048)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--epochs", type=float, default=1)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--accum", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="faqat birinchi N qator (sinov uchun)")
    ap.add_argument("--save-steps", type=int, default=500)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    data_file = Path(a.data or ROOT / "data" / f"{a.mode}.jsonl")
    out = Path(a.out or ROOT / "out" / a.mode)
    lr = a.lr or (1e-4 if a.mode == "cpt" else 2e-4)
    try:  # train davomida Windows uyquga ketmasin (ES_CONTINUOUS | ES_SYSTEM_REQUIRED); jarayon tugasa o'zi bekor bo'ladi
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    except Exception:
        pass

    from unsloth import FastModel, is_bf16_supported
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    model, tok = FastModel.from_pretrained(
        a.base, max_seq_length=a.seq, load_in_4bit=True, full_finetuning=False,
        use_gradient_checkpointing="unsloth",
    )
    model = FastModel.get_peft_model(
        model, finetune_vision_layers=False, finetune_language_layers=True,
        finetune_attention_modules=True, finetune_mlp_modules=True,
        r=a.rank, lora_alpha=a.rank, lora_dropout=0, bias="none", random_state=3407,
    )
    text_tok = getattr(tok, "tokenizer", tok)  # Qwen3.5 processor -> ichidagi tokenizer

    rows = []
    with open(data_file, encoding="utf-8") as f:
        for line in f:
            if a.limit and len(rows) >= a.limit:
                break
            j = json.loads(line)
            if a.mode == "cpt":
                rows.append({"text": j["text"] + text_tok.eos_token})
            else:
                msgs = j["messages"]
                if msgs[0]["role"] != "system":
                    msgs = [{"role": "system", "content": SYSTEM}] + msgs
                rows.append({"text": text_tok.apply_chat_template(msgs, tokenize=False, enable_thinking=False)})
    print(f"Data: {len(rows)} qator ({data_file.name})")
    ds = Dataset.from_list(rows)

    trainer = SFTTrainer(
        model=model, processing_class=text_tok, train_dataset=ds,
        args=SFTConfig(
            dataset_text_field="text", max_length=a.seq, packing=(a.mode == "cpt"),
            per_device_train_batch_size=a.batch, gradient_accumulation_steps=a.accum,
            num_train_epochs=a.epochs, max_steps=a.max_steps, learning_rate=lr,
            warmup_ratio=0.02, lr_scheduler_type="cosine", optim="adamw_8bit", weight_decay=0.01,
            logging_steps=5, save_strategy="steps", save_steps=a.save_steps, save_total_limit=2,
            bf16=is_bf16_supported(), fp16=not is_bf16_supported(),
            output_dir=str(out / "checkpoints"), report_to="none", seed=3407,
            dataset_num_proc=1, dataloader_num_workers=0,
        ),
    )
    if a.mode == "sft":
        from unsloth.chat_templates import train_on_responses_only
        trainer = train_on_responses_only(trainer, instruction_part="<|im_start|>user\n",
                                          response_part="<|im_start|>assistant\n")

    t0 = time.time()
    stats = trainer.train(resume_from_checkpoint=a.resume or None)
    secs = time.time() - t0
    steps = stats.global_step
    toks = steps * a.batch * a.accum * a.seq  # packing (cpt) da deyarli to'liq; sft da yuqori chegara
    print(f"\nQADAM: {steps}, vaqt: {secs / 60:.1f} daq, ~{toks / secs:.0f} tok/s (cpt uchun aniq), "
          f"loss: {stats.training_loss:.3f}")
    import torch
    print(f"GPU xotira eng ko'p: {torch.cuda.max_memory_reserved() / 1e9:.2f} GB")

    if a.max_steps > 0 and a.max_steps <= 50:
        print("Sinov rejimi: model saqlanmadi.")
        return
    model.save_pretrained(str(out / "lora"))
    text_tok.save_pretrained(str(out / "lora"))
    model.save_pretrained_merged(str(out / "merged"), tok, save_method="merged_16bit")
    print(f"TAYYOR: {out / 'merged'}")


if __name__ == "__main__":
    main()
