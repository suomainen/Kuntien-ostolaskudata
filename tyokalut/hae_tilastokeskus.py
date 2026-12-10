"""Kuntien tilinpäätöstiedot 2015–2020 Tilastokeskuksen PxWeb-rajapinnasta.

Tietokanta: "Kuntien ja kuntayhtymien raportoimat taloustiedot" (Kuntien_talous_ja_toiminta),
kansio "1. Kuntien raportoimat taloustiedot 2015-2020" (Kunnat). Tiedot ovat peruskunnan
(kunta liikelaitoksineen, ei konserni) ulkoisesta tilinpäätöksestä. Vuodesta 2021 alkaen
vastaavat tiedot julkaisee Valtiokonttori (Kuntatalouden tietopalvelu), ei tämä tietokanta.

Lisenssi: Tilastokeskus, CC BY 4.0 (merkitse lähteeksi "Lähde: Tilastokeskus").

Käyttö:
    from hae_tk import hae_tilastokeskus
    d = hae_tilastokeskus({"paimio": "Paimio", "lieto": "423"}, range(2015, 2021))
    python3 hae_tk.py [tulos.json]   # kirjoittaa Paimio/Lieto/Kaarina 2015–2020 (oletus tk.json)

Vain standardikirjasto.
"""
import datetime
import json
import sys
import time
import urllib.error
import urllib.request

API = "https://pxdata.stat.fi/PxWeb/api/v1/fi/Kuntien_talous_ja_toiminta/Kunnat/"
UI = "https://pxdata.stat.fi/PxWeb/pxweb/fi/Kuntien_talous_ja_toiminta/"

# Taulukkotiedoston numeroetuliite vuoden mukaan (006 = 2020 ... 011 = 2015).
ETULIITE = {2020: "006", 2019: "007", 2018: "008", 2017: "009", 2016: "010", 2015: "011"}

# Taulukot: (kansio, taulukkonumero). Tiedosto = f"{ETULIITE[v]}_kta_{nro}_{v}.px"
T_TILINPAATOS = ("1._Ulkoiset_tilinpaatoslaskelmat", "11")  # tuloslaskelma, rahoituslaskelma, tase; 1 000 €
T_INVESTOINNIT = ("5._Investoinnit_tehtavittain", "15")      # tavaratyypit x tehtävät; 1 000 €
T_TUNNUSLUVUT = ("9._Tunnusluvut", "19")                     # tunnusluvut; yksikkö koodin mukaan

# Taulukko 11, muuttuja "Tilinpäätöserä" (arvot 1 000 €, kaikki positiivisina):
TP_KOODIT = {
    "investointimenot": "investointimenot",                 # Rahoituslaskelma: Investointimenot
    "rahoitusosuudet": "rahoitusosuus_investointimenot",    # Rahoitusosuudet investointimenoihin
    "luovutustulot": "luovutustulot",                       # Pysyvien vastaavien hyödykkeiden luovutustulot
    "vuosikate": "vuosikate",                               # Tuloslaskelma: Vuosikate +/-
    "poistot": "poistot_arvonalentumiset",                  # Poistot ja arvonalentumiset
}

# Taulukko 19, muuttuja "Tunnusluku":
TL_KOODIT = {
    "lainakanta": "lainakanta_eur",        # Lainakanta 31.12., 1 000 € (peruskunta)
    "tulorahoitus_pros": "inv_tulorah",    # Investointien tulorahoitus, % (kokonaisluku)
}

# Taulukko 15, muuttujat "Tavaratyypit" ja "Tehtävä" (1 000 €).
# Omaisuuslajit = tavaratyypit tehtävällä 700 "Investoinnit yhteensä".
OMAISUUSLAJIT = {
    "maa": ["im_maa_vesialueet_hankinta", "im_maa_vesialu_parannusinv"],
    "rakennukset": ["im_asuinrakenn_hankinta", "im_asuinrakenn_korjausinv",
                    "im_muut_rakenn_hankinta", "im_muut_rakenn_korjausinv"],
    "kiinteat": ["im_kiinteat_rakenteet_laitt"],
    "koneet": ["im_tietokonelaitteet", "im_viestintalaitteet", "im_kuljetusvalineet",
               "im_muut_koneet_ja_kalusto"],
    "aineettomat": ["im_tietokoneohjelmistot", "im_muut_aineettomat_hyodykk"],
    "osakkeet": ["im_osakkeet_ja_osuudet"],
    "muut": ["im_muut_aineelliset_hyodykk"],
}
IM_YHTEENSA = "im_yhteensa"  # tehtäväluokat = tämä tavaratyyppi kullakin tehtävällä
# Summa- ja muistiorivit, jotka jätetään pois tehtäväluokista (ei kaksoislaskentaa):
TEHTAVA_POIS = {"299", "399", "700", "710"}  # sote yht., opetus+kulttuuri yht., kaikki yht., myyntivoitot
TEHTAVA_YHT = "700"

VIIVE = 0.4  # s pyyntöjen välissä (PxWebin rajoitus n. 30 pyyntöä / 10 s)


def _url(taulu, vuosi):
    kansio, nro = taulu
    return f"{API}{kansio}/{ETULIITE[vuosi]}_kta_{nro}_{vuosi}.px"


def _http(url, kysely=None):
    data = None if kysely is None else json.dumps(kysely).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    for yritys in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                tulos = json.loads(r.read().decode("utf-8"))
            time.sleep(VIIVE)
            return tulos
        except urllib.error.HTTPError as e:
            if e.code == 429 and yritys < 3:
                time.sleep(10)
                continue
            raise


def _hae(taulu, vuosi, alueet, rajaukset):
    """POST-kysely json-stat2-muodossa; palauttaa {(dim-koodit ilman ContentsCode/Vuosi): arvo}."""
    q = [{"code": "Alue", "selection": {"filter": "item", "values": alueet}}]
    for koodi, arvot in rajaukset.items():
        q.append({"code": koodi, "selection": {"filter": "item", "values": arvot}})
    d = _http(_url(taulu, vuosi), {"query": q, "response": {"format": "json-stat2"}})
    ids, koot = d["id"], d["size"]
    jarj = [sorted(d["dimension"][i]["category"]["index"], key=d["dimension"][i]["category"]["index"].get)
            for i in ids]
    tulos = {}
    for n, arvo in enumerate(d["value"]):
        idx, r = [], n
        for koko in reversed(koot):
            idx.append(r % koko)
            r //= koko
        idx.reverse()
        avain = tuple(jarj[k][idx[k]] for k, i in enumerate(ids) if i not in ("ContentsCode", "Vuosi"))
        tulos[avain] = arvo
    return tulos


def _alue_koodit(kunnat, vuosi):
    """Muuntaa kuntien nimet koodeiksi taulukon metatiedon perusteella."""
    meta = _http(_url(T_TILINPAATOS, vuosi))
    alue = next(v for v in meta["variables"] if v["code"] == "Alue")
    nimi2koodi = {t.lower(): c for c, t in zip(alue["values"], alue["valueTexts"])}
    koodit = {}
    for avain, k in kunnat.items():
        k = str(k)
        if k in alue["values"]:
            koodit[avain] = k
        elif k.lower() in nimi2koodi:
            koodit[avain] = nimi2koodi[k.lower()]
        else:
            raise ValueError(f"Kuntaa ei löydy taulukosta: {k}")
    return koodit


def _eur(x):
    return None if x is None else int(round(x * 1000))


def hae_tilastokeskus(kunnat, vuodet):
    """kunnat: {avain: kunnan nimi tai Tilastokeskuksen kuntakoodi}, vuodet: iteroitava (2015–2020).
    Palauttaa {avain: {"vuosi": {...}}} euroina; puuttuvat None."""
    vuodet = [int(v) for v in vuodet]
    tulos = {a: {} for a in kunnat}
    for vuosi in vuodet:
        if vuosi not in ETULIITE:
            raise ValueError(f"Vuosi {vuosi} ei ole tässä tietokannassa (2015–2020)")
        koodit = _alue_koodit(kunnat, vuosi)
        alueet = sorted(set(koodit.values()))
        tp = _hae(T_TILINPAATOS, vuosi, alueet, {"Tilinpäätöserä": list(TP_KOODIT.values())})
        tl = _hae(T_TUNNUSLUVUT, vuosi, alueet, {"Tunnusluku": list(TL_KOODIT.values())})
        tavarat = [c for lista in OMAISUUSLAJIT.values() for c in lista] + [IM_YHTEENSA]
        inv = _hae(T_INVESTOINNIT, vuosi, alueet, {"Tavaratyypit": tavarat})
        for avain, ak in koodit.items():
            r = {k: _eur(tp.get((ak, c))) for k, c in TP_KOODIT.items()}
            osat = [r["investointimenot"], r["rahoitusosuudet"], r["luovutustulot"]]
            r["nettoinvestoinnit"] = None if None in osat else osat[0] - osat[1] - osat[2]
            r["lainakanta"] = _eur(tl.get((ak, TL_KOODIT["lainakanta"])))
            r["asukkaat"] = None  # asukaslukua ei ole näissä taulukoissa
            r["tulorahoitus_pros"] = tl.get((ak, TL_KOODIT["tulorahoitus_pros"]))
            om = {}
            for laji, lista in OMAISUUSLAJIT.items():
                arvot = [inv.get((ak, c, TEHTAVA_YHT)) for c in lista]
                om[laji] = None if all(a is None for a in arvot) else _eur(sum(a or 0 for a in arvot))
            r["omaisuuslajit"] = om
            tehtavat = {}
            for (a, tav, teht), arvo in inv.items():
                if a == ak and tav == IM_YHTEENSA and teht not in TEHTAVA_POIS and arvo:
                    tehtavat[teht] = arvo
            r["tehtavaluokat"] = {_TEHTAVANIMET.get(t, t): _eur(v) for t, v in sorted(tehtavat.items())}
            tulos[avain][str(vuosi)] = {k: r[k] for k in (
                "investointimenot", "rahoitusosuudet", "luovutustulot", "nettoinvestoinnit", "vuosikate",
                "poistot", "lainakanta", "asukkaat", "tulorahoitus_pros", "omaisuuslajit", "tehtavaluokat")}
    return tulos


# Tehtäväluokkien nimet (taulukko 15, sama luokitus kaikkina vuosina 2015–2020).
_TEHTAVANIMET = {
    "110": "Yleishallinto", "210": "Lasten ja perheiden palvelut", "222": "Ikääntyneiden palvelut",
    "229": "Vammaisten palvelut", "231": "Kotihoito", "238": "Työllistymistä tukevat palvelut",
    "245": "Päihdehuollon erityispalvelut", "250": "Perusterveydenhuolto", "260": "Erikoissairaanhoito",
    "270": "Ympäristöterveydenhuolto", "290": "Muu sosiaali- ja terveystoiminta", "302": "Varhaiskasvatus",
    "304": "Esiopetus", "305": "Perusopetus", "310": "Lukiokoulutus", "315": "Ammatillinen koulutus",
    "325": "Kansalaisopistojen vapaa sivistystyö", "335": "Taiteen perusopetus", "345": "Muu opetustoiminta",
    "350": "Kirjastotoiminta", "355": "Liikunta ja ulkoilu", "360": "Nuorisotoiminta",
    "370": "Museo- ja näyttelytoiminta", "375": "Teatteri-, tanssi- ja sirkustoiminta",
    "385": "Musiikkitoiminta", "390": "Muu kulttuuritoiminta", "410": "Yhdyskuntasuunnittelu",
    "420": "Rakennusvalvonta", "440": "Ympäristön huolto", "460": "Liikenneväylät",
    "470": "Puistot ja yleiset alueet", "480": "Palo- ja pelastustoiminta", "520": "Lomituspalvelut",
    "535": "Tila- ja vuokrauspalvelut", "550": "Tukipalvelut", "555": "Elinkeinoelämän edistäminen",
    "610": "Vesihuolto", "620": "Energiahuolto", "625": "Jätehuolto", "630": "Joukkoliikenne",
    "640": "Satamatoiminta", "660": "Maa- ja metsätilat", "690": "Muu toiminta",
}

LAHDE = {
    "nimi": "Tilastokeskus, Kuntien ja kuntayhtymien raportoimat taloustiedot: "
            "1. Kuntien raportoimat taloustiedot 2015-2020",
    "url": UI,
    "lisenssi": "CC BY 4.0 (Lähde: Tilastokeskus)",
}

TAULUKOT = {
    "investointimenot": "kta_11 (Ulkoiset tilinpäätöslaskelmat) / Tilinpäätöserä=investointimenot",
    "rahoitusosuudet": "kta_11 / Tilinpäätöserä=rahoitusosuus_investointimenot",
    "luovutustulot": "kta_11 / Tilinpäätöserä=luovutustulot",
    "nettoinvestoinnit": "laskettu: investointimenot - rahoitusosuudet - luovutustulot",
    "vuosikate": "kta_11 / Tilinpäätöserä=vuosikate",
    "poistot": "kta_11 / Tilinpäätöserä=poistot_arvonalentumiset",
    "lainakanta": "kta_19 (Tunnusluvut) / Tunnusluku=lainakanta_eur",
    "asukkaat": "ei saatavilla näistä taulukoista (null)",
    "tulorahoitus_pros": "kta_19 / Tunnusluku=inv_tulorah (pyöristetty kokonaisluvuksi)",
    "omaisuuslajit": "kta_15 (Investoinnit tehtävittäin) / Tehtävä=700, Tavaratyypit: "
                     + "; ".join(f"{k}=" + "+".join(v) for k, v in OMAISUUSLAJIT.items()),
    "tehtavaluokat": "kta_15 / Tavaratyypit=im_yhteensa, Tehtävä=kukin tehtäväluokka "
                     "(vain nollasta poikkeavat; summarivit 299, 399, 700 ja 710 pois)",
    "yksikko": "euroa (taulukot 1 000 €, kerrottu 1000:lla); tulorahoitus_pros prosentteina",
    "taulukkotiedostot": API + "<kansio>/<006..011>_kta_<nro>_<vuosi>.px (006=2020 … 011=2015)",
}

if __name__ == "__main__":
    ulos = sys.argv[1] if len(sys.argv) > 1 else "tk.json"
    kunnat = hae_tilastokeskus({"paimio": "Paimio", "lieto": "Lieto", "kaarina": "Kaarina"}, range(2015, 2021))
    d = {"lahde": dict(LAHDE, haettu=datetime.date.today().isoformat()), "taulukot": TAULUKOT, "kunnat": kunnat}
    with open(ulos, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("kirjoitettu", ulos)
