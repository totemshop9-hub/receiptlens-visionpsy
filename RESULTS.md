# Results — Track 01 Everyday apps

Model: qvac/VisionPsy2-850M GGUF Q4_0 + mmproj Q8 (HF revision b5bc085) ·
llama.cpp b13800 · x86-64 Linux VM, 4 CPU threads, no GPU · temp 0,
non-thinking (`-rea off`), 256 tokens · prompt = `PROMPT` in `receiptlens.py`.
All 8 receipts are synthetic examples we generated (no personal data);
ground truth in `examples/ground_truth.json`, raw model output per case in
`results/eval/<case>-raw.txt`, machine summary in `results/eval.json`.
Reproduce: `python3 evaluate.py ...` (see README), or `python3 evaluate.py
--rescore` to rescore the saved raw outputs without running the model.

## Score: 6/8 EXACT, 2/8 FLAGGED-correctly, 0/8 SILENT-WRONG

EXACT = total + every item price match ground truth. FLAGGED = incomplete,
but the arithmetic validator caught it (items sum ≠ printed total), so
nothing is booked silently. SILENT-WRONG = wrong and validator passed it —
the failure mode this design exists to prevent; none observed.

| Case | Kind | Verdict | Total got/expected (IDR) | Items | Time |
|---|---|---|---|---|---|
| receipt1-clear | clear | EXACT | 133000/133000 | 4/4 | ~50–80 s |
| receipt2-blurry | blur + 3° rotation (tricky) | FLAGGED | 49000/49000 | 2/3 | ~50–80 s |
| receipt3-tricky | discount line (negative) | EXACT | 63000/63000 | 3/3 | ~50–80 s |
| receipt4-qty | qty × unit price | EXACT | 61000/61000 | 3/3 | 103 s |
| receipt5-ppn | PPN 11% tax + subtotal trap | FLAGGED | 66600/66600 | 3/4 | 93 s |
| receipt6-cash | cash/change + txn-number traps | EXACT | 45000/45000 | 3/3 | 55 s |
| receipt7-long | 8 items, smaller print | EXACT | 147500/147500 | 8/8 | 76 s |
| receipt8-faded | faded print + rotation | EXACT | 29000/29000 | 3/3 | 58 s |

Times are wall-clock per receipt on this shared VM (model load included);
the model is phone-sized, our VM is just slow. Dates were read correctly in
8/8. Known weakness: the `store` key was omitted in 7/8 outputs (only
receipt3 returned it) — totals/items are unaffected, but a prompt revision
requiring store is on the January improvement list.

## Tricky case: blurry + rotated — `examples/receipt2-blurry.png`
Gaussian blur + 3° rotation. Expected: WARUNG SEDERHANA, 3 items
(36000 + 8000 + 5000), total 49000.
The model returned only 2 items (missed "Kerupuk 5.000") but read the printed
total correctly (49000). **Our validator caught it**: items sum 44000 ≠
total 49000, diff 5000 → flagged for human check / retake, exit code 2,
nothing booked silently. Raw output: `results/eval/receipt2-blurry-raw.txt`.
What we'd like Research to improve: small line items under blur/rotation are
dropped while the total survives — a confidence/coverage signal per line
would help apps decide when to ask for a retake without relying on
arithmetic alone.

## Second flagged case: PPN tax line — `examples/receipt5-ppn.png`
Items 40000 + 10000 + 10000, subtotal 60000, PPN 11% 6600, total 66600.
The model returned the 3 food items and the correct total, but dropped the
PPN line (and correctly ignored the subtotal). Validator: 60000 ≠ 66600,
diff exactly the 6600 tax → flagged. This is a prompt/schema gap, not a
reading error: our prompt only teaches discount lines. January fix: teach
tax/service lines explicitly and re-run this case.

## What worked better than expected
- qty × unit price: line totals returned (2 × 18.000 → 36000), not unit prices.
- Cash/change/transaction-number lines never leaked into items.
- 8-item list and faded rotated print both exact, including the total.
