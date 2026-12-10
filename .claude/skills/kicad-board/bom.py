#!/usr/bin/env python3
"""Regenerate a design's BOM.csv from its schematic, keeping what was looked up by hand.

    python3 .claude/skills/kicad-board/bom.py --design tl5500_13c_3t            # rewrite <design>/BOM.csv
    python3 .claude/skills/kicad-board/bom.py --design ... --check              # only report what would change (exit 1 if anything)
    python3 .claude/skills/kicad-board/bom.py --design ... price <MPN> <price> <stock> "<lead time>" [--date YYYY-MM-DD]
    ... [--sch copy/x.kicad_sch] [--bom copy/BOM.csv]                            # try it on copies first

One line per manufacturer part number. Two sources:

- From the schematic netlist (the symbol fields): Refs, Qty (fitted parts only; DNP parts stay in
  Refs and are named in Notes), Manufacturer, MPN, Package, Supplier, Supplier PN, Non-magnetic.
- From the existing BOM.csv, matched by MPN: Group, Function, Description, Price qty 1, Stock,
  Lead time, Checked, Status, Notes. These are edited in the CSV (or with `price`), not here.

A part number that is new on the schematic gets a line in the group "New" with no price and the
status TBD: look it up (part-lookup skill, qty 1), then run `price` and fill in Group, Function,
Status and Notes. A part number that left the schematic is dropped and reported. Lines whose Refs
is "—" are not on the schematic and are kept as they are. The Total line is recomputed; lines
without a price are left out of it and counted in its Notes.

`price` takes the numbers read from the distributor page for one unit (never a reel or 1ku price)
and stamps the line with today's date.
"""
import csv, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netlist import board_netlist
from design import pop_design

BOM = SCH = None                             # set in main() from --design (or --bom / --sch)
HDR = ["Group", "Function", "Refs", "Qty", "Manufacturer", "MPN", "Description", "Package", "Supplier", "Supplier PN", "Non-magnetic",
       "Price qty 1 (USD)", "Ext. (USD)", "Stock", "Lead time", "Checked", "Status", "Notes"]
COL = {h: i for i, h in enumerate(HDR)}
NOT_BOM = ("TP", "NT")                       # test points and net ties are copper only
DNP_NOTE = re.compile(r"(?:; )?(?:[A-Z]+\d+ )+not fitted \(DNP\)$")
UNPRICED_NOTE = re.compile(r"(?:; )?\d+ lines? without a price (?:is|are) not included$")


def refkey(r):
    m = re.match(r"([A-Za-z]+)(\d+)", r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)


def read():
    if not os.path.exists(BOM):
        return []
    rows = list(csv.reader(open(BOM, newline="")))
    if rows[0] != HDR:
        sys.exit(f"{BOM}: unexpected header, expected\n{HDR}")
    return rows[1:]


def build(old):
    """Return (rows, messages) for the current schematic, from the old rows."""
    nl = board_netlist(SCH)
    by_mpn, extra, total_old, groups = {}, [], None, []
    for r in old:
        if r[0] == "Total":
            total_old = r
        elif r[COL["Refs"]] == "—":
            extra.append(r)
        else:
            by_mpn[r[COL["MPN"]]] = r
            if r[0] not in groups:
                groups.append(r[0])
    parts = {}
    for ref, c in nl.comps.items():
        mpn = c["fields"].get("Manufacturer Part Number", "")
        if ref.startswith(NOT_BOM) or mpn in ("", "-", "N/A"):
            continue
        parts.setdefault(mpn, []).append(ref)
    out, msgs = [], []
    for mpn, refs in parts.items():
        refs.sort(key=refkey)
        f = nl.comps[refs[0]]["fields"]
        dnp = [r for r in refs if nl.comps[r]["dnp"]]
        qty = len(refs) - len(dnp)
        o = by_mpn.get(mpn)
        if o is None:
            o = [""] * len(HDR)
            o[COL["Group"]], o[COL["Function"]], o[COL["Description"]] = "New", "", f.get("Description", "")
            o[COL["Status"]], o[COL["Notes"]] = "TBD", "price and stock not checked"
            msgs.append(f"new part {mpn} ({' '.join(refs)}): no price yet")
        r = list(o)
        r[COL["Refs"]], r[COL["Qty"]], r[COL["MPN"]] = " ".join(refs), str(qty), mpn
        for col, field in (("Manufacturer", "Manufacturer"), ("Package", "Package"), ("Supplier", "Supplier"), ("Supplier PN", "Supplier Part Number"),
                           ("Non-magnetic", "Non-magnetic")):
            r[COL[col]] = f.get(field, "")
        price = r[COL["Price qty 1 (USD)"]]
        r[COL["Ext. (USD)"]] = f"{float(price) * qty:.2f}" if price else ""
        notes = DNP_NOTE.sub("", r[COL["Notes"]])
        if dnp:
            notes += ("; " if notes else "") + " ".join(dnp) + " not fitted (DNP)"
        r[COL["Notes"]] = notes
        if mpn in by_mpn and r != o:
            changed = [h for h in HDR if r[COL[h]] != o[COL[h]]]
            msgs.append(f"{mpn}: {', '.join(f'{h} {o[COL[h]]!r} -> {r[COL[h]]!r}' for h in changed)}")
        out.append(r)
    for mpn, o in by_mpn.items():
        if mpn not in parts:
            msgs.append(f"dropped {mpn} ({o[COL['Refs']]}): no longer on the schematic")
    order = groups + ["New"]
    out.sort(key=lambda r: (order.index(r[0]), r[1], refkey(r[COL["Refs"]].split()[0])))
    # total line
    t = list(total_old) if total_old else ["Total"] + [""] * (len(HDR) - 1)
    unpriced = [r for r in out if not r[COL["Price qty 1 (USD)"]]]
    t[COL["Qty"]] = str(sum(int(r[COL["Qty"]]) for r in out))
    t[COL["Ext. (USD)"]] = f"{sum(float(r[COL['Ext. (USD)']]) for r in out if r[COL['Ext. (USD)']]):.2f}"
    t[COL["Checked"]] = max([r[COL["Checked"]] for r in out if r[COL["Checked"]]] or [""])
    notes = UNPRICED_NOTE.sub("", t[COL["Notes"]])
    if unpriced:
        notes += ("; " if notes else "") + f"{len(unpriced)} line{'s' if len(unpriced) > 1 else ''} without a price {'are' if len(unpriced) > 1 else 'is'} not included"
    t[COL["Notes"]] = notes
    return out + extra + [t], msgs


def write(rows):
    with open(BOM, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HDR)
        w.writerows(rows)


def main():
    global BOM, SCH
    a = sys.argv[1:]
    d = pop_design(a) if "--design" in a or not ("--bom" in a and "--sch" in a) else None
    if d:
        BOM, SCH = d.bom, d.root_sch
    for opt in ("--bom", "--sch"):                 # work on copies (scratchpad) instead of the repo's files
        if opt in a:
            v = os.path.abspath(a[a.index(opt) + 1]); del a[a.index(opt):a.index(opt) + 2]
            BOM, SCH = (v, SCH) if opt == "--bom" else (BOM, v)
    old = read()
    if a and a[0] == "price":
        date = datetime.date.today().isoformat()
        if "--date" in a:
            date = a[a.index("--date") + 1]; del a[a.index("--date"):a.index("--date") + 2]
        if len(a) != 5:
            sys.exit(__doc__)
        _, mpn, price, stock, lead = a
        hit = [r for r in old if r[COL["MPN"]] == mpn]
        if not hit:
            sys.exit(f"{mpn} is not in {BOM}; run bom.py first so that the schematic's parts have a line")
        for r in hit:
            r[COL["Price qty 1 (USD)"]], r[COL["Stock"]], r[COL["Lead time"]], r[COL["Checked"]] = f"{float(price):.2f}", stock, lead, date
            r[COL["Notes"]] = r[COL["Notes"]].replace("price and stock not checked", "").strip("; ")
    rows, msgs = build(old)
    for m in msgs:
        print(" ", m)
    t = rows[-1]
    lines = sum(1 for r in rows if r[0] != "Total" and r[COL["Refs"]] != "—")
    print(f"{lines} BOM lines, {t[COL['Qty']]} fitted parts, total ${t[COL['Ext. (USD)']]}" + (f"  ({t[COL['Notes']]})" if "without a price" in t[COL["Notes"]] else ""))
    same = rows == old
    if "--check" in a:
        print("BOM.csv is up to date" if same else "BOM.csv would change")
        sys.exit(0 if same else 1)
    if same:
        print("BOM.csv unchanged")
    else:
        write(rows)
        print("wrote", BOM)


if __name__ == "__main__":
    main()
