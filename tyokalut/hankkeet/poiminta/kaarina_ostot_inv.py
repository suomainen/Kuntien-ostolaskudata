"""Investointikoodien tarkastelu Kaarinan ostolaskudatasta (vain luku).
python3 -I kaarina_ostot_inv.py <kansio>"""
import sys, glob, collections, openpyxl

for f in sorted(glob.glob(sys.argv[1] + "/ostolaskut_20*.xlsx")):
    wb = openpyxl.load_workbook(f, read_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    hdr = None
    for r in rows:
        if r and "Tili" in [str(x).strip() if x else "" for x in r]:
            hdr = [str(x).strip() if x else "" for x in r]
            break
    idx = {h: i for i, h in enumerate(hdr)}
    kc = next((h for h in ("Palveluluokka", "Toiminto") if h in idx), None)
    sumc = next(h for h in hdr if "umma" in h)
    print("==", f.split("/")[-1], "sarakkeet:", hdr)
    if not kc:
        print("  ei Palveluluokka/Toiminto -saraketta")
        continue
    agg = collections.defaultdict(lambda: [0, 0.0])
    va = collections.defaultdict(lambda: [0, 0.0])
    tot = 0.0
    ex = {}
    for r in rows:
        k = str(r[idx[kc]] or "").strip()
        if not k.upper().startswith("I"):
            continue
        s = float(r[idx[sumc]] or 0)
        tot += s
        agg[k][0] += 1; agg[k][1] += s
        key = (k, str(r[idx["Vastuualuetunnus"]]), r[idx["Vastuualue"]], str(r[idx["Tili"]]))
        va[key][0] += 1; va[key][1] += s
        ex.setdefault(k, r)
    print(f"  {kc} I-alkuiset: {len(agg)} koodia, summa {tot:,.0f} €")
    for k, (n, s) in sorted(agg.items(), key=lambda x: -x[1][1])[:40]:
        print(f"   {k:10s} n={n:5d} {s:14,.0f}")
    print("  esimerkki:", ex[max(agg, key=lambda k: agg[k][1])])
    print("  koodi x vastuualue x tili (top 25):")
    for k, (n, s) in sorted(va.items(), key=lambda x: -x[1][1])[:25]:
        print(f"   {k} n={n} {s:,.0f}")
