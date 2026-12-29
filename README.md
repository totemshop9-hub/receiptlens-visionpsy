# ReceiptLens — agents that see your receipts

**VisionPsy Hackathon (Tether QVAC, DoraHacks) · Track 01 Everyday apps**

Indonesian small shops still hand you paper receipts, and typing them into an
expense app is the part nobody does. ReceiptLens turns a photo of one into
structured expense data — store, date, line items, total — **fully on-device**
with [QVAC VisionPsy2-850M](https://huggingface.co/qvac/VisionPsy2-850M)
(GGUF Q4_0 via llama.cpp). No cloud OCR, no receipt photos leaving the device.

## How VisionPsy2 is used
The model does all the seeing: it reads the layout, understands Indonesian
price formatting (`68.000` = 68000 IDR), keeps discount lines negative, and
returns strict JSON. Our code then does what a model shouldn't be trusted
with alone: **arithmetic validation** — line items must sum to the printed
total. On a blurry, rotated receipt the model missed one item; the validator
caught the 5.000 IDR gap and flagged it for a retake instead of silently
booking a wrong expense (see `RESULTS.md`, tricky case).

What we built: the prompt + pipeline (`receiptlens.py`), the arithmetic
validator, CSV export, a synthetic 8-receipt test set with ground truth
(`examples/`, regenerable via `tools/make_examples.py`) and an evaluator
(`evaluate.py`) that classifies every case EXACT / FLAGGED / SILENT-WRONG.
Reused: llama.cpp release binaries and the official VisionPsy2-850M GGUF +
mmproj. No other model, no cloud API.

## Setup (exact versions used for RESULTS.md)
```bash
# 1. llama.cpp b13800 (Linux x64; other platforms: same release tag)
curl -LO https://github.com/ggml-org/llama.cpp/releases/download/b13800/llama-b13800-bin-ubuntu-x64.tar.gz
tar xzf llama-b13800-bin-ubuntu-x64.tar.gz   # provides ./llama-b13800/llama-cli

# 2. VisionPsy2-850M GGUF Q4_0 + mmproj Q8 (pinned revision b5bc085)
BASE=https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/b5bc085688ccfa7000829ebfdc23dee970940b05
curl -LO $BASE/VisionPsy2-850M-q4_0.gguf        # ~479 MB
curl -LO $BASE/mmproj-VisionPsy2-850M-q8.gguf   # ~109 MB
```
Python 3.10+ standard library only; Pillow only if you regenerate examples.

## Run it
```bash
python3 receiptlens.py examples/receipt1-clear.png \
  --llama-cli ./llama-b13800/llama-cli \
  --model VisionPsy2-850M-q4_0.gguf \
  --mmproj mmproj-VisionPsy2-850M-q8.gguf \
  --csv expenses.csv
```
Output (abridged): `{"date": "29-12-2026", "items": [{"name": "Beras 5kg",
"price_idr": 68000}, ...], "total_idr": 133000, "items_sum_idr": 133000,
"total_matches": true}`. Exit code 0 = items sum to total; 2 = mismatch
flagged for human check (nothing should be booked automatically).

## Reproduce the evaluation
```bash
python3 evaluate.py --llama-cli ./llama-b13800/llama-cli \
  --model VisionPsy2-850M-q4_0.gguf --mmproj mmproj-VisionPsy2-850M-q8.gguf
# or, without running the model, rescore the saved raw outputs:
python3 evaluate.py --rescore
```
Cases: clear, blurry+rotated (tricky), discount line, qty×unit-price,
PPN 11% tax line, cash/change traps, 8-item long list, faded print.
Ground truth: `examples/ground_truth.json`; raw outputs: `results/eval/`;
summary: `results/eval.json` and `RESULTS.md`.

- Device used for results: x86-64 Linux VM, 4 CPU threads, no GPU
- Model: qvac/VisionPsy2-850M GGUF Q4_0 + mmproj Q8, llama.cpp b13800
- Settings: `--temp 0`, reasoning off (`-rea off`, non-thinking), 256 tokens
- Prompt: see `PROMPT` in `receiptlens.py` (image first, then question)
- Speed: ~50–80 s/receipt on this VM (the model is phone-sized; our VM is slow)

## Status
Prototype + evaluation built before the hackathon window (early start is
allowed). During 11–17 Jan 2027 we add the meaningful improvement — upload
UI, expense history with CSV export, and a retake prompt on mismatch — then
submit. Known limits: synthetic receipts only so far; small lines can drop
under blur (caught by the validator, see RESULTS.md); store name is
occasionally omitted.
