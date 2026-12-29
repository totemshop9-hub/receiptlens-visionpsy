# Results — Track 01 Everyday apps

Model: qvac/VisionPsy2-850M GGUF Q4_0 + mmproj Q8 · llama.cpp b13800 ·
4 CPU threads, no GPU · temp 0, non-thinking · ~50–80 s/receipt on this VM.
All receipts are synthetic examples we generated (no personal data).

## 1. Clear receipt — `examples/receipt1-clear.png`
Expected: TOKO BERKAH JAYA, 29-12-2026, 4 items, total 133000.
Model returned all 4 items with exact prices (68000/28500/19000/17500) and
total 133000. Items sum = total ✅. Only miss: `store` key omitted.
Raw output: `results/run1c-raw.txt`.

## 2. Tricky case: blurry + rotated — `examples/receipt2-blurry.png`
Gaussian blur + 3° rotation. Expected: WARUNG SEDERHANA, 3 items
(36000 + 8000 + 5000), total 49000.
Model returned only 2 items (missed "Kerupuk 5.000") but read the printed
total correctly (49000). **Our validator caught it**: items sum 44000 ≠
total 49000, diff 5000 → flagged for human check, exit code 2, nothing
booked silently. Raw output: `results/run2-raw.txt`.
What we'd like Research to improve: small line items under blur/rotation
are dropped while the total survives — a confidence/coverage signal per
line would help apps decide when to ask for a retake.

## 3. Discount line — `examples/receipt3-tricky.png`
Expected: APOTEK SEHAT, 45000 + 25000 − 7000 discount, total 63000.
Model returned store, date, all 3 lines with the discount as −7000, total
63000. Items sum = total ✅. Raw output: `results/run3-raw.txt`.

## Score: 2/3 exact, 1/3 flagged-correctly (no silent wrong booking)
