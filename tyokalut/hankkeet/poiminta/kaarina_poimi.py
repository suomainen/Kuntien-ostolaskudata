"""Poimii Kaarinan tilinpäätösten investointiosan toteutumisvertailut (2020-2025).
Aja: python3 -I kaarina_poimi.py <pdf-kansio> <tulos.json>
"""
import sys, re, json, subprocess, itertools

PDFDIR, OUT = sys.argv[1], sys.argv[2]
BASE = "https://kaarina.fi/sites/default/files/media/files/"
LAHTEET = {
    2020: ("kaarinan-kaupungin-tilinpaatoskirja-2020-allekirjoitettu_0.pdf", 114, 115),
    2021: ("tp-2021-kha_0.pdf", 123, 124),
    2022: ("kaarinan-kaupungin-tilinpaatoskirja-2022.pdf", 143, 144),
    2023: ("tp-2023_allekirjoitettu.pdf", 128, 129),
    2024: ("tp-2024-kha.pdf", 124, 125),
    2025: ("kaarinan-kaupungin-tilinpaatos-2025.pdf", 137, 138),
}
RYHMAT = {
    "Rakennushankkeet", "Talonrakennushankkeet", "Rakennushankkeet leasing-rahoituksella",
    "Rahoitushankkeet leasing-rahoituksella", "Infrapalvelut", "Liikunta- ja viherpalvelut",
    "Vesihuoltolaitos", "Tila- ja ravintopalvelut", "Talonrakennus- ja kunnossapito",
    "Kaupunkikehityspalvelut", "Lautakuntien investoinnit", "Osakkeet ja osuudet",
}
ERIKOIS = {"Rahoitusosuudet investointimenoihin", "Investointimenot", "Netto"}
TUNNETUT = RYHMAT | ERIKOIS | {"Kaupunkikehityslautakunta", "Sosiaali- ja terveyslautakunta"}

HEADER = re.compile(r"Poikkeama|Talousarvio|TA 20\d\d|MTA|\(1000|euroa\)|^\s*\(%\)\s*$|"
                    r"Tilinpäätös 20|toteutumisvertailu|^\s*\d{1,3}\s*$|^\s*-\s*$|(^|\s|-)muutokset")
NUMLINE = re.compile(r"^[-\d\s,%]+$")


def lukuehdokkaat(tokens):
    """Kaikki tavat ryhmitellä numeroryhmät luvuiksi (tuhaterotin = välilyönti)."""
    n = len(tokens)
    def rec(i):
        if i == n:
            yield []
            return
        t = tokens[i]
        if not re.fullmatch(r"-?(0|[1-9]\d{0,2})", t):
            return
        val = t
        for j in range(i + 1, n + 1):
            if j > i + 1:
                if not re.fullmatch(r"\d{3}", tokens[j - 1]) or t.lstrip("-") == "0":
                    break
                val += tokens[j - 1]
            for rest in rec(j):
                yield [int(val)] + rest
    yield from rec(0)


def jasenna_luvut(s):
    """Palauttaa (ta, muutos, mta, tp, poikkeama, pct, varmuus)."""
    s = s.replace(" ", " ")
    pct = None
    m = re.search(r"(-?\d+,\d+)\s*%\s*$", s)
    if m:
        pct = float(m.group(1).replace(" ", "").replace(",", "."))
        s = s[:m.start()]
    tokens = s.split()
    ok = []
    for c in lukuehdokkaat(tokens):
        for k in (5, 4, 3):
            if len(c) != k:
                continue
            if k == 5:
                ta, mu, mta, tp, po = c
            elif k == 4:  # muutos puuttuu (tyhjä solu)
                ta, mta, tp, po = c; mu = 0
            else:         # muutos ja poikkeama puuttuvat
                ta, mta, tp = c; mu = 0; po = tp - mta
            if abs(ta + mu - mta) > 1 or abs(tp - mta - po) > 1:
                continue
            if pct is not None and abs(mta) >= 100:
                if abs((tp - mta) / mta * 100 - pct) > max(2.0, 100.0 / abs(mta)):
                    continue
            ok.append((ta, mu, mta, tp, po, k))
    uniq = {o[:5]: o for o in ok}
    if not uniq:
        # Varatulkinta: lähteen yksi sarake on ristiriitainen (poikkeama tai TA+muutos != MTA).
        for c in lukuehdokkaat(tokens):
            if len(c) != 5:
                continue
            ta, mu, mta, tp, po = c
            pct_ok = pct is None or abs(mta) < 100 or abs((tp - mta) / mta * 100 - pct) <= 2.0
            if abs(ta + mu - mta) <= 1 and pct_ok:
                uniq[tuple(c)] = (ta, mu, mta, tp, po, "VARA: poikkeama-sarake ei täsmää (TP-MTA)")
            elif abs(tp - mta - po) <= 1 and pct_ok:
                uniq[tuple(c)] = (ta, mu, mta, tp, po, "VARA: TA+muutos != MTA lähteessä")
    return list(uniq.values()), pct


def rivit(pdf, a, b):
    txt = subprocess.run(["pdftotext", "-layout", "-f", str(a), "-l", str(b), pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    sivu = a
    out = []
    started = False
    for line in txt.split("\n"):
        if "\f" in line:
            sivu += line.count("\f")
            line = line.replace("\f", "")
        line = re.sub(r"[^\x20-\x7e -ɏ]", "", line).rstrip()
        if not started:
            if "(1000 euroa)" in line:
                started = True
            continue
        if not line.strip() or HEADER.search(line):
            continue
        out.append((sivu, line))
        if line.strip().startswith("Netto"):
            break
    return out


def yhdista(head, tail):
    a, b = head.strip(), tail.strip()
    if a.endswith("-") and not a.endswith(" -"):
        return a + b  # tavuviiva säilyy (esim. leasing-rahoituksella)
    if (a + b) in TUNNETUT:
        return a + b  # rikkinäinen tavutus ilman viivaa
    return a + " " + b


def poimi(vuosi):
    fn, a, b = LAHTEET[vuosi]
    ls = rivit(f"{PDFDIR}/tp{vuosi}.pdf", a, b)
    recs = []
    pending = None
    for i, (sivu, line) in enumerate(ls):
        st = line.strip()
        if NUMLINE.match(st):
            name, num = pending or "", st
            pending = None
        else:
            m = re.search(r"\s(-?\d)", " " + st)
            if m and re.search(r"\d", st[m.start():]) and NUMLINE.match(st[m.start():].strip()) \
                    and len(st[m.start():].split()) >= 2:
                name, num = st[:m.start()].strip(), st[m.start():]
                if pending:
                    name = yhdista(pending, name); pending = None
            else:
                nxt = ls[i + 1][1].strip() if i + 1 < len(ls) else ""
                if NUMLINE.match(nxt):
                    pending = st if not pending else yhdista(pending, st)
                elif recs:
                    recs[-1]["nimi"] = yhdista(recs[-1]["nimi"], st)
                continue
        cands, pct = jasenna_luvut(num)
        recs.append({"nimi": name, "sivu": sivu, "raaka": num.strip(), "cands": cands, "pct": pct})
    return recs


ALIAS = {  # perusteltu 2025 s.139 "edellisten vuosien käyttö" -kertymillä
    "piispanlähteen yläkoulu": "Piispanlähteen nuortentalo (yläkoulu)",
    "piispanlähteen nuortentalo": "Piispanlähteen nuortentalo (yläkoulu)",
    "piispanlähteen alakoulu": "Piispanlähteen lastentalo (alakoulu)",
    "piispanlähteen lastentalo": "Piispanlähteen lastentalo (alakoulu)",
    "piispanristin alueen uusi päiväkoti": "Kairiskulman päiväkoti",
    "kairiskulman päiväkoti": "Kairiskulman päiväkoti",
    "valkeavuoren lasten ja nuorten talo": "Valkeavuoren kampus (lasten ja nuorten talo)",
    "vapaa-ajan lautakunta / hyvinvointilautakunta": "Vapaa-ajan lautakunta",
    "maanmyynti ja -hankinta (netto)": "Maanhankinta",
}
RYHMA_ALIAS = {"Rakennushankkeet": "Talonrakennushankkeet",
               "Tila- ja ravintopalvelut": "Talonrakennus- ja kunnossapito",
               "Rakennushankkeet leasing-rahoituksella": "Rahoitushankkeet leasing-rahoituksella"}


def avain(n):
    k = re.sub(r"\s+", " ", re.sub(r"\s*\*+$", "", n)).strip()
    return ALIAS.get(k.lower(), k)


def pitkaaikaiset(pdf, sivu):
    txt = subprocess.run(["pdftotext", "-layout", "-f", str(sivu), "-l", str(sivu), pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    out = []
    for line in txt.split("\n"):
        m = re.search(r"\s(-?\d[\d ,%-]*)$", " " + line.rstrip())
        if not m or "%" not in line:
            continue
        nums = m.group(1)
        pcts = re.findall(r"-?\d+,\d+\s*%", nums)
        rest = re.sub(r"-?\d+,\d+\s*%", " ", nums).split()
        sols = []
        for c in lukuehdokkaat(rest):
            if len(c) != 8:
                continue
            ka, ed, ta, mu, mta, tp, po, kay = c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7]
            if abs(ta + mu - mta) <= 1 and abs(tp - mta - po) <= 1 and abs(ed + tp - kay) <= 1:
                sols.append(c)
        if len(sols) == 1:
            out.append(sols[0])
        elif re.search(r"\d", line):
            out.append(("EPÄSELVÄ", line.strip(), len(sols)))
    return out


def main():
    data = {"kunta": "kaarina", "yksikko": "euroa (lähteessä 1000 €, kerrottu 1000:lla)",
            "huom": ("Taulukon otsikko 'Investoinnit, netto': rivikohtaiset luvut ovat taulukon "
                     "esittämiä nettolukuja; erillisiä tulo-/menosarakkeita ei ole. "
                     "'Rahoitusosuudet investointimenoihin' on tulo, joka erottaa Investointimenot "
                     "ja Netto -rivit."),
            "lahteet": {}, "hankkeet": [], "yhteensa": {}, "epavarmat": []}
    for v, (fn, a, b) in LAHTEET.items():
        data["lahteet"][str(v)] = {"url": BASE + fn, "sivut": f"{a}-{b}" + (", 139" if v == 2025 else "")}
        recs = poimi(v)
        ryhma = None
        ryhmat, erik = {}, {}
        for r in recs:
            if len(r["cands"]) != 1:
                data["epavarmat"].append({"vuosi": v, "sivu": r["sivu"], "rivi": r["nimi"],
                                          "raaka": r["raaka"], "syy": f"{len(r['cands'])} tulkintaa"})
                continue
            ta, mu, mta, tp, po, k = r["cands"][0]
            if isinstance(k, str):
                data["epavarmat"].append({"vuosi": v, "sivu": r["sivu"], "rivi": r["nimi"],
                                          "raaka": r["raaka"], "syy": k})
            E = lambda x: x * 1000
            if r["nimi"] in ERIKOIS:
                erik[r["nimi"]] = {"ta": E(ta), "ta_muutos": E(mu), "ta_muutettu": E(mta), "toteuma": E(tp)}
                continue
            if r["nimi"] in RYHMAT:
                ryhma = r["nimi"]
                ryhmat[ryhma] = {"ta": E(ta), "ta_muutos": E(mu), "ta_muutettu": E(mta),
                                 "toteuma": E(tp), "sivu": r["sivu"]}
                continue
            data["hankkeet"].append({
                "vuosi": v, "ryhma": ryhma, "ryhma_avain": RYHMA_ALIAS.get(ryhma, ryhma),
                "hanke": r["nimi"], "avain": avain(r["nimi"]),
                "ta": E(ta), "ta_muutos": E(mu), "ta_muutettu": E(mta), "toteuma": E(tp),
                "tulot": None, "netto": None, "kustannusarvio": None,
                "kertyma_ed_vuodet": None, "kertyma_vuoden_lopussa": None, "valmistuminen": None,
                "sivu": r["sivu"]})
        if v == 2025:
            pa = pitkaaikaiset(f"{PDFDIR}/tp2025.pdf", 139)
            rows = [h for h in data["hankkeet"] if h["vuosi"] == 2025 and h["ryhma"] == "Talonrakennushankkeet"]
            if len(pa) != len(rows) or any(isinstance(x[0], str) for x in pa):
                data["epavarmat"].append({"vuosi": 2025, "sivu": 139, "rivi": "pitkäaikaiset",
                                          "syy": f"rivimäärä {len(pa)} vs {len(rows)}: {pa}"})
            else:
                for h, c in zip(rows, pa):
                    ka, ed, ta, mu, mta, tp, po, kay = c[:8]
                    assert (ta * 1000, mta * 1000, tp * 1000) == (h["ta"], h["ta_muutettu"], h["toteuma"]), (h, c)
                    h["kustannusarvio"] = ka * 1000
                    h["kertyma_ed_vuodet"] = ed * 1000
                    h["kertyma_vuoden_lopussa"] = kay * 1000
                    h["kustannusarvio_sivu"] = 139
            VALM = {"Kairiskulman päiväkoti": "2025", "Piispanlähteen nuortentalo": "2025",
                    "Valkeavuoren lasten ja nuorten talo": "2025 (syksy)",
                    "Krossin paloasema": "2025-08"}
            for h in data["hankkeet"]:
                if h["vuosi"] == 2025 and h["hanke"] in VALM:
                    h["valmistuminen"] = VALM[h["hanke"]]
                    h["valmistuminen_lahde"] = "TP 2025 s. 139-140 (teksti)"
                if h["vuosi"] == 2025 and h["hanke"] == "Krossin paloasema":
                    h["huom"] = ("Kokonaishankekustannus 12 020 000 € (alv 0 %), maksettu Kuntarahoituksen "
                                 "kiinteistöleasingilla (s. 140); ei kaupungin investointimenoissa.")
                if h["vuosi"] == 2025 and h["hanke"].startswith("Lukion peruskorjaus"):
                    h["huom"] = "Kustannusennuste tarkentunut 8,3 -> n. 6,4 milj. € (s. 139 alaviite)"
                if h["vuosi"] == 2025 and h["hanke"].startswith("Piikkiön yhtenäiskoulu"):
                    h["huom"] = "Kustannusarvio 300 t€ = suunnittelumääräraha; lopullinen n. 40 milj. € (s. 139 alaviite)"
                if h["vuosi"] == 2025 and h["hanke"] == "Uimahalli":
                    h["huom"] = "Vain suunnittelumääräraha; kustannusarvio tarkentuu (s. 139 alaviite)"
        # tarkistukset
        tark = []
        for g, gv in ryhmat.items():
            rows = [h for h in data["hankkeet"] if h["vuosi"] == v and h["ryhma"] == g]
            for f in ("ta", "ta_muutettu", "toteuma"):
                s = sum(h[f] for h in rows)
                if abs(s - gv[f]) > 1000 * max(1, len(rows) // 2):
                    tark.append(f"{g} {f}: hankkeet {s} vs ryhmä {gv[f]}")
                gv.setdefault("hankesumma_" + f, s)
        kaikki = sum(gv["toteuma"] for gv in ryhmat.values())
        menot = erik.get("Investointimenot", {}).get("toteuma")
        netto = erik.get("Netto", {}).get("toteuma")
        rah = erik.get("Rahoitusosuudet investointimenoihin", {}).get("toteuma")
        ero = kaikki - menot if menot is not None else None
        data["yhteensa"][str(v)] = {
            "ryhmat": {g: gv["toteuma"] for g, gv in ryhmat.items()},
            "ryhmat_taysi": ryhmat,
            "kaikki": kaikki,
            "investointimenot_taulukko": menot,
            "rahoitusosuudet_investointimenoihin": rah,
            "netto_taulukko": netto,
            "erikoisrivit": erik,
            "tarkistus_ryhmat": "ok" if not tark else tark,
            "tarkistus": "ok" if ero is not None and abs(ero) <= 2000 else f"ero {ero} €",
        }
    RL = {  # rahoituslaskelma, kaupunki, investointimenot (€), sivu
        2020: (19323933.83, 119), 2021: (26442793.30, 128), 2022: (19313478.62, 148),
        2023: (37797505.06, 134), 2024: (52170105.50, 131), 2025: (33472853.09, 146)}
    HUOM = {
        2021: "Ryhmien summa (25 720 t€) ≈ Netto-rivi (25 726 t€), ei Investointimenot-riviä (26 443 t€ = Netto + rahoitusosuudet 717 t€): ryhmäluvut näyttävät olevan rahoitusosuuksilla vähennettyjä.",
        2022: "Ryhmien summa (18 985 t€) ei täsmää Investointimenot- (19 313) eikä Netto-riviin (19 035); erotusta 328 t€ ei voi kohdistaa taulukosta. Rahoitusosuudet-rivillä MTA 750 vaikka TA+muutos = 0; Investointimenot-rivin MTA 37 463 = 36 713 + 750. Rakennushankkeet-rivin poikkeama-sarake (-11 159) ei täsmää TP-MTA (-11 209).",
        2023: "Talonrakennushankkeet-rivin poikkeama-sarake (-10 417) ei täsmää TP-MTA (-10 467); TP 18 843 täsmää hankeriveihin.",
    }
    for v, y in data["yhteensa"].items():
        rl, sv = RL[int(v)]
        y["rahoituslaskelma_investointimenot"] = rl
        y["rahoituslaskelma_sivu"] = sv
        e = y["kaikki"] - rl
        y["tarkistus"] = ("ok" if abs(e) < 1000 else f"ero {round(e):+d} €") + \
            f" (ryhmät {y['kaikki']} € vs rahoituslaskelma {rl:.2f} €; lähde 1000 €:n tarkkuudella)"
        rows = []
        for g, gv in y["ryhmat_taysi"].items():
            for f in ("ta", "ta_muutettu", "toteuma"):
                d = gv["hankesumma_" + f] - gv[f]
                if d:
                    rows.append(f"{g} {f}: hankerivit-ryhmä = {d:+d} € (pyöristys)")
        y["tarkistus_ryhmat"] = "ok" if not rows else rows
        if int(v) in HUOM:
            y["huom"] = HUOM[int(v)]
    for h in data["hankkeet"]:
        if h["vuosi"] == 2025 and h["hanke"] == "Uimahalli" and h["kustannusarvio"] == 0:
            h["kustannusarvio"] = None
            h["huom"] += " Taulukossa kokonaiskustannusarvio 0."
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for v, y in data["yhteensa"].items():
        n = sum(1 for h in data["hankkeet"] if h["vuosi"] == int(v))
        print(v, n, "rivit", y["kaikki"], y["investointimenot_taulukko"], y["netto_taulukko"],
              y["rahoitusosuudet_investointimenoihin"], y["tarkistus"], y["tarkistus_ryhmat"])
    print("epävarmat:", data["epavarmat"])


main()
