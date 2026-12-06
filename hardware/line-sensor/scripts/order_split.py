#!/usr/bin/env python3
"""Split order.csv into the upload files for the two distributors and add up the totals.

order_digikey.csv  for the DigiKey BOM upload (digikey.de, myLists / BOM Manager): part number, quantity, reference,
                   manufacturer and MPN, so lines without a DigiKey number can be matched by MPN in the upload
order_lcsc.csv     for the LCSC BOM tool (lcsc.com, BOM Tool): LCSC part number, quantity, MPN, comment
The buy_from column of order.csv decides where a line goes, buy_qty is the cart quantity (LCSC minimum order
quantities already applied). The JLCPCB line (stencil) is left out, it goes with the PCB order.

Usage, from hardware/line-sensor: python3 scripts/order_split.py
"""
import csv
from pathlib import Path

D = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(D / "order.csv")))


def ref(r):
    refs = r["references"] or "off-board"
    return f"{r['value']} {refs}"[:48]


totals = {}
with open(D / "order_digikey.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Digi-Key Part Number", "Quantity", "Customer Reference", "Manufacturer", "Manufacturer Part Number"])
    for r in rows:
        if r["buy_from"] == "DigiKey":
            w.writerow([r["digikey_pn"], r["buy_qty"], ref(r), r["manufacturer"], r["mpn"]])
with open(D / "order_lcsc.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Comment"])
    for r in rows:
        if r["buy_from"] == "LCSC":
            w.writerow([r["lcsc_pn"], r["buy_qty"], r["mpn"], ref(r)])

for r in rows:
    if r["unit_price"]:
        key = (r["buy_from"], r["currency"])
        totals.setdefault(key, [0, 0.0])
        totals[key][0] += 1
        totals[key][1] += float(r["buy_qty"]) * float(r["unit_price"])
for (shop, cur), (n, t) in sorted(totals.items()):
    print(f"{shop:8s} {n:3d} lines  {t:8.2f} {cur} (without VAT and shipping)")
missing = [f"{r['buy_from']}: {ref(r)} (MPN {r['mpn'] or '-'})" for r in rows
           if (r["buy_from"] == "DigiKey" and not r["digikey_pn"]) or (r["buy_from"] == "LCSC" and not r["lcsc_pn"])]
if missing:
    print("no distributor number, matched by MPN only:")
    for m in missing: print("  " + m)
