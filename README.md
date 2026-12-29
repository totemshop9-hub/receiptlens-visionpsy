# ReceiptLens — agents that see your receipts

**VisionPsy Hackathon (Tether QVAC, DoraHacks) · Track 01 Everyday apps**

Indonesian small shops still hand you paper receipts. ReceiptLens turns a
photo of one into structured expense data — store, date, line items, total —
**fully on-device** with [QVAC VisionPsy2-850M](https://huggingface.co/qvac/VisionPsy2-850M)
(GGUF Q4_0 via llama.cpp). No cloud OCR, no receipt photos leaving the phone/PC.

## How VisionPsy2 is used
The model does all the seeing: it reads the layout, understands Indonesian
price formatting (`68.000` = 68000 IDR), keeps discount lines negative, and
returns strict JSON. Our code then does what a model shouldn't be trusted
with alone: **arithmetic validation** — line items must sum to the printed
total. On a blurry, rotated receipt the model missed one item; the validator
caught the 5.000 IDR gap and flagged it instead of silently booking a wrong
expense (see `RESULTS.md`, tricky case).

## Run it
```bash
# 1. llama.cpp release binaries (llama-cli) from ggml-org/llama.cpp
# 2. model files from huggingface.co/qvac/VisionPsy2-850M-GGUF
#    VisionPsy2-850M-q4_0.gguf + mmproj-VisionPsy2-850M-q8.gguf
python3 receiptlens.py examples/receipt1-clear.png \
  --llama-cli ./llama-cli \
  --model VisionPsy2-850M-q4_0.gguf \
  --mmproj mmproj-VisionPsy2-850M-q8.gguf \
  --csv expenses.csv
```
Exit code 0 = items sum to total; 2 = mismatch flagged for human check.

- Device used for results: x86-64 Linux VM, 4 CPU threads, no GPU
- Model: qvac/VisionPsy2-850M GGUF Q4_0 + mmproj Q8, llama.cpp b13800
- Settings: `--temp 0`, reasoning off (`-rea off`, non-thinking), 256 tokens
- Prompt: see `PROMPT` in `receiptlens.py` (image first, then question)

## Status
Prototype built before the hackathon window (early start is allowed);
meaningful improvement + final submission during 11–17 Jan 2027.
