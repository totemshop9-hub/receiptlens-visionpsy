#!/usr/bin/env python3
"""Score ReceiptLens against examples/ground_truth.json.

Verdicts per case:
  EXACT          total + every item price match ground truth
  FLAGGED        wrong/incomplete, but the arithmetic validator caught it
                 (items sum != printed total) -> human check, nothing booked
  SILENT-WRONG   wrong AND validator passed it -> the failure we must not ship
  ERROR          no parseable JSON

Run the model:   python3 evaluate.py --llama-cli ./llama-cli \
                   --model VisionPsy2-850M-q4_0.gguf \
                   --mmproj mmproj-VisionPsy2-850M-q8.gguf [--only receipt4-qty,...]
Rescore saved raw outputs without the model:  python3 evaluate.py --rescore
Raw outputs + parsed JSON land in results/eval/, summary in results/eval.json.
"""
import argparse, json, time
from pathlib import Path
from receiptlens import extract_json, run_model_raw, validate

ROOT = Path(__file__).resolve().parent
EVAL_DIR = ROOT / "results" / "eval"


def score(case, data):
    got_prices = sorted(int(i["price_idr"]) for i in data.get("items", []))
    want_prices = sorted(i["price_idr"] for i in case["items"])
    total_ok = int(data.get("total_idr", 0)) == case["total_idr"]
    exact = total_ok and got_prices == want_prices
    if exact:
        verdict = "EXACT"
    elif not data["total_matches"]:
        verdict = "FLAGGED"
    else:
        verdict = "SILENT-WRONG"
    return {"id": case["id"], "kind": case["kind"], "verdict": verdict,
            "total_expected": case["total_idr"],
            "total_got": int(data.get("total_idr", 0)),
            "items_expected": len(want_prices), "items_got": len(got_prices),
            "items_sum": data["items_sum_idr"],
            "store_got": data.get("store"), "date_got": data.get("date")}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--llama-cli", default="llama-cli")
    ap.add_argument("--model")
    ap.add_argument("--mmproj")
    ap.add_argument("--only", help="comma-separated case ids")
    ap.add_argument("--rescore", action="store_true",
                    help="rescore results/eval/*-raw.txt, no model run")
    a = ap.parse_args()
    cases = json.loads((ROOT / "examples/ground_truth.json").read_text())["cases"]
    if a.only:
        keep = set(a.only.split(","))
        cases = [c for c in cases if c["id"] in keep]
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in cases:
        raw_path = EVAL_DIR / f"{case['id']}-raw.txt"
        t0 = time.time()
        try:
            if a.rescore:
                raw = raw_path.read_text()
                secs = None
            else:
                if not (a.model and a.mmproj):
                    ap.error("--model and --mmproj required unless --rescore")
                raw = run_model_raw(str(ROOT / case["image"]), a.llama_cli,
                                    a.model, a.mmproj)
                raw_path.write_text(raw)
                secs = round(time.time() - t0, 1)
            data = validate(extract_json(raw))
            (EVAL_DIR / f"{case['id']}.json").write_text(
                json.dumps(data, indent=2, ensure_ascii=False))
            row = score(case, data)
        except Exception as e:  # keep going: one bad case must not kill the eval
            row = {"id": case["id"], "kind": case["kind"], "verdict": "ERROR",
                   "error": str(e)[:300]}
            secs = round(time.time() - t0, 1) if not a.rescore else None
        row["seconds"] = secs
        rows.append(row)
        print(f"{row['id']:18} {row['verdict']:12} "
              f"total {row.get('total_got')}/{row.get('total_expected')} "
              f"items {row.get('items_got')}/{row.get('items_expected')} "
              f"{secs if secs is not None else '-'}s", flush=True)
    summary = {v: sum(r["verdict"] == v for r in rows)
               for v in ("EXACT", "FLAGGED", "SILENT-WRONG", "ERROR")}
    print("SUMMARY", summary, f"of {len(rows)}")
    # Merge with previous results so partial runs keep the full picture.
    out = ROOT / "results" / "eval.json"
    prev = {}
    if out.exists():
        prev = {r["id"]: r for r in json.loads(out.read_text())["rows"]}
    for r in rows:  # a rescore must not erase measured runtimes
        if r.get("seconds") is None and r["id"] in prev:
            r["seconds"] = prev[r["id"]].get("seconds")
    prev.update({r["id"]: r for r in rows})
    merged = [prev[c["id"]] for c in
              json.loads((ROOT / "examples/ground_truth.json").read_text())["cases"]
              if c["id"] in prev]
    out.write_text(json.dumps({"rows": merged}, indent=2, ensure_ascii=False))
    return 1 if summary["SILENT-WRONG"] or summary["ERROR"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
