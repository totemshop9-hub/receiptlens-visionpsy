#!/usr/bin/env python3
"""Deterministically regenerate the synthetic example receipts 4-8.

Receipts 1-3 were made earlier in the same style; 4-8 add the tricky
shapes Indonesian receipts actually have: qty x unit-price lines, a PPN
(tax) line, cash/change + transaction-number traps, a long 8-item list,
and a faded, slightly rotated print. Ground truth lives in
examples/ground_truth.json. No personal data anywhere.

Usage: python3 tools/make_examples.py   (writes examples/receipt{4..8}-*.png)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BG = (250, 248, 240)


def render(lines, path, size=30, ink=(20, 20, 20), rotate=0.0, blur=0.0):
    font = ImageFont.truetype(FONT, size)
    w, lh, pad = 720, int(size * 1.55), 44
    img = Image.new("RGB", (w, pad * 2 + lh * len(lines)), BG)
    d = ImageDraw.Draw(img)
    for i, (left, right) in enumerate(lines):
        y = pad + i * lh
        d.text((pad, y), left, font=font, fill=ink)
        if right:
            tw = d.textlength(right, font=font)
            d.text((w - pad - tw, y), right, font=font, fill=ink)
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor=BG)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    img.save(path)
    print("wrote", path)


SEP = ("-" * 34, "")

CASES = {
    # qty x unit price: expected price_idr is the LINE total (36.000),
    # not the unit price (18.000) - a classic silent-error shape.
    "receipt4-qty.png": [
        ("KOPI SENJA", ""), ("Jl. Kenanga No. 3, Bandung", ""),
        ("29-12-2026 19:42", ""), SEP,
        ("Es kopi susu", ""), ("  2 x 18.000", "36.000"),
        ("Roti bakar coklat", ""), ("  1 x 15.000", "15.000"),
        ("Air mineral", ""), ("  2 x 5.000", "10.000"),
        SEP, ("TOTAL", "61.000"), ("Tunai", "100.000"),
        ("Kembali", "39.000"), ("Terima kasih", ""),
    ],
    # PPN 11% tax line must be kept as a positive line or items != total.
    "receipt5-ppn.png": [
        ("RM PADANG SEDERHANA", ""), ("Jl. Sudirman No. 88, Jakarta", ""),
        ("29-12-2026 12:05", ""), SEP,
        ("Nasi rendang", "40.000"), ("Es jeruk", "10.000"),
        ("Kerupuk kulit", "10.000"), SEP,
        ("Subtotal", "60.000"), ("PPN 11%", "6.600"),
        ("TOTAL", "66.600"), ("Debit BCA", "66.600"),
        ("Terima kasih", ""),
    ],
    # Traps: transaction number, cash and change are NOT items.
    "receipt6-cash.png": [
        ("TOKO SUMBER REJEKI", ""), ("Pasar Baru Blok C-14", ""),
        ("29-12-2026 08:17", ""), ("No. Transaksi 004512", ""), SEP,
        ("Sabun mandi", "12.500"), ("Sampo sachet", "9.500"),
        ("Deterjen 800g", "23.000"), SEP,
        ("TOTAL", "45.000"), ("Tunai", "100.000"),
        ("Kembali", "55.000"), ("Terima kasih", ""),
    ],
    # Long list, smaller print: coverage over 8 lines.
    "receipt7-long.png": [
        ("SWALAYAN MAKMUR", ""), ("Jl. Diponegoro No. 21, Semarang", ""),
        ("29-12-2026 17:30", ""), SEP,
        ("Beras 2kg", "27.000"), ("Ayam potong 1kg", "38.500"),
        ("Bawang merah", "14.000"), ("Cabai rawit", "9.000"),
        ("Tomat 500g", "8.500"), ("Kecap manis", "11.000"),
        ("Teh celup isi 25", "7.500"), ("Biskuit kaleng", "32.000"),
        SEP, ("TOTAL", "147.500"), ("Tunai", "150.000"),
        ("Kembali", "2.500"), ("Terima kasih", ""),
    ],
    # Faded thermal print, slight rotation: the retake-prompt case.
    "receipt8-faded.png": [
        ("WARUNG BU TINI", ""), ("Jl. Melati No. 7, Yogyakarta", ""),
        ("28-12-2026 07:55", ""), SEP,
        ("Bubur ayam", "15.000"), ("Sate usus", "10.000"),
        ("Teh hangat", "4.000"), SEP,
        ("TOTAL", "29.000"), ("Tunai", "30.000"),
        ("Kembali", "1.000"), ("Terima kasih", ""),
    ],
}

if __name__ == "__main__":
    for name, lines in CASES.items():
        kw = {}
        if name.startswith("receipt7"):
            kw["size"] = 26
        if name.startswith("receipt8"):
            kw = {"ink": (150, 148, 140), "rotate": -2.0, "blur": 0.8}
        render(lines, ROOT / "examples" / name, **kw)
