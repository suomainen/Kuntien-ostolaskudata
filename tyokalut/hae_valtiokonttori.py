"""Kuntien tilinpäätöksen tunnusluvut Valtiokonttorin kuntatalouden REST-rajapinnasta.

Vain standardikirjasto. Käyttö:
    python3 -I hae_vk.py [tulos.json]      # oletus: vk.json tämän tiedoston viereen
tai
    from hae_vk import hae_valtiokonttori
    hae_valtiokonttori({"paimio": "0136169-2"}, range(2021, 2026))

Koodien (tunnusluku = taksonomian datapisteen numerokoodi) merkitys on päätelty
rajapinnan XBRL-muodosta (/rest/v1/xbrl/dokumentti/...), jossa sama fakta on
metriikka + dimensiot (fi_MC-jäsenet), ja jäsenten nimet koodistot.suomi.fi:n
SBR-koodistosta "Kirjanpidon koodisto" (MC-2025-1). JSON-rivi yhdistettiin
XBRL-faktaan arvon perusteella leikkaamalla vastaavuudet usean kunnan/vuoden yli.
2025-aineistoista XBRL-muotoa ei ole; samat koodit löytyvät niistä ja täsmäävät
kuntien tilinpäätöksiin (ks. vk.json "koodit" -> "peruste").
"""
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

BASE = "https://prodkuntarest.westeurope.cloudapp.azure.com/rest/v1/json"
UA = "kuntien-ostolaskudata-paivitys"

# Hyväksymisvaiheen etusija: jälkikorjattu ennen lopullista. Alustavaa ei käytetä.
VAIHE_ETUSIJA = {"Jälkikorjattu": 0, "Lopullinen": 1, "Hyväksytty": 2}

# --- Koodit -------------------------------------------------------------------
# KKTR = kunnan rahoituslaskelma (tilinpäätös), osakokonaisuus k-t02, taksonomia jhs-2019-01/2020-01-07 kaikkina vuosina.
# KKNR = neljännesvuosiraportointi, kausi <vuosi>C12 = koko vuosi kumulatiivisena (k-t07 tuloslaskelma,
#        k-t09 tase, k-t13 investoinnit). Peruskunta, ei konserni.
KOODIT = {
    # XBRL: md103 | MCY=x80 "Investointimenot"
    "investointimenot": {"kokonaisuus": "KKTR", "osakokonaisuus": "k-t02", "tunnusluku": "1374"},
    # XBRL: md103 | MCY=x81 "Rahoitusosuudet investointimenoihin"
    "rahoitusosuudet": {"kokonaisuus": "KKTR", "osakokonaisuus": "k-t02", "tunnusluku": "1362"},
    # XBRL: md103 | MCY=x82 "Pysyvien vastaavien hyödykkeiden luovutustulot"
    "luovutustulot": {"kokonaisuus": "KKTR", "osakokonaisuus": "k-t02", "tunnusluku": "1001"},
    # XBRL: md103 | MCY=x73 "Vuosikate"
    "vuosikate": {"kokonaisuus": "KKTR", "osakokonaisuus": "k-t02", "tunnusluku": "1400"},
    # XBRL: md103 | MCY=x448 "Poistot ja arvonalentumiset" (sama koodi taksonomioissa 2020-04-01 ... 2024-03-26)
    "poistot_ja_arvonalentumiset": {"kokonaisuus": "KKNR", "osakokonaisuus": "k-t07", "tunnusluku": "1470"},
    # XBRL: md103 | MCY=x64 "Toimintakulut" ilman vastapuolidimensiota (= ulkoiset; sisäiset erikseen CPS=Sisäiset)
    "toimintakulut": {"kokonaisuus": "KKNR", "osakokonaisuus": "k-t07", "tunnusluku": "3418067"},
    # XBRL: md103 | MCY=x68 "Verotulot" (koodi ainoa kaikissa vuosissa esiintyvä verotulojen kokonaisluku)
    "verotulot": {"kokonaisuus": "KKNR", "osakokonaisuus": "k-t07", "tunnusluku": "3460403"},
    # Lainakanta 31.12. = pitkäaikainen + lyhytaikainen korollinen vieras pääoma (tase, mi53)
    #   4362557: "Pitkäaikainen (korollinen vieras pääoma)", 4363646: "Lyhytaikainen (korollinen vieras pääoma)"
    "lainakanta": {"kokonaisuus": "KKNR", "osakokonaisuus": "k-t09", "tunnusluku": ["4362557", "4363646"]},
}

# Investointimenot omaisuuslajeittain: KKNR k-t13, md103 | MCY=x80 Investointimenot | VAS=<omaisuuslaji>
OMAISUUSLAJIT_TARKKA = {
    "3764627": "Maa- ja vesialueiden hankinta",               # VAS x4148
    "3787979": "Muiden rakennusten uushankinta",              # VAS x4151
    "3717923": "Muut rakennukset, korjausinvestointi",        # VAS x2198
    "3741275": "Asuinrakennusten korjausinvestointi",         # VAS x4146
    "373":     "Kiinteät rakenteet ja laitteet",              # VAS x1725
    "3647867": "Kuljetusvälineet",                            # VAS x1726
    "3659543": "Muut koneet ja kalusto",                      # VAS x1727
    "3706247": "Tietokonelaitteet",                           # VAS x2172
    "443":     "Muut aineelliset hyödykkeet",                 # VAS x1729
    "3624515": "Tietokoneohjelmistot",                        # VAS x1714
    "3729599": "Muut aineettomat hyödykkeet",                 # VAS x2285
    "833":     "Osakkeet ja osuudet",                         # VAS x1736
}
OMAISUUSLAJIRYHMAT = {
    "maa_ja_vesialueet": ["3764627"],
    "rakennukset": ["3787979", "3717923", "3741275"],
    "kiinteat_rakenteet_ja_laitteet": ["373"],
    "koneet_ja_kalusto": ["3647867", "3659543", "3706247"],
    "muut_aineelliset": ["443"],
    "aineettomat": ["3624515", "3729599"],
    "osakkeet_ja_osuudet": ["833"],
}
KKNR_INVESTOINTIMENOT = "1374"  # k-t13: omaisuuslajien summa = tämä (voi poiketa KKTR:n luvusta, jos KKNR C12 ei ole päivitetty)


def _hae_json(url, yrityksia=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(yrityksia):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == yrityksia - 1:
                raise
            time.sleep(2 * (i + 1))


def hae_aineistot():
    d = _hae_json(f"{BASE}/aineistot")
    return d if isinstance(d, list) else next(iter(d.values()))


def _valitse(aineistot, kokonaisuus, ytunnus, kausi):
    ehd = [a for a in aineistot
           if a.get("ytunnus") == ytunnus and a.get("raportointikokonaisuus") == kokonaisuus
           and a.get("raportointikausi") == kausi and a.get("hyvaksymisvaihe") in VAIHE_ETUSIJA]
    if not ehd:
        return None
    # paras vaihe; saman vaiheen sisällä tuorein hyväksyntä
    paras = min(VAIHE_ETUSIJA[a["hyvaksymisvaihe"]] for a in ehd)
    ehd = [a for a in ehd if VAIHE_ETUSIJA[a["hyvaksymisvaihe"]] == paras]
    return max(ehd, key=lambda a: a.get("hyvaksymispvm") or "")


def _dokumentti(aineistot, kokonaisuus, ytunnus, kausi):
    a = _valitse(aineistot, kokonaisuus, ytunnus, kausi)
    if a is None:
        return None
    rivit = _hae_json(a["tunnusluvut"])
    if isinstance(rivit, dict):
        rivit = next(iter(rivit.values()))
    out = {}
    for r in rivit:
        try:
            out[(r["osakokonaisuus"], str(r["tunnusluku"]))] = float(r["arvo"])
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _arvo(doc, osa, koodit):
    if doc is None:
        return None
    if isinstance(koodit, str):
        koodit = [koodit]
    vals = [doc.get((osa, k)) for k in koodit]
    if any(v is None for v in vals):
        return None
    return round(sum(vals), 2)


def hae_valtiokonttori(ytunnukset, vuodet, aineistot=None):
    """ytunnukset: {kunta: ytunnus}, vuodet: iteroitava vuosia -> {kunta: {"vuosi": {...}}}"""
    if aineistot is None:
        aineistot = hae_aineistot()
    tulos = {}
    for kunta, yt in ytunnukset.items():
        tulos[kunta] = {}
        for v in vuodet:
            v = str(v)
            docs = {"KKTR": _dokumentti(aineistot, "KKTR", yt, v),
                    "KKNR": _dokumentti(aineistot, "KKNR", yt, v + "C12")}
            rivi = {}
            for nimi, k in KOODIT.items():
                rivi[nimi] = _arvo(docs[k["kokonaisuus"]], k["osakokonaisuus"], k["tunnusluku"])
            inv, ro, lt = rivi["investointimenot"], rivi["rahoitusosuudet"], rivi["luovutustulot"]
            rivi["nettoinvestoinnit"] = None if None in (inv, ro, lt) else round(inv - ro - lt, 2)
            kknr = docs["KKNR"]
            if kknr is None:
                rivi["omaisuuslajit"] = None
                rivi["omaisuuslajit_tarkka"] = None
                rivi["omaisuuslajit_yhteensa_kknr"] = None
            else:
                rivi["omaisuuslajit"] = {g: _arvo(kknr, "k-t13", ks) for g, ks in OMAISUUSLAJIRYHMAT.items()}
                rivi["omaisuuslajit_tarkka"] = {n: _arvo(kknr, "k-t13", c) for c, n in OMAISUUSLAJIT_TARKKA.items()}
                rivi["omaisuuslajit_yhteensa_kknr"] = _arvo(kknr, "k-t13", KKNR_INVESTOINTIMENOT)
            # Palveluluokittaiset investoinnit ovat KKTPP k-t06:ssa, mutta palveluluokkasarakkeiden koodeja ei voitu
            # tunnistaa (KKTPP:stä ei ole XBRL-muotoa eikä taksonomiapaketti ollut saatavilla) -> null.
            rivi["palveluluokat"] = None
            jarj = ["investointimenot", "rahoitusosuudet", "luovutustulot", "nettoinvestoinnit", "vuosikate",
                    "poistot_ja_arvonalentumiset", "lainakanta", "toimintakulut", "verotulot", "omaisuuslajit",
                    "omaisuuslajit_tarkka", "omaisuuslajit_yhteensa_kknr", "palveluluokat"]
            tulos[kunta][v] = {k: rivi[k] for k in jarj}
    return tulos


KUNNAT = {"paimio": "0136169-2", "lieto": "0134698-6", "kaarina": "0133226-9"}

PERUSTEET = {
    "investointimenot": "XBRL MCY=x80 'Investointimenot'; täsmää: Paimio 2025 9 944 308, Lieto 2025 16 175 t€, Kaarina 2025 33 473 t€ ja 2024 52 170 t€",
    "rahoitusosuudet": "XBRL MCY=x81 'Rahoitusosuudet investointimenoihin'; täsmää: Paimio 2025 525 000, Lieto 2025 48 t€, Kaarina 2025 742 t€",
    "luovutustulot": "XBRL MCY=x82 'Pysyvien vastaavien hyödykkeiden luovutustulot'; täsmää: Paimio 2025 260 857, Kaarina 2025 848 t€",
    "vuosikate": "XBRL MCY=x73 'Vuosikate'; täsmää: Paimio 2025 1 356 724, Lieto 2025 9 601 t€, Kaarina 2025 9 544 t€ ja 2024 17 906 t€",
    "poistot_ja_arvonalentumiset": "XBRL (KKNR 2021–2024) MCY=x448 'Poistot ja arvonalentumiset'; täsmää: Paimio 2025 3 359 t€, Kaarina 2025 14 673 t€ ja 2024 11 443 t€",
    "toimintakulut": "XBRL (KKNR 2021–2024) MCY=x64 'Toimintakulut' ilman vastapuolta = koko kansantalous + ulkomaat (ulkoiset, ei sisäisiä); ei verrattu tilinpäätökseen",
    "verotulot": "XBRL (KKNR 2021–2024) MCY=x68 'Verotulot' (vastapuolimuunnelmat samansuuruisia); ei verrattu tilinpäätökseen",
    "lainakanta": "XBRL (KKNR 2021–2024) 4362557 'Pitkäaikainen (korollinen vieras pääoma)' + 4363646 'Lyhytaikainen (korollinen vieras pääoma)'; täsmää: Paimio 2025 68 612 t€, Kaarina 2025 145 375 t€ ja 2024 124 375 t€",
    "omaisuuslajit": "XBRL (KKNR 2021–2024) k-t13 md103 MCY=x80 Investointimenot × VAS-omaisuuslaji; lajien summa = KKNR k-t13/1374 kaikissa 15 dokumentissa",
}


def main():
    ulos = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("vk.json")
    kunnat = hae_valtiokonttori(KUNNAT, range(2021, 2026))
    koodit = {k: dict(v, peruste=PERUSTEET[k]) for k, v in KOODIT.items()}
    koodit["omaisuuslajit"] = {"kokonaisuus": "KKNR", "osakokonaisuus": "k-t13",
                               "tunnusluku": {n: c for c, n in OMAISUUSLAJIT_TARKKA.items()},
                               "ryhmat": OMAISUUSLAJIRYHMAT, "peruste": PERUSTEET["omaisuuslajit"]}
    koodit["nettoinvestoinnit"] = {"kaava": "investointimenot - rahoitusosuudet - luovutustulot"}
    data = {
        "lahde": {
            "nimi": "Valtiokonttori, kuntien ja hyvinvointialueiden taloustietopalvelu (Rekisteripalvelun REST-rajapinta)",
            "url": BASE + "/aineistot",
            "lisenssi": "CC BY 4.0 (Valtiokonttorin rajapintaportaalin avoindata.tutkihallintoa.fi ilmoitus; kuntarest-sivulla ei omaa lisenssimainintaa)",
            "haettu": date.today().isoformat(),
            "kokonaisuudet": {"KKTR": "rahoituslaskelma (tilinpäätös)", "KKNR": "neljännesvuosiraportointi, kausi <vuosi>C12"},
            "huomiot": [
                "Peruskunta (ei konserni). Euroina, investointimenot positiivisina.",
                "Hyväksymisvaihe: jälkikorjattu ennen lopullista; alustavaa ei käytetä.",
                "Omaisuuslajit, poistot, lainakanta, toimintakulut ja verotulot ovat KKNR C12 -aineistosta; joinakin vuosina KKNR:n investointimenot poikkeavat KKTR:stä (ks. omaisuuslajit_yhteensa_kknr).",
                "Palveluluokat: null - KKTPP k-t06 sisältää investoinnit palveluluokittain, mutta palveluluokkakoodeja ei voitu tunnistaa.",
            ],
        },
        "koodit": koodit,
        "kunnat": kunnat,
    }
    ulos.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Kirjoitettu {ulos}")


if __name__ == "__main__":
    main()
