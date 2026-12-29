#!/usr/bin/env python3
"""ReceiptLens: photo of an Indonesian receipt -> structured expense JSON,
fully local with QVAC VisionPsy2-850M (GGUF Q4_0) via llama.cpp.

VisionPsy2 does the seeing (OCR + layout + Indonesian price format);
this script does the bookkeeping: JSON extraction, arithmetic validation
(items must sum to the printed total) and CSV export. When the model
misses a line on a blurry receipt, the validator flags the mismatch
instead of silently booking a wrong expense.
"""
import argparse, csv, json, re, subprocess, sys
from pathlib import Path

PROMPT = ("Read this Indonesian receipt. Return ONLY JSON with keys store, date, "
          "items (array of name and price_idr as integer; use negative price_idr "
          "for discount lines), total_idr. Prices like 68.000 mean 68000.")

def extract_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise RuntimeError("model returned no JSON:\n" + text[-500:])
    return json.loads(m.group(0))

def run_model_raw(image, llama_cli, model, mmproj, threads=4):
    cmd = [llama_cli, "-m", model, "--mmproj", mmproj, "--image", image,
           "-rea", "off", "-p", PROMPT, "-n", "256", "--temp", "0",
           "-t", str(threads), "--single-turn"]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600).stdout

def run_model(image, llama_cli, model, mmproj, threads=4):
    return extract_json(run_model_raw(image, llama_cli, model, mmproj, threads))

def validate(data):
    items_sum = sum(int(i["price_idr"]) for i in data.get("items", []))
    total = int(data.get("total_idr", 0))
    data["items_sum_idr"] = items_sum
    data["total_matches"] = items_sum == total
    if not data["total_matches"]:
        data["warning"] = (f"items sum {items_sum} != printed total {total} "
                           f"(diff {total - items_sum}); a line was probably "
                           "missed or misread - check the photo before booking")
    return data

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("image")
    ap.add_argument("--llama-cli", default="llama-cli")
    ap.add_argument("--model", required=True, help="VisionPsy2-850M GGUF")
    ap.add_argument("--mmproj", required=True, help="mmproj GGUF")
    ap.add_argument("--csv", help="append expense rows to this CSV")
    a = ap.parse_args()
    data = validate(run_model(a.image, a.llama_cli, a.model, a.mmproj))
    print(json.dumps(data, indent=2, ensure_ascii=False))
    if a.csv:
        new = not Path(a.csv).exists()
        with open(a.csv, "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["date", "store", "item", "price_idr", "total_matches"])
            for i in data["items"]:
                w.writerow([data.get("date",""), data.get("store",""),
                            i["name"], i["price_idr"], data["total_matches"]])
    return 0 if data["total_matches"] else 2

if __name__ == "__main__":
    sys.exit(main())
