#!/usr/bin/env python3
"""
Kuntien ostolaskudata – sivujen päivitys (Paimio, Lieto ja Kaarina).

Ajo:    python tyokalut/paivita.py            kaikki kunnat ja etusivu
        python tyokalut/paivita.py lieto      vain yksi kunta (etusivua ei päivitetä)
        python tyokalut/paivita.py etusivu    kokoaa vain etusivun edellisen koonnin luvuista (nopea, pohjan muokkaukseen)
        python tyokalut/paivita.py talous     hakee tilinpäätösten tunnusluvut uudelleen (talous.json), ei kokoa sivuja
Vaatii: Python 3.10+ ja requirements.txt:n kirjastot  (pip install -r requirements.txt)

Kunnat ja niiden tekstit ovat tiedostossa kunnat.json, lähdetiedostojen osoitteet tiedostossa lahteet.json.

Vaiheet kunnittain:
 1. Etsii kunnan lähdesivulta uudet vuodet ja lataa puuttuvat tiedostot kansioon lahdedata
 2. Lukee vuodet ja yhtenäistää sarakkeet
 3. Arvioi puuttuvat toimielimet ja tulosalueet palveluluokasta ja ajaa takautuvan testin
 4. Rikastaa toimittajat PRH:n YTJ-rajapinnasta (yhteinen välimuisti prh_valimuisti.json)
 5. Hakee kunta–maakunta-luokituksen Tilastokeskukselta
 6. Kokoaa kunnan sivun (data, kuntakartta, fontti ja kuva upotettuina): Paimio repon juureen, muut omaan kansioonsa
Lopuksi kootaan etusivu index.html (esittely, vertailu, ohje) kuntien yhteenlasketuista luvuista.
"""
import base64
import concurrent.futures as cf
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import talous

VERSIO = '3.12.0'                        # sivun versio; nosta samalla kun lisäät kohdan tiedostoon CHANGELOG.md

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # repon juuri: index.html ja README.md
# Lähdedata: repon juuressa (ei GitHubiin, ks. .gitignore) tai projektikansiossa sen vieressä
LAHDE = next((p for p in (ROOT / 'lahdedata', ROOT.parent / 'lahdedata') if p.exists()), ROOT / 'lahdedata')

SIVUSTO = 'https://suomainen.github.io/Kuntien-ostolaskudata/'
PRH_API = 'https://avoindata.prh.fi/opendata-ytj-api/v3/companies?businessId={}'
LUOKITUS = '20250101'                   # Tilastokeskuksen kuntaluokituksen vuosi; päivitä kuntaliitosten jälkeen
LUOKITUS_API = ('https://data.stat.fi/api/classifications/v2/correspondenceTables/'
                'kunta_1_{v}%23maakunta_1_{v}/maps?content=data&meta=max&lang=fi&format=json')
VAKILUKU_API = 'https://pxdata.stat.fi/PxWeb/api/v1/fi/StatFin/vaerak/11ra.px'     # Tilastokeskus: väestö 31.12. alueittain
PALVELULUOKAT_API = ('https://koodistot.suomi.fi/codelist-api/api/v1/coderegistries/sbr-fi-code-lists/'
                     'codeschemes/PA-2024-2/codes/?format=json&pageSize=500')
UA = {'User-Agent': 'kuntien-ostolaskudata-paivitys'}
KUNNAT = json.loads((HERE / 'kunnat.json').read_text(encoding='utf-8'))      # kuntien asetukset ja tekstit

INV_TOIMITTAJAT = 40                    # investointien suurimmat toimittajat sivulle (ostolaskujen I-alkuiset palveluluokat)
RAHOITUSTILI = r'2\d{3}'                # taseen vastattavaa (lainat, oma pääoma): rahoitusta, ei ostoja
ARVIO_KYNNYS = 0.8                      # arvio hyväksytään, jos vähintään tämä osuus euroista on samassa luokassa
ARVIO_OPETUSVUODET = 2                  # kuinka monesta edellisestä vuodesta vastaavuudet opitaan
ARVIO_AVAIMET = (['palveluluokka', 'tili', 'ytunnus'], ['palveluluokka', 'tili'], ['palveluluokka'])
PRH_VANHENEE_PV = 365                   # löytyneen yrityksen tiedot haetaan uudelleen tämän jälkeen
PRH_TYHJA_VANHENEE_PV = 90              # "ei löytynyt" yritetään uudelleen tämän jälkeen
PRH_HAETTU_OLETUS = '2026-09-23'        # välimuistin vanhat rivit, joilta hakupäivä puuttuu

# Sarakkeiden nimet eri vuosien tiedostoissa → yhtenäinen nimi. Avain: pienet kirjaimet, ei välejä, viivoja eikä pisteitä.
SARAKKEET = {
    'tapahtumanumero': 'tosite', 'tositenumero': 'tosite',
    'tapahtpvm': 'pvm', 'tositepvä': 'pvm',
    'tilinro': 'tili', 'tilinumero': 'tili', 'tilinnimi': 'tilinimi',
    'ytunnus': 'ytunnus',
    'toimittaja': 'toimittaja', 'toimittajannimi': 'toimittaja',
    'summa': 'summa', 'summa(alv0%)': 'summa',
    'toimielin': 'toimielin', 'tulosalue': 'tulosalue',
    'toimittajanmaakoodi': 'maa', 'palveluluokka': 'palveluluokka',
    # Kaarina
    'tili': 'tili', 'tili(t)': 'tilinimi', 'reskontranro(t)': 'toimittaja', 'toimielin(t)': 'toimielin',
    'vastuualue': 'tulosalue', 'laskunsummailmanalv': 'summa', 'tositepäivämäärä': 'pvm', 'toiminto': 'palveluluokka',
    # Lieto (toimielintä ei ole; kustannuspaikka on tulosalueen paikalla)
    'toimittajanytunnus': 'ytunnus', 'laskunsummailmanalvia': 'summa', 'kirjauspäivä': 'pvm', 'tilinnumero': 'tili',
    'kustannuspaikannimi': 'tulosalue',
}
PAKOLLISET = ('toimittaja', 'ytunnus', 'summa', 'pvm', 'tili')
VALINNAISET = ('toimielin', 'tulosalue', 'maa', 'palveluluokka', 'tilinimi', 'tosite')
TOIMIELIN_NIMET = {
    'Tekninen ltk': 'Tekninen lautakunta', 'Koulutusltk': 'Koulutuslautakunta',
    'Keskusvaaliltk': 'Keskusvaalilautakunta', 'Tarkastusltk': 'Tarkastuslautakunta',
    'Sosiaali- ja terveysltk': 'Sosiaali- ja terveyslautakunta',
    'Sivistys- ja vapaa-aikaltk': 'Sivistys- ja vapaa-aikalautakunta',
}

# Toimittajat, joita ei ole PRH:n avoimessa rajapinnassa (kunnat, kuntayhtymät, yhdistykset, säätiöt):
# kotikunta päätellään nimen genetiivistä tai asetetaan käsin, tyyppi päätellään nimestä.
KUNTA_GENETIIVI = {
    'turun': 'Turku', 'liedon': 'Lieto', 'kaarinan': 'Kaarina', 'salon': 'Salo', 'paraisten': 'Parainen',
    'raision': 'Raisio', 'marttilan': 'Marttila', 'helsingin': 'Helsinki', 'naantalin': 'Naantali',
    'tampereen': 'Tampere', 'sauvon': 'Sauvo', 'ulvilan': 'Ulvila', 'pöytyän': 'Pöytyä', 'loimaan': 'Loimaa',
    'kuopion': 'Kuopio', 'hyvinkään': 'Hyvinkää', 'forssan': 'Forssa', 'mynämäen': 'Mynämäki',
    'fossan': 'Forssa',                 # kirjoitusvirhe kaupungin aineistossa ("Fossan kaupunki")
    'mikkelin': 'Mikkeli', 'hangon': 'Hanko', 'lahden': 'Lahti', 'ylöjärven': 'Ylöjärvi',
    'äänekosken': 'Äänekoski', 'jyväskylän': 'Jyväskylä', 'maskun': 'Masku', 'ruskon': 'Rusko',
    'sastamalan': 'Sastamala', 'joensuun': 'Joensuu', 'tyrnävän': 'Tyrnävä', 'heinäveden': 'Heinävesi',
    'nousiaisten': 'Nousiainen', 'uudenkaupungin': 'Uusikaupunki', 'lohjan': 'Lohja',
    'hämeenlinnan': 'Hämeenlinna', 'kemiönsaaren': 'Kemiönsaari', 'laitilan': 'Laitila',
    'rovaniemen': 'Rovaniemi', 'someron': 'Somero', 'raaseporin': 'Raasepori', 'ikaalisten': 'Ikaalinen',
    'parkanon': 'Parkano', 'euran': 'Eura', 'paimion': 'Paimio', 'kouvolan': 'Kouvola', 'espoon': 'Espoo',
    'vantaan': 'Vantaa', 'oulun': 'Oulu', 'porin': 'Pori',
}
KUNTA_KASIN = {
    '0828255-9': 'Turku', '0204213-2': 'Paimio', '0136167-6': 'Paimio', '0922305-9': 'Turku',
    '3221065-1': 'Turku', '0823246-3': 'Paimio', '1095237-1': 'Turku', '0246246-0': 'Helsinki',
    '0926151-4': 'Helsinki', '3222663-7': 'Helsinki',
}
RE_KUNTANIMI = r'kaupunki|kunta\b|seurakunta'
RE_JULKINEN = (r'kaupunki|kunta\b|kuntayhtymä|valtio|hyvinvointialue|seurakunta|virasto|poliisilaitos|'
               r'hätäkeskuslaitos|kansaneläkelaitos|työterveyslaitos|ulosottolaitos|yliopisto|ely-keskus|'
               r'valtiokonttori|varsinais-suomen liitto|valteri|kuntatyönantajat|hallinto-oikeus|taideyliopisto')
RE_JARJESTO = r'\bry\b|r\.y\.|yhdistys|liitto|säätiö|\bsr\b|seura\b|keskusjärjestö|perikunta|tiekunta|osakaskunta'
RE_YRITYS = r'\btmi\b|t:mi|toiminimi|\boy\b|\bab\b|\bky\b|gmbh|ltd|inc\b'
MUOTO_JULKINEN = {'Kunta', 'Kuntayhtymä', 'Valtion liikelaitos', 'Hyvinvointialue', 'Seurakunta',
                  'Valtio ja sen laitokset', 'Ev.lut.kirkko'}
MUOTO_JARJESTO = {'Aatteellinen yhdistys', 'Säätiö', 'Taloudellinen yhdistys', 'Uskonnollinen yhdyskunta',
                  'Muu yhdistys'}
EI_TIEDOSSA = 'Ei tiedossa'


def hae(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def lue_json(polku, oletus=None):
    return json.loads(polku.read_text(encoding='utf-8')) if polku.exists() else oletus


def kirjoita_json(polku, data, **kw):
    """Kirjoittaa väliaikaistiedoston kautta, jottei keskeytys jätä puolikasta tiedostoa."""
    tmp = polku.with_suffix(polku.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, **kw), encoding='utf-8', newline='\n')
    tmp.replace(polku)


# ---------- 1. lähteet ----------
def etsi_uudet_lahteet(lahteet, html=None, kunta='paimio'):
    """Lisää lahteet-sanakirjaan kunnan lähdesivulta löytyvät vuodet, joita siinä ei vielä ole. Palauttaa lisätyt vuodet."""
    k = KUNNAT[kunta]
    if html is None:
        html = hae(k['lahdesivu']).decode('utf-8', 'replace')
    uudet = []
    for url, vuosi in re.findall(k['hakukuvio'], html, re.I):
        if int(vuosi) not in lahteet and int(vuosi) >= 2020:
            lahteet[int(vuosi)] = url if url.startswith('http') else k.get('osoitealku', '') + url
            uudet.append(int(vuosi))
    return sorted(uudet)


def lahdetiedosto(kunta, vuosi):
    """Paimion tiedostot ovat kansion lahdedata juuressa (vanha sijainti), muiden kuntien omassa alikansiossaan."""
    kansio = LAHDE if kunta == 'paimio' and not (LAHDE / kunta).exists() else LAHDE / kunta
    return kansio / f'ostolaskut_{vuosi}.{KUNNAT[kunta]["tiedostopaate"]}'


def lataa_lahteet(kunta='paimio'):
    polku = HERE / 'lahteet.json'
    kaikki = lue_json(polku)
    lahteet = {int(k): v for k, v in kaikki.get(kunta, {}).items()}
    try:
        uudet = etsi_uudet_lahteet(lahteet, kunta=kunta)
        if uudet:
            print(f'{kunta}: uusia vuosia lähdesivulla: {uudet} – lisätty tiedostoon lahteet.json')
            kaikki[kunta] = {str(k): lahteet[k] for k in sorted(lahteet)}
            kirjoita_json(polku, kaikki, indent=2)
    except Exception as e:                                  # verkko poikki tms.: jatketaan tunnetuilla vuosilla
        print(f'{kunta}: uusien vuosien tarkistus ei onnistunut ({e}); jatketaan tiedoston lahteet.json vuosilla')
    for vuosi, url in sorted(lahteet.items()):
        f = lahdetiedosto(kunta, vuosi)
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            print(f'{kunta}: ladataan {vuosi}')
            f.write_bytes(hae(url))
    return lahteet


# ---------- 2. luku ja yhtenäistys ----------
def normalisoi(nimi):
    return re.sub(r'[\s\-\.]', '', str(nimi)).lower()


def luvuksi(sarja):
    """Luku voi olla tekstinä muodossa '6 312,00' (CSV) tai valmiiksi lukuna (Excel)."""
    siisti = lambda v: v.replace('\xa0', '').replace(' ', '').replace(',', '.') if isinstance(v, str) else v
    return pd.to_numeric(sarja.map(siisti), errors='coerce')


def paivaksi(sarja):
    """Päivämäärä voi olla Excelin päivämäärä, teksti 'p.k.vvvv' tai Excelin järjestysnumero tekstinä ('44970')."""
    def yksi(v):
        if isinstance(v, str):
            v = v.strip()
            if re.fullmatch(r'\d{5}', v):
                return pd.Timestamp('1899-12-30') + pd.Timedelta(days=int(v))
            m = re.fullmatch(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', v)
            if m:
                return pd.Timestamp(int(m[3]), int(m[2]), int(m[1]))
        return v
    return pd.to_datetime(sarja.map(yksi), errors='coerce')


def lue_csv(polku):
    """CSV raakataulukoksi. Koodaus vaihtelee vuosittain (cp1252 tai cp850): valitaan se, jolla ääkköset tulevat oikein."""
    tavut = polku.read_bytes()
    paras = None
    for koodaus in ('utf-8-sig', 'cp1252', 'cp850'):
        try:
            teksti = tavut.decode(koodaus)
        except UnicodeDecodeError:
            continue
        pisteet = sum(teksti.count(c) for c in 'äöÄÖ')
        if paras is None or pisteet > paras[0]:
            paras = (pisteet, teksti)
    return pd.read_csv(io.StringIO(paras[1]), sep=';', header=None, dtype=str)


def yhtenaista(raaka, vuosi):
    """Raakataulukko ilman otsikkoriviä → yhtenäiset sarakkeet. Otsikkorivi tunnistetaan Summa-sarakkeesta."""
    otsikko = next((i for i, rivi in enumerate(raaka.itertuples(index=False))
                    if any(SARAKKEET.get(normalisoi(v)) == 'summa' for v in rivi)), None)
    if otsikko is None:
        sys.exit(f'Vuosi {vuosi}: otsikkoriviä ei löytynyt (Summa-sarake puuttuu).')
    df = raaka.iloc[otsikko + 1:].copy()
    df.columns = [SARAKKEET.get(normalisoi(c), f'_{i}') for i, c in enumerate(raaka.iloc[otsikko])]
    df = df[[c for c in dict.fromkeys(SARAKKEET.values()) if c in df.columns]]
    puuttuu = [c for c in PAKOLLISET if c not in df.columns]
    if puuttuu:
        sys.exit(f'Vuosi {vuosi}: sarakkeita ei tunnistettu: {puuttuu}. Lisää nimet SARAKKEET-sanakirjaan.')
    for c in VALINNAISET:
        if c not in df.columns:
            df[c] = None
    df['summa'] = luvuksi(df.summa)
    df = df[df.summa.notna()].copy()
    df['vuosi'] = vuosi
    df['pvm'] = paivaksi(df.pvm)
    for c in ('ytunnus', 'toimittaja', 'tilinimi', 'toimielin', 'tulosalue', 'palveluluokka', 'maa'):
        df[c] = df[c].astype(str).str.strip().replace({'nan': None, 'None': None, '': None})
    df['palveluluokka'] = df.palveluluokka.str.replace(r'\.0$', '', regex=True)
    df['tili'] = df.tili.astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    df = df[~((df.tili.isna() | df.tili.isin(['nan', 'None', ''])) & df.toimittaja.isna())].copy()     # tiedoston lopun yhteensä-rivi
    df['toimielin'] = df.toimielin.replace(TOIMIELIN_NIMET)
    return df.reset_index(drop=True)


def lue_vuodet(vuodet, kunta='paimio'):
    osat = []
    for vuosi in vuodet:
        f = lahdetiedosto(kunta, vuosi)
        raaka = lue_csv(f) if f.suffix == '.csv' else pd.read_excel(f, header=None, engine='openpyxl')
        df = yhtenaista(raaka, vuosi)
        rahoitus = df.tili.str.fullmatch(RAHOITUSTILI, na=False)
        if rahoitus.any():                                  # esim. Kaarina 2025: lainojen lyhennykset eivät ole ostoja
            print(f'{kunta} {vuosi}: ohitetaan {rahoitus.sum()} rahoitustapahtumaa (tilit 2xxx, {df.summa[rahoitus].sum():,.0f} €)')
            df = df[~rahoitus].copy()
        if KUNNAT[kunta].get('anonyymit'):                  # kunnan anonymisoimat toiminimet yhdeksi toimittajaksi
            df.loc[df.toimittaja.str.fullmatch(r'["*]?Toiminimi["*]?', na=False), 'toimittaja'] = KUNNAT[kunta]['anonyymit']
        print(f'{kunta} {vuosi}: {len(df)} riviä, {df.summa.sum():,.2f} €')
        osat.append(df)
    return pd.concat(osat, ignore_index=True)


# ---------- 3. puuttuvien toimielinten ja tulosalueiden arviointi ----------
def ennusta(opetus, kohde, sarake):
    """Arvioi sarakkeen (toimielin/tulosalue) kohderiveille opetusrivien perusteella.

    Tarkin täsmäävä avain voittaa: (palveluluokka, tili, Y-tunnus) → (palveluluokka, tili) → palveluluokka.
    Avaimelle annetaan arvio vain, jos vähintään ARVIO_KYNNYS sen euroista kuuluu samaan luokkaan.
    Palauttaa sarjan, jossa arvioimatta jääneet ovat NaN.
    """
    tulos = pd.Series(index=kohde.index, dtype=object)
    opetus = opetus.assign(ytunnus=opetus.ytunnus.fillna(''), eur=opetus.summa.abs())
    kohde = kohde.assign(ytunnus=kohde.ytunnus.fillna(''))
    for avaimet in ARVIO_AVAIMET:
        g = opetus.groupby(avaimet + [sarake], as_index=False).eur.sum()
        g['osuus'] = g.eur / g.groupby(avaimet).eur.transform('sum')
        paras = g.sort_values('osuus').groupby(avaimet).tail(1)
        paras = paras[paras.osuus >= ARVIO_KYNNYS][avaimet + [sarake]]
        auki = kohde[tulos.isna()]
        osuma = auki[avaimet].merge(paras, on=avaimet, how='left')[sarake]
        osuma.index = auki.index
        tulos.update(osuma.dropna())
    return tulos


def arvioi_puuttuvat(d):
    """Täyttää puuttuvat toimielimet ja tulosalueet. Lisää sarakkeen arvio (1 = vähintään toinen arvioitu)."""
    d['arvio'] = 0
    yhteenveto = {}
    for sarake in ('toimielin', 'tulosalue'):
        tiedossa = d[d[sarake].notna() & d.palveluluokka.notna()]      # vain kaupungin oma tieto kelpaa opetukseen
        puuttuu = d[d[sarake].isna() & d.palveluluokka.notna()]
        for vuosi in sorted(puuttuu.vuosi.unique()):
            # vain edelliset vuodet, jotta organisaatiomuutokset (esim. sote-siirto 2023) eivät vääristä
            vuodet = sorted(tiedossa[tiedossa.vuosi < vuosi].vuosi.unique())[-ARVIO_OPETUSVUODET:]
            if not vuodet:
                continue
            kohde = puuttuu[puuttuu.vuosi == vuosi]
            arvio = ennusta(tiedossa[tiedossa.vuosi.isin(vuodet)], kohde, sarake).dropna()
            d.loc[arvio.index, sarake] = arvio
            d.loc[arvio.index, 'arvio'] = 1
            kattavuus = kohde.loc[arvio.index, 'summa'].abs().sum() / kohde.summa.abs().sum()
            yhteenveto.setdefault(sarake, {})[int(vuosi)] = {
                'opetusvuodet': [int(v) for v in vuodet], 'kattavuus': round(float(kattavuus), 4)}
            print(f'Arvioitu {sarake} {vuosi}: {len(arvio)}/{len(kohde)} riviä, {kattavuus:.0%} euroista '
                  f'(opetus {vuodet[0]}–{vuodet[-1]})')
    return yhteenveto


def takautuva_testi(d):
    """Sama menetelmä vuotta aiemmin: viimeisin vuosi, jolta oikea tieto on, arvioidaan sitä edeltävistä vuosista.

    Ajetaan alkuperäiselle datalle ennen arviointia. Palauttaa euroilla painotetun kattavuuden ja osuvuuden.
    """
    tulos = {}
    for sarake in ('toimielin', 'tulosalue'):
        tiedossa = d[d[sarake].notna() & d.palveluluokka.notna()]
        vuodet = sorted(tiedossa.vuosi.unique())
        if len(vuodet) < 2:
            continue
        testivuosi = vuodet[-1]
        opetusvuodet = vuodet[:-1][-ARVIO_OPETUSVUODET:]
        testi = tiedossa[tiedossa.vuosi == testivuosi]
        arvio = ennusta(tiedossa[tiedossa.vuosi.isin(opetusvuodet)], testi, sarake)
        eur = testi.summa.abs()
        arvioitu = arvio.notna()
        tulos[sarake] = {
            'testivuosi': int(testivuosi), 'opetusvuodet': [int(v) for v in opetusvuodet],
            'kattavuus': round(float(eur[arvioitu].sum() / eur.sum()), 4),
            'osuvuus': round(float(eur[arvioitu & (arvio == testi[sarake])].sum() / eur[arvioitu].sum()), 4),
        }
        print(f'Takautuva testi, {sarake}: vuosi {testivuosi} arvioitu vuosista {opetusvuodet[0]}–{opetusvuodet[-1]}: '
              f'osuvuus {tulos[sarake]["osuvuus"]:.1%}, kattavuus {tulos[sarake]["kattavuus"]:.1%} euroista')
    return tulos


# ---------- 4. PRH ----------
def _fi(kohde):
    return next((q['description'] for q in (kohde or {}).get('descriptions', []) if q['languageCode'] == '1'), None)


def prh_hae(ytunnus):
    """Palauttaa yrityksen tiedot, {} jos yritystä ei ole rajapinnassa, tai None jos haku epäonnistui."""
    for yritys in range(6):
        try:
            vastaus = json.loads(hae(PRH_API.format(ytunnus), 30))
            c = vastaus['companies'][0] if vastaus.get('companies') else None
            if not c:
                return {}
            osoitteet = sorted(c.get('addresses') or [], key=lambda a: a['type'])      # käyntiosoite ensin
            kunta = next((p.get('municipalityCode') for a in osoitteet for p in a.get('postOffices', [])
                          if p.get('municipalityCode')), None)
            return {'kuntakoodi': kunta, 'toimiala': _fi(c.get('mainBusinessLine')),
                    'yhtiomuoto': _fi(c['companyForms'][-1]) if c.get('companyForms') else None}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            time.sleep(2 * (yritys + 1))
        except Exception:
            time.sleep(2 * (yritys + 1))
    return None


def prh_vanhentuneet(valimuisti, ytunnukset, tanaan):
    """Y-tunnukset, joita ei ole välimuistissa tai joiden tieto on vanhentunut."""
    haettavat = []
    for yt in ytunnukset:
        rivi = valimuisti.get(yt)
        if rivi is None:
            haettavat.append(yt)
            continue
        ika = (tanaan - date.fromisoformat(rivi.get('haettu', PRH_HAETTU_OLETUS))).days
        tyhja = not any(v for k, v in rivi.items() if k != 'haettu')
        if ika > (PRH_TYHJA_VANHENEE_PV if tyhja else PRH_VANHENEE_PV):
            haettavat.append(yt)
    return haettavat


def paivita_prh(d):
    polku = HERE / 'prh_valimuisti.json'
    valimuisti = lue_json(polku, {})
    for rivi in valimuisti.values():
        rivi.setdefault('haettu', PRH_HAETTU_OLETUS)
    tanaan = date.today()
    ytunnukset = sorted({y for y in d.ytunnus.dropna() if re.fullmatch(r'\d{7}-\d', y)})
    haettavat = prh_vanhentuneet(valimuisti, ytunnukset, tanaan)
    print(f'PRH: {len(ytunnukset)} Y-tunnusta, haetaan {len(haettavat)} uutta tai vanhentunutta')
    epaonnistui = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for n, (yt, tiedot) in enumerate(zip(haettavat, ex.map(prh_hae, haettavat))):
            if tiedot is None:                              # vanha tieto säilyy, yritetään seuraavalla ajolla
                epaonnistui += 1
                continue
            valimuisti[yt] = {**tiedot, 'haettu': tanaan.isoformat()}
            if n % 200 == 199:
                kirjoita_json(polku, valimuisti)
    kirjoita_json(polku, valimuisti)
    if epaonnistui:
        print(f'PRH: {epaonnistui} hakua epäonnistui, yritetään seuraavalla ajolla')
    return valimuisti


# ---------- 5. luokitukset ----------
def kuntaluokitus():
    """Palauttaa (kuntakoodi → kunnan nimi, kunnan nimi → maakunta). Tallennetaan tiedostoon kuntaluokitus.json,
    jota käytetään, jos Tilastokeskuksen luokitusrajapinta ei vastaa (esim. vanhentunut varmenne)."""
    polku = HERE / 'kuntaluokitus.json'
    try:
        parit = json.loads(hae(LUOKITUS_API.format(v=LUOKITUS)))
        nimi = lambda kohde: kohde['classificationItemNames'][0]['name']
        tulos = {'koodi_nimi': {x['sourceItem']['code']: nimi(x['sourceItem']) for x in parit},
                 'kunta_maakunta': {nimi(x['sourceItem']): nimi(x['targetItem']) for x in parit}}
        kirjoita_json(polku, tulos, indent=1, sort_keys=True)
    except Exception as e:
        tulos = lue_json(polku)
        if not tulos:
            raise
        print(f'Kuntaluokituksen haku ei onnistunut ({e}); käytetään tiedostoa kuntaluokitus.json')
    return tulos['koodi_nimi'], tulos['kunta_maakunta']


def palveluluokat():
    """Palveluluokan koodi → nimi (Valtiokonttorin koodisto). Tallennetaan tiedostoon palveluluokat.json."""
    polku = HERE / 'palveluluokat.json'
    nimet = lue_json(polku)
    if nimet is None:
        vastaus = json.loads(hae(PALVELULUOKAT_API))
        nimet = {c['codeValue']: c['prefLabel'].get('fi') for c in vastaus.get('results', vastaus)
                 if c.get('prefLabel', {}).get('fi')}
        kirjoita_json(polku, dict(sorted(nimet.items())), indent=1)
    return nimet


def palveluluokan_nimi(koodi, nimet):
    """'3051' → '3051 Perusopetus'; kaupungin oma I-alkuinen koodi → '… (I-koodi)'; tuntematon → koodi."""
    if koodi in nimet:
        return f'{koodi} {nimet[koodi]}'
    if koodi.startswith('I') and koodi[1:] in nimet:
        return f'{koodi} {nimet[koodi[1:]]} (I-koodi)'
    return koodi


# ---------- toimittajien luokittelu ----------
def paattele_kunta(ytunnus, nimi, prh, koodi_nimi):
    kunta = koodi_nimi.get((prh or {}).get('kuntakoodi'))
    if kunta:
        return kunta
    if ytunnus in KUNTA_KASIN:
        return KUNTA_KASIN[ytunnus]
    pienella = (nimi or '').lower()
    if pienella and re.search(RE_KUNTANIMI, pienella):
        return KUNTA_GENETIIVI.get(pienella.split()[0])
    return None


def paattele_tyyppi(nimi, yhtiomuoto):
    pienella = (nimi or '').lower()
    if yhtiomuoto in MUOTO_JULKINEN or (yhtiomuoto is None and re.search(RE_JULKINEN, pienella)):
        return 'Julkinen sektori'
    if yhtiomuoto in MUOTO_JARJESTO or (yhtiomuoto is None and re.search(RE_JARJESTO, pienella)):
        return 'Järjestö tai säätiö'
    if yhtiomuoto or re.search(RE_YRITYS, pienella):
        return 'Yritys'
    return EI_TIEDOSSA


def luokittele_toimittajat(d, valimuisti, koodi_nimi, kunta_maakunta):
    """Yksi rivi toimittajaa kohden. Toimittaja tunnistetaan Y-tunnuksella, sen puuttuessa nimellä."""
    d['avain'] = np.where(d.ytunnus.notna(), d.ytunnus, 'N:' + d.toimittaja.fillna('?'))
    nimet = d.sort_values('vuosi', kind='stable').groupby('avain').toimittaja.last()
    maat = d.groupby('avain').maa.first()
    eurot = d.groupby('avain').summa.sum()
    rivit = {}
    for avain, nimi in nimet.items():
        ytunnus = '' if avain.startswith('N:') else avain
        if not isinstance(nimi, str):                       # nimi puuttuu aineistosta: näytetään Y-tunnus
            nimi = ytunnus or '?'
        prh = valimuisti.get(avain) or {}
        kunta = paattele_kunta(ytunnus, nimi, prh, koodi_nimi)
        maakunta = kunta_maakunta.get(kunta)
        maa = maat.get(avain)
        if not kunta and pd.notna(maa) and maa != 'FI':     # maakoodi on aineistossa vasta vuodesta 2022
            kunta = maakunta = 'Ulkomaat'
        tyyppi = paattele_tyyppi(nimi, prh.get('yhtiomuoto'))
        toimiala = prh.get('toimiala') or (
            f'{tyyppi} (ei toimialatietoa)' if tyyppi in ('Julkinen sektori', 'Järjestö tai säätiö') else EI_TIEDOSSA)
        rivit[avain] = dict(nimi=nimi, yt=ytunnus, kunta=kunta or EI_TIEDOSSA, maakunta=maakunta or EI_TIEDOSSA,
                            toimiala=toimiala, omistus=tyyppi, yhtiomuoto=prh.get('yhtiomuoto') or EI_TIEDOSSA, eur=round(float(eurot[avain]), 2))
    return pd.DataFrame.from_dict(rivit, orient='index')


def kirjoita_tunnistamattomat(toimittajat, kunta='paimio'):
    """Lista toimittajista, joiden kunta tai tyyppi jäi tunnistamatta, suurimmasta alkaen. Tarkista uudet rivit käsin."""
    t = toimittajat[(toimittajat.kunta == EI_TIEDOSSA) | (toimittajat.omistus == EI_TIEDOSSA)]
    t = t.assign(itseis=t.eur.abs()).sort_values('itseis', ascending=False)
    tiedosto = 'tunnistamattomat.csv' if kunta == 'paimio' else f'tunnistamattomat_{kunta}.csv'
    with open(HERE / tiedosto, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['ytunnus', 'nimi', 'eurot_yhteensa', 'kunta', 'tyyppi'])
        for _, r in t.iterrows():
            w.writerow([r.yt, r.nimi, f'{r.eur:.2f}', r.kunta, r.omistus])
    osuus = t.itseis.sum() / toimittajat.eur.abs().sum()
    print(f'{kunta}: tunnistamatta {len(t)} toimittajaa ({osuus:.1%} euroista), ks. {tiedosto}')


# ---------- 6. sivun kokoaminen ----------
# Rivin sarakkeet sivun datassa; samat vakiot on tiedoston template.html alussa (const C).
RIVI = ('vuosi', 'kuukausi', 'toimittaja', 'tili', 'toimielin', 'tulosalue', 'sentit', 'tosite', 'arvio', 'palveluluokka')


def kokoa_data(d, toimittajat, vuodet, pl_nimet, testi, arviot, kunta='paimio'):
    d = d.copy()
    d['tilil'] = d.tili + ' ' + d.tilinimi.fillna('')
    d['pl'] = d.palveluluokka.map(lambda k: palveluluokan_nimi(k, pl_nimet), na_action='ignore')
    dims, indeksi = {}, {}
    for sarake, nimi in (('toimielin', 'toimielin'), ('tulosalue', 'tulosalue'), ('tilil', 'tilil'), ('pl', 'palveluluokka')):
        arvot = sorted(set(d[sarake].fillna('–')))
        dims[nimi] = arvot
        indeksi[nimi] = d[sarake].fillna('–').map({a: i for i, a in enumerate(arvot)})
    for sarake in ('kunta', 'maakunta', 'toimiala', 'omistus', 'yhtiomuoto'):
        dims[sarake] = sorted(set(toimittajat[sarake]))
    paikka = {s: {a: i for i, a in enumerate(dims[s])} for s in ('kunta', 'maakunta', 'toimiala', 'omistus', 'yhtiomuoto')}
    avaimet = list(toimittajat.index)
    sup = [[t.nimi, t.yt, paikka['kunta'][t.kunta], paikka['maakunta'][t.maakunta],
            paikka['toimiala'][t.toimiala], paikka['omistus'][t.omistus], paikka['yhtiomuoto'][t.yhtiomuoto]] for t in toimittajat.itertuples()]
    rivit = np.column_stack([
        d.vuosi - vuodet[0],
        (d.pvm.dt.year * 100 + d.pvm.dt.month).fillna(0).astype(int),
        d.avain.map({a: i for i, a in enumerate(avaimet)}),
        indeksi['tilil'], indeksi['toimielin'], indeksi['tulosalue'],
        (d.summa * 100).round().astype('int64'),
        pd.to_numeric(d.tosite, errors='coerce').fillna(0).astype('int64'),
        d.arvio, indeksi['palveluluokka'],
    ]).tolist()
    assert len(rivit[0]) == len(RIVI)
    tanaan = date.today()
    k = KUNNAT[kunta]
    return dict(years=vuodet, dims=dims, sup=sup, rows=rivit, backtest=testi, arviot=arviot, talous=talousdata(kunta, d),
                kunta=dict(avain=kunta, koti=k['koti'], nimet=k.get('nimet', {}), kuvaus=k['kuvaus']),
                kynnys=ARVIO_KYNNYS, built=f'{tanaan.day}.{tanaan.month}.{tanaan.year}')


KUVAKKEET = json.loads((HERE / 'kuvakkeet.json').read_text(encoding='utf-8'))      # Fluent Emoji Flat (Microsoft, MIT)
NAKYMAT = (('ohje', 'tabO', 'Ohje', 'open-book'), ('yhteenveto', 'tabY', 'Yhteenveto', 'bar-chart'),
           ('kehitys', 'tabK', 'Kehitys', 'chart-increasing'), ('toimittaja', 'tabT', 'Toimittaja', 'handshake'),
           ('investoinnit', 'tabI', 'Investoinnit', 'building-construction'))


def talousdata(kunta, d=None):
    """Kunnan tilinpäätösluvut (talous.json), investointihankkeet ja asukasluvut sivulle. Jos ostolaskuissa on
    investointien palveluluokat (I-alkuiset, Kaarina), mukaan tulee myös niiden summa vuosittain vertailuun."""
    tal = talous.lue_talous()
    if not tal or kunta not in tal['kunnat']:
        return None
    vuodet = [int(v) for v in tal['kunnat'][kunta]]
    kaikki = list(range(vuodet[0], vuodet[-1] + 1))
    t = talous.kunnan_talous(tal, kunta, dict(zip(kaikki, vakiluvut(kaikki)[kunta])))
    t['hankkeet'] = talous.lue_hankkeet(kunta)
    t['yhteenveto'] = talous.hankeyhteenveto(t['hankkeet'])
    t['lahteet'] = tal['lahteet']
    if d is not None:
        i = d[d.palveluluokka.str.startswith('I', na=False)]
        inv = i.groupby('vuosi').summa.sum()
        if inv.sum() > 0:
            luokiteltu = d[d.palveluluokka.notna()].groupby('vuosi').size()
            vv = [int(v) for v in sorted(d.vuosi.unique())]
            t['ostot'] = {v: (round(float(inv.get(v, 0))) if luokiteltu.get(v, 0) else None) for v in vv}
            # Investointien suurimmat toimittajat: [nimi, Y-tunnus tai None, yhteensä, euroa vuosittain]
            avain = i.ytunnus.fillna('N:' + i.toimittaja.fillna('?'))
            nimet = i.assign(a=avain).sort_values('vuosi', kind='stable').groupby('a').toimittaja.last()
            taulu = i.assign(a=avain).pivot_table(index='a', columns='vuosi', values='summa', aggfunc='sum').reindex(columns=vv).fillna(0)
            taulu = taulu.loc[taulu.sum(axis=1).sort_values(ascending=False).index[:INV_TOIMITTAJAT]]
            t['ostot_toimittajat'] = [[nimet[a], None if a.startswith('N:') else a, round(float(r.sum())), [round(float(e)) for e in r]]
                                      for a, r in taulu.iterrows()]
    return t


def kuvake(nimi):
    """Koristekuvake SVG:nä. Merkitys on aina myös tekstinä vieressä."""
    return KUVAKKEET[nimi].replace('<svg ', '<svg class="kuvake" aria-hidden="true" focusable="false" ', 1)


def kuvakkeet_paikalleen(sivu):
    """Pohjan merkinnät __K:nimi__ kuvakkeiksi ja /*__KUVAKKEET__*/ JavaScript-taulukoksi."""
    sivu = re.sub(r'__K:([a-z-]+)__', lambda m: kuvake(m.group(1)), sivu)
    js = (f'/* {KUVAKKEET["_lisenssi"]} */\nconst KUVAKKEET=' + json.dumps({n: v for n, v in KUVAKKEET.items() if not n.startswith('_')}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'
          "const kuvake=(nimi,koko=22)=>KUVAKKEET[nimi].replace('<svg ',`<svg class=\"kuvake\" width=\"${koko}\" height=\"${koko}\" aria-hidden=\"true\" focusable=\"false\" `);")
    return sivu.replace('/*__KUVAKKEET__*/', js)


def kunnan_nakymat(k, ylos, luokka='pl ala'):
    return ''.join(f'<a class="{luokka}" href="{ylos}{k["polku"]}index.html#nakyma={n}">{kuvake(ik)}<span data-t="{avain}">{nimi}</span></a>' for n, avain, nimi, ik in NAKYMAT)


def navipuu(kunta):
    """Kunnan sivun sivuvalikko: etusivu ja sen työkalut, sitten kunnat haitareina. Palauttaa osat ennen ja jälkeen nykyisen kunnan näkymien.
    Osoitteet ovat suhteellisia, joten sivut toimivat myös tiedostoina."""
    alku = (f'<a class="pl" href="../index.html">{kuvake("house")}<span data-t="home">Etusivu</span></a>'
            f'<a class="pl" href="../index.html#nakyma=vertailu">{kuvake("balance-scale")}<span data-t="compare">Vertailu</span></a>'
            f'<a class="pl" href="../index.html#nakyma=toimittajahaku">{kuvake("magnifying-glass-tilted-left")}<span data-t="navSup">Toimittajat</span></a>'
            f'<a class="pl" href="../index.html#nakyma=investoinnit">{kuvake("building-construction")}<span data-t="navInvK">Kuntien investoinnit</span></a>'
            f'<a class="pl" href="../index.html#nakyma=opas">{kuvake("open-book")}<span data-t="navGuide">Sivuston ohje</span></a>'
            f'<a class="pl" href="../index.html#nakyma=tietosuoja">{kuvake("locked")}<span data-t="navPriv">Tietosuoja</span></a>'
            '<p class="sideh" data-t="navKunnat">Kunnat</p>')
    loppu, nyt_ohi = '', False
    for avain, k in KUNNAT.items():
        otsikko = f'<summary>{kuvake("classical-building")}<span data-kunta="{k["koti"]}">{k["koti"]}</span></summary>'
        if avain == kunta:
            alku += f'<details class="pk nyt" id="pkNyt" open>{otsikko}'
            loppu += '</details>'
            nyt_ohi = True
        else:
            osa = f'<details class="pk">{otsikko}{kunnan_nakymat(k, "../")}</details>'
            if nyt_ohi: loppu += osa
            else: alku += osa
    return alku, loppu


def navipuu_etusivu():
    """Etusivun sivuvalikko: sama rakenne kuin kuntien sivuilla."""
    alku = ''.join(f'<a class="pl" href="#nakyma={n}" data-nakyma="{n}">{kuvake(ik)}<span data-t="{avain}">{nimi}</span></a>' for n, avain, nimi, ik in (
        ('esittely', 'home', 'Etusivu', 'house'), ('vertailu', 'vVertailu', 'Vertailu', 'balance-scale'),
        ('toimittajahaku', 'vToimPitka', 'Toimittajat', 'magnifying-glass-tilted-left'),
        ('investoinnit', 'navInv', 'Investoinnit', 'building-construction'), ('opas', 'navGuide', 'Sivuston ohje', 'open-book'),
        ('tietosuoja', 'navPriv', 'Tietosuoja', 'locked')))
    return alku + '<p class="sideh" data-t="navKunnat">Kunnat</p>' + ''.join(
        f'<details class="pk"><summary>{kuvake("classical-building")}<span data-kunta="{k["koti"]}">{k["koti"]}</span></summary>{kunnan_nakymat(k, "", "ala")}</details>' for k in KUNNAT.values())


def valikkolinkit(kunta):
    """Kunnan sivun valikon Sivusto-osa: etusivu, sen työkalut ja muut kunnat."""
    osat = [('../index.html', 'house', '<span data-t="home">Etusivu</span>'), ('../index.html#nakyma=vertailu', 'balance-scale', '<span data-t="compare">Vertailu</span>'),
            ('../index.html#nakyma=toimittajahaku', 'magnifying-glass-tilted-left', '<span data-t="navSup">Toimittajat</span>'),
            ('../index.html#nakyma=investoinnit', 'building-construction', '<span data-t="navInvK">Kuntien investoinnit</span>'),
            ('../index.html#nakyma=opas', 'open-book', '<span data-t="navGuide">Sivuston ohje</span>'),
            ('../index.html#nakyma=tietosuoja', 'locked', '<span data-t="navPriv">Tietosuoja</span>')]
    osat += [(f'../{k["polku"]}index.html', 'classical-building', f'<span data-kunta="{k["koti"]}">{k["koti"]}</span>') for a, k in KUNNAT.items() if a != kunta]
    return '\n      '.join(f'<li><a href="{osoite}">{kuvake(ik)}{teksti}</a></li>' for osoite, ik, teksti in osat)


def kuntamerkit(kunta):
    """Pohjan paikkamerkit @@FI_GEN@@ jne. → kunnan nimi oikeassa muodossa kullakin kielellä."""
    k = KUNNAT[kunta]
    return {f'@@{kieli.upper()}_{muoto.upper()}@@': arvo for kieli in ('fi', 'sv', 'en') for muoto, arvo in k[kieli].items()}


def kokoa_sivu(data, lahteet, vuodet, kunta='paimio'):
    k = KUNNAT[kunta]
    b64 = lambda nimi: base64.b64encode((HERE / nimi).read_bytes()).decode()
    lataukset = '\n        '.join(f'<a href="{lahteet[v]}"><span data-t="dl">Ostolaskut</span> {v}</a>' for v in vuodet)
    # "</" katkaisisi script-elementin, jos se sattuisi toimittajan nimeen
    data_json = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    sivu = (HERE / 'template.html').read_text(encoding='utf-8')
    for merkki, arvo in kuntamerkit(kunta).items():
        sivu = sivu.replace(merkki, arvo)
    if '@@' in sivu:
        sys.exit(f'template.html: tuntematon paikkamerkki {re.search(r"@@[A-Z_]+@@", sivu).group(0)}')
    for merkki, arvo in (('__DATA__', data_json), ('__MAP__', (HERE / 'kartta.json').read_text(encoding='utf-8')),
                         ('__FONT__', b64('rubik-latin.woff2')), ('__HERO__', b64('hero.svg')),
                         ('__DOWNLOADS__', lataukset), ('__YEARS__', f'{vuodet[0]}–{vuodet[-1]}'),
                         ('/*__LIIKE__*/', (HERE / 'liike.js').read_text(encoding='utf-8')),
                         ('__VERSION__', VERSIO), ('__URL__', SIVUSTO + k['polku']), ('__LAHDESIVU__', k['lahdesivu']),
                         ('__PUU_ALKU__', navipuu(kunta)[0]), ('__PUU_LOPPU__', navipuu(kunta)[1]), ('__VALIKKO__', valikkolinkit(kunta))):
        if merkki not in sivu:
            sys.exit(f'template.html: paikkamerkki {merkki} puuttuu')
        sivu = sivu.replace(merkki, arvo)
    sivu = kuvakkeet_paikalleen(sivu)
    kohde = ROOT / k['polku'] / 'index.html'
    kohde.parent.mkdir(parents=True, exist_ok=True)
    kohde.write_text(sivu, encoding='utf-8', newline='\n')
    return kohde, len(sivu.encode()) / 1e6


def kirjoita_vertailuohjaus():
    """Vanha osoite /vertailu/ ohjaa etusivun vertailunäkymään."""
    kohde = ROOT / 'vertailu' / 'index.html'
    kohde.parent.mkdir(exist_ok=True)
    kohde.write_text(f'''<!doctype html>
<html lang="fi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="robots" content="noindex">
<title>Kuntien ostolaskudata: vertailu</title>
<link rel="canonical" href="{SIVUSTO}">
<script>
(function(){{ var p=new URLSearchParams(location.hash.slice(1)); p.set('nakyma','vertailu'); location.replace('../index.html#'+p); }})();
</script>
</head>
<body>
<p>Vertailu on siirtynyt: <a href="../index.html#nakyma=vertailu">avaa vertailu</a>.</p>
</body>
</html>
''', encoding='utf-8', newline='\n')


def kirjoita_sivukartta():
    osoitteet = [SIVUSTO] + [SIVUSTO + k['polku'] for k in KUNNAT.values()]
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{date.today().isoformat()}</lastmod>\n  </url>\n' for u in osoitteet)
        + '</urlset>\n', encoding='utf-8', newline='\n')


# ---------- 7. etusivu ja vertailu ----------
def tiliryhma(tili):
    """Sama jako kuin sivun tiliryhmissä: tilinumeron kaksi ensimmäistä numeroa."""
    a = tili[:2] if isinstance(tili, str) else ''
    return {'43': 0, '44': 0, '45': 1, '46': 1, '48': 2, '49': 3, '47': 5}.get(a, 4)


def vakiluvut(vuodet):
    """Kuntien väkiluvut 31.12. vuosittain Tilastokeskuksen rajapinnasta: {kunta: {vuosi: väkiluku}}.
    Tulos tallennetaan tiedostoon vakiluvut.json, jota käytetään, jos rajapinta ei vastaa tai vuosi puuttuu sieltä."""
    polku = HERE / 'vakiluvut.json'
    muisti = lue_json(polku, {})
    try:
        kuvaus = json.loads(hae(VAKILUKU_API))
        muuttuja = {v['text']: v for v in kuvaus['variables']}
        alue, vuosi, tieto = muuttuja['Alue'], muuttuja['Vuosi'], muuttuja['Tiedot']
        koodit = {koodi: next(a for a, k in KUNNAT.items() if k['koti'] == nimi)
                  for koodi, nimi in zip(alue['values'], alue['valueTexts']) if nimi in {k['koti'] for k in KUNNAT.values()}}
        vaesto = next(k for k, n in zip(tieto['values'], tieto['valueTexts']) if n.startswith('Väestö 31.12'))
        kysely = dict(query=[dict(code=alue['code'], selection=dict(filter='item', values=list(koodit))),
                             dict(code=tieto['code'], selection=dict(filter='item', values=[vaesto])),
                             dict(code=vuosi['code'], selection=dict(filter='item', values=[str(v) for v in vuodet if str(v) in vuosi['values']]))],
                      response=dict(format='json'))
        pyynto = urllib.request.Request(VAKILUKU_API, data=json.dumps(kysely).encode(), headers={**UA, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(pyynto, timeout=60) as r:
            for rivi in json.load(r)['data']:
                muisti.setdefault(koodit[rivi['key'][0]], {})[rivi['key'][1]] = int(rivi['values'][0])
        kirjoita_json(polku, muisti, indent=1, sort_keys=True)
    except Exception as e:                                   # verkko poikki tai rajapinta muuttunut: käytetään tallennettuja
        print(f'Väkilukujen haku ei onnistunut ({e}); käytetään tiedostoa vakiluvut.json')
    tulos = {}
    for kunta in KUNNAT:
        omat = {int(v): n for v, n in muisti.get(kunta, {}).items()}
        if not omat:
            sys.exit(f'Väkiluvut puuttuvat kunnalta {kunta} (vakiluvut.json)')
        tulos[kunta] = [omat.get(v) or omat[max(omat)] for v in vuodet]      # puuttuvalle vuodelle uusin tiedossa oleva
    return tulos


def vertailuluvut(d, toimittajat, vuodet, kunta):
    """Kunnan yhteenlasketut luvut vertailusivulle: vuodet, tiliryhmät ja Y-tunnukselliset toimittajat vuosittain."""
    koti = KUNNAT[kunta]['koti']
    d = d.assign(kotikunta=d.avain.map(toimittajat.kunta), maakunta=d.avain.map(toimittajat.maakunta), ryhma=d.tili.map(tiliryhma))
    rivit = []
    for v in vuodet:
        o = d[d.vuosi == v]
        rivit.append(dict(y=v, eur=round(float(o.summa.sum())), n=int(len(o)), sup=int(o.avain.nunique()),
                          oma=round(float(o[o.kotikunta == koti].summa.sum())), vs=round(float(o[o.maakunta == 'Varsinais-Suomi'].summa.sum())),
                          ryhmat={str(int(g)): round(float(e)) for g, e in o.groupby('ryhma').summa.sum().items()}))
    yt = d[d.ytunnus.notna()]
    d = d[d.vuosi.isin(vuodet)]
    tilinimet = d[d.tilinimi.notna()].sort_values('vuosi', kind='stable').groupby('tili').tilinimi.last()      # tilin uusin nimi
    tilil = d.tili.map(lambda t: f'{t} {tilinimet.get(t, "")}'.strip())
    vuosittain = lambda sarja: [round(float(e)) for e in sarja.reindex(vuodet, fill_value=0)]
    toim = {}
    for avain, g in d[d.ytunnus.notna()].groupby('avain'):
        # enintään kahdeksan suurinta tiliä vuosittain: etusivu laskee niistä suurimmat valituilta vuosilta
        tilit = g.groupby([tilil[g.index], 'vuosi']).summa.sum().unstack(fill_value=0)
        tilit = tilit.loc[tilit.abs().sum(axis=1).sort_values(ascending=False).index[:8]]
        toim[avain] = dict(e=vuosittain(g.groupby('vuosi').summa.sum()), n=[int(v) for v in g.groupby('vuosi').size().reindex(vuodet, fill_value=0)],
                           tilit=[[nimi, vuosittain(rivi)] for nimi, rivi in tilit.iterrows() if any(round(float(v)) for v in rivi)])
    # Y-tunnuksettomien toimittajien vuosisummat nimettöminä: niitä tarvitaan sijoituksen ja toimittajamäärän laskentaan
    muut = [vuosittain(g.droplevel(0)) for _, g in d[d.ytunnus.isna()].groupby(['avain', 'vuosi']).summa.sum().groupby(level=0)]
    return dict(avain=kunta, vuodet=rivit, toimittajat=toim, muut=muut, toimittajia=int(d.avain.nunique()), nimet=toimittajat.nimi.to_dict(), kotikunnat=toimittajat.kunta.to_dict(),
                toimialat=toimittajat.toimiala.to_dict(), muodot=toimittajat.yhtiomuoto.to_dict())


def kokoa_vertailu(luvut, vuodet):
    """Etusivu (esittely, vertailu ja ohje): kuntien vuosiluvut ja toimittajat, joilta on ostanut vähintään kaksi kuntaa."""
    vaki = vakiluvut(vuodet)
    kunnat = [dict(avain=l['avain'], koti=KUNNAT[l['avain']]['koti'], polku=KUNNAT[l['avain']]['polku'], vuodet=l['vuodet'],
                   toimittajia=l['toimittajia'], muut=l['muut'], vaki=vaki[l['avain']], talous=l.get('talous')) for l in luvut]
    kaikki = {}
    for i, l in enumerate(luvut):
        for yt, tiedot in l['toimittajat'].items():
            kaikki.setdefault(yt, [None] * len(luvut))[i] = tiedot
    indeksit = {'tilit': {}, 'toimialat': {}, 'muodot': {}}
    nro = lambda lista, arvo: indeksit[lista].setdefault(arvo, len(indeksit[lista]))
    ensimmainen = lambda kentta, yt: next(l[kentta][yt] for l in luvut if yt in l[kentta])
    toimittajat = [[yt, next(l['nimet'][yt] for l in reversed(luvut) if yt in l['nimet']), ensimmainen('kotikunnat', yt),
                    [o and o['e'] for o in osat], nro('toimialat', ensimmainen('toimialat', yt)), nro('muodot', ensimmainen('muodot', yt)),
                    [o and [o['n'], [[nro('tilit', nimi), e] for nimi, e in o['tilit']]] for o in osat]]
                   for yt, osat in kaikki.items() if any(o is not None and any(o['e']) for o in osat)]
    tanaan = date.today()
    data = dict(years=vuodet, kunnat=kunnat, toimittajat=toimittajat, **{nimi: list(arvot) for nimi, arvot in indeksit.items()}, built=f'{tanaan.day}.{tanaan.month}.{tanaan.year}')
    sivu = (HERE / 'juuri_template.html').read_text(encoding='utf-8')
    for merkki, arvo in (('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')),
                         ('__FONT__', base64.b64encode((HERE / 'rubik-latin.woff2').read_bytes()).decode()),
                         ('/*__LIIKE__*/', (HERE / 'liike.js').read_text(encoding='utf-8')),
                         ('__KIRJAAMOT__', ''.join(f'<li><span data-kunta="{k["koti"]}">{k["koti"]}</span>: <a href="mailto:{k["kirjaamo"]}">{k["kirjaamo"]}</a></li>' for k in KUNNAT.values())),
                         ('__KUNNAT__', '\n    '.join(f'<details class="mk"><summary>{kuvake("classical-building")}<span data-kunta="{k["koti"]}">{k["koti"]}</span></summary>{kunnan_nakymat(k, "", "ala")}</details>' for k in KUNNAT.values())),
                         ('__PUU__', navipuu_etusivu()),
                         ('__MAP__', (HERE / 'kartta.json').read_text(encoding='utf-8')),
                         ('__LAHTEET__', '\n    '.join(f'<a href="{k["lahdesivu"]}" target="_blank" rel="noopener" data-lahde="{k["koti"]}"><span>{k["koti"]}: ostolaskut</span><span class="sr" data-t="nt"> (avautuu uuteen välilehteen)</span></a>' for k in KUNNAT.values())),
                         ('__VERSION__', VERSIO), ('__URL__', SIVUSTO)):
        if merkki not in sivu:
            sys.exit(f'juuri_template.html: paikkamerkki {merkki} puuttuu')
        sivu = sivu.replace(merkki, arvo)
    sivu = kuvakkeet_paikalleen(sivu)
    kohde = ROOT / 'index.html'
    kohde.write_text(sivu, encoding='utf-8', newline='\n')
    kirjoita_vertailuohjaus()
    return kohde, len(sivu.encode()) / 1e6, sum(sum(o is not None and any(o) for o in r[3]) >= 2 for r in toimittajat)


def kokoa_kunta(kunta, koodi_nimi, kunta_maakunta, pl_nimet):
    lahteet = lataa_lahteet(kunta)
    vuodet = sorted(lahteet)
    d = lue_vuodet(vuodet, kunta)
    testi = takautuva_testi(d)
    arviot = arvioi_puuttuvat(d)
    valimuisti = paivita_prh(d)
    toimittajat = luokittele_toimittajat(d, valimuisti, koodi_nimi, kunta_maakunta)
    kirjoita_tunnistamattomat(toimittajat, kunta)
    data = kokoa_data(d, toimittajat, vuodet, pl_nimet, testi, arviot, kunta)
    kohde, koko = kokoa_sivu(data, lahteet, vuodet, kunta)
    print(f'Valmis: {kohde} ({koko:.1f} Mt)')
    luvut = vertailuluvut(d, toimittajat, vuodet, kunta)
    t = data.get('talous')
    luvut['talous'] = t and {a: v for a, v in t.items() if a != 'hankkeet'}      # etusivulle ilman yksittäisiä hankerivejä
    return luvut, vuodet


def main():
    valimuisti = HERE / '.vertailu.pkl'                   # edellisen koonnin luvut etusivua varten (ei gittiin)
    if sys.argv[1:2] == ['etusivu']:
        import pickle
        luvut, vuodet = pickle.loads(valimuisti.read_bytes())
        for l in luvut:                                   # talousluvut tuoreina, jos talous.json tai hankkeet muuttuivat
            t, vanha = talousdata(l['avain']), l.get('talous') or {}
            for avain in ('ostot', 'ostot_toimittajat'):      # ostolaskuista laskettu osa säilyy edellisestä koonnista
                if t and vanha.get(avain):
                    t[avain] = vanha[avain]
            l['talous'] = t and {a: v for a, v in t.items() if a != 'hankkeet'}
        kohde, koko, n = kokoa_vertailu(luvut, vuodet)
        print(f'Valmis: {kohde} ({koko:.2f} Mt, {n} yhteistä toimittajaa)')
        return
    if sys.argv[1:2] == ['talous']:
        tulos = talous.paivita_talous(KUNNAT)
        for kunta, vuodet in tulos['kunnat'].items():
            print(f'{kunta}: tilinpäätösluvut {min(vuodet)}–{max(vuodet)}')
        return
    valitut = [a for a in sys.argv[1:] if a in KUNNAT] or list(KUNNAT)
    koodi_nimi, kunta_maakunta = kuntaluokitus()
    pl_nimet = palveluluokat()
    luvut = [kokoa_kunta(kunta, koodi_nimi, kunta_maakunta, pl_nimet) for kunta in valitut]
    if len(valitut) == len(KUNNAT):
        vuodet = sorted(set.intersection(*(set(v) for _, v in luvut)))
        import pickle
        valimuisti.write_bytes(pickle.dumps(([l for l, _ in luvut], vuodet)))
        kohde, koko, n = kokoa_vertailu([l for l, _ in luvut], vuodet)
        print(f'Valmis: {kohde} ({koko:.2f} Mt, {n} yhteistä toimittajaa)')
        kirjoita_sivukartta()


if __name__ == '__main__':
    main()
