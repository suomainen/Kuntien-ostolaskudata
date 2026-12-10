"""
Kuntien tilinpäätösten tunnusluvut ja investointihankkeet sivuille.

Tunnusluvut (investointimenot, rahoitusosuudet, luovutustulot, nettoinvestoinnit, vuosikate, poistot, lainakanta,
investoinnit omaisuuslajeittain):
  2015–2020  Tilastokeskus, Kuntien ja kuntayhtymien raportoimat taloustiedot (hae_tilastokeskus.py)
  2021–      Valtiokonttori, kuntatalouden tietopalvelu (hae_valtiokonttori.py)
Molemmat ovat kuntien itse raportoimia tilinpäätöstietoja (peruskunta, ei konserni), CC BY 4.0.
Tulos tallennetaan tiedostoon talous.json; sivujen kokoaminen käyttää tallennettua tiedostoa.
Päivitys:  python tyokalut/paivita.py talous

Investointihankkeet on poimittu kuntien tilinpäätös-PDF:ien investointiosan toteutumisvertailuista
kertaluonteisesti (kansio hankkeet/, poimintaskriptit hankkeet/poiminta/). Tiedostot ovat kuntakohtaisia ja niiden
rakenne vaihtelee; tämä moduuli yhtenäistää ne sivuille.
"""
import json
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TALOUS = HERE / 'talous.json'
HANKKEET = HERE / 'hankkeet'
TK_VUODET = range(2015, 2021)
VK_ALKU = 2021

MITTARIT = ('investointimenot', 'rahoitusosuudet', 'luovutustulot', 'nettoinvestoinnit', 'vuosikate', 'poistot', 'lainakanta')
LAJIT = ('maa', 'rakennukset', 'kiinteat', 'koneet', 'muut', 'aineettomat', 'osakkeet')
VK_LAJIT = {'maa_ja_vesialueet': 'maa', 'rakennukset': 'rakennukset', 'kiinteat_rakenteet_ja_laitteet': 'kiinteat',
            'koneet_ja_kalusto': 'koneet', 'muut_aineelliset': 'muut', 'aineettomat': 'aineettomat', 'osakkeet_ja_osuudet': 'osakkeet'}

# Hankkeiden yhteinen luokitus kuntien välistä vertailua varten. Kuntien omat ryhmät vaihtelevat (ja vaihtuvat
# vuosittain), joten luokka päätellään ryhmän nimestä. Järjestys on myös sivun järjestys.
LUOKAT = ('talo', 'infra', 'vesi', 'liikunta', 'maa', 'irtain', 'osakkeet', 'muut')
LUOKKASAANNOT = (                                   # (säännöllinen lauseke ryhmän nimelle, luokka); ensimmäinen osuma ratkaisee
    (r'vesi', 'vesi'),
    (r'tiet|infra|julkinen käyttöomaisuus|kadut', 'infra'),
    (r'liikunta', 'liikunta'),
    (r'talonrak|rakennu|tila- ja ravinto|leasing', 'talo'),
    (r'maanhank|kiinteä omaisuus|kaupunkikehitys', 'maa'),
    (r'irtai|lautakuntien investoinnit', 'irtain'),
    (r'osakkeet|arvopaperit', 'osakkeet'),
)


def luokka(ryhma):
    r = ryhma.lower()
    return next((l for kuvio, l in LUOKKASAANNOT if re.search(kuvio, r)), 'muut')


def _siisti(teksti):
    """'9410 TALONRAKENNUS' → 'Talonrakennus', 'IRTAIN OMAISUUS, lukio' → 'Irtain omaisuus, lukio'."""
    t = re.sub(r'^\d+\s+', '', teksti.strip())
    osat = t.split(',', 1)
    alku = osat[0].capitalize() if osat[0].isupper() else osat[0]
    return alku + (',' + osat[1] if len(osat) > 1 else '')


def _nimi(kunta, r):
    if kunta == 'paimio' and r.get('tyyppi') == 'maararaha':     # Paimio raportoi tiliryhmittäin ja investointilajeittain
        return f'{_siisti(r["ryhma"])}: {r["laji"].lower()}' if r.get('laji') else _siisti(r['ryhma'])
    return re.sub(r'\s+', ' ', r['hanke']).strip()


def lue_hankkeet(kunta):
    """Kunnan hankerivit sivulle: [vuosi, luokka-indeksi, ryhmä, nimi, avain, muutettu TA, toteuma, nimetty (1/0), sivu]
    sekä lähteet ja lisätiedot. Puuttuva tiedosto → None."""
    polku = HANKKEET / f'{kunta}.json'
    if not polku.exists():
        return None
    d = json.loads(polku.read_text(encoding='utf-8'))
    rivit, tiedot = [], {}
    for r in d['hankkeet']:
        nimetty = 0 if (r.get('tyyppi') == 'maararaha' or r.get('taso') == 'ryhma') else 1
        rivit.append([r['vuosi'], LUOKAT.index(luokka(r.get('ryhma_avain') or r['ryhma'])), _siisti(r['ryhma']), _nimi(kunta, r),
                      r.get('avain') or _nimi(kunta, r), r.get('ta_muutettu'), r.get('toteuma'), nimetty, r.get('sivu')])
        lisa = {k: r[k] for k in ('kustannusarvio', 'valmistuminen', 'kertyma_vuoden_lopussa') if r.get(k)}
        if r.get('huom') and isinstance(r['huom'], str):
            lisa['huom'] = r['huom']
        if lisa:
            tiedot.setdefault(r.get('avain') or _nimi(kunta, r), {}).update(lisa)
    rivit.sort(key=lambda r: (r[0], r[1], -(r[6] or 0)))
    lahteet = {v: {'url': l['url'], 'sivut': str(l.get('sivut', '')).split(' ')[0]} for v, l in d['lahteet'].items()}
    return {'rivit': rivit, 'lahteet': lahteet, 'tiedot': tiedot,
            'netto': kunta == 'kaarina',                     # Kaarinan taulukko on "Investoinnit, netto"
            'nimetyt': kunta != 'paimio'}                    # Paimio raportoi vain tiliryhmittäin (yksi nimetty hanke)


def _vk_rivi(r):
    om = r.get('omaisuuslajit')
    return {'lahde': 'vk', **{m: r.get('poistot_ja_arvonalentumiset' if m == 'poistot' else m) for m in MITTARIT},
            'omaisuuslajit': {VK_LAJIT[k]: v for k, v in om.items()} if om else None,
            'omaisuuslajit_summa': r.get('omaisuuslajit_yhteensa_kknr')}


def _tk_rivi(r):
    return {'lahde': 'tk', **{m: r.get(m) for m in MITTARIT}, 'omaisuuslajit': r.get('omaisuuslajit'),
            'omaisuuslajit_summa': sum(v or 0 for v in (r.get('omaisuuslajit') or {}).values()) or None,
            'tehtavaluokat': r.get('tehtavaluokat')}


def paivita_talous(kunnat):
    """kunnat: {avain: {'koti': nimi, 'ytunnus': y-tunnus}} → kirjoittaa talous.json. Vain uusin VK-vuosi, jolle
    rahoituslaskelma on julkaistu, otetaan mukaan."""
    import hae_tilastokeskus as tk
    import hae_valtiokonttori as vk
    tkd = tk.hae_tilastokeskus({a: k['koti'] for a, k in kunnat.items()}, TK_VUODET)
    vkd = vk.hae_valtiokonttori({a: k['ytunnus'] for a, k in kunnat.items()}, range(VK_ALKU, date.today().year))
    tulos = {'lahteet': {'tk': tk.LAHDE, 'vk': {'nimi': 'Valtiokonttori, kuntien taloustietopalvelu (tutkihallintoa.fi)',
                                                'url': 'https://www.tutkihallintoa.fi/kuntatalous/', 'lisenssi': 'CC BY 4.0'}},
             'haettu': date.today().isoformat(), 'kunnat': {}}
    for a in kunnat:
        vuodet = {v: _tk_rivi(r) for v, r in tkd[a].items()}
        vuodet.update({v: _vk_rivi(r) for v, r in vkd[a].items() if r.get('investointimenot') is not None})
        tulos['kunnat'][a] = dict(sorted(vuodet.items()))
    TALOUS.write_text(json.dumps(tulos, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return tulos


def lue_talous():
    return json.loads(TALOUS.read_text(encoding='utf-8')) if TALOUS.exists() else None


def kunnan_talous(talous, kunta, asukkaat):
    """Sivun data yhdelle kunnalle: vuodet, sarjat mittareittain, omaisuuslajit ja lähde vuosittain.
    asukkaat: {vuosi: väkiluku}."""
    k = (talous or {}).get('kunnat', {}).get(kunta)
    if not k:
        return None
    vuodet = sorted(int(v) for v in k)
    sarja = lambda m: [k[str(v)].get(m) for v in vuodet]
    return {'vuodet': vuodet, 'lahde': [k[str(v)]['lahde'] for v in vuodet],
            **{m: sarja(m) for m in MITTARIT},
            'asukkaat': [asukkaat.get(v) for v in vuodet],
            'lajit': {l: [(k[str(v)].get('omaisuuslajit') or {}).get(l) for v in vuodet] for l in LAJIT}}


def hankeyhteenveto(h, n=25):
    """Hankerivit → vuodet, toteuma luokittain vuosittain ja suurimmat nimetyt hankkeet koko ajalta
    ([nimi, luokka, yhteensä, toteuma vuosittain, muutettu TA vuosittain])."""
    if not h:
        return None
    vuodet = sorted({r[0] for r in h['rivit']})
    luokat = {l: [0.0] * len(vuodet) for l in range(len(LUOKAT))}
    hankkeet = {}
    for v, l, _ryhma, nimi, avain, ta, tot, nimetty, _sivu in h['rivit']:
        i = vuodet.index(v)
        luokat[l][i] += tot or 0
        if nimetty or not h['nimetyt']:                          # Paimiolla vain määrärahat: näytetään ne
            x = hankkeet.setdefault(avain, {'nimi': nimi, 'luokka': l, 'tot': [0.0] * len(vuodet), 'ta': [None] * len(vuodet)})
            x['nimi'], x['luokka'] = nimi, l                          # uusin nimi ja luokka
            x['tot'][i] += tot or 0
            x['ta'][i] = (x['ta'][i] or 0) + (ta or 0) if ta is not None else x['ta'][i]
    suurimmat = sorted(hankkeet.values(), key=lambda x: -sum(x['tot']))[:n]
    return {'vuodet': vuodet, 'luokat': [[round(e) for e in luokat[l]] for l in range(len(LUOKAT))],
            'suurimmat': [[x['nimi'], x['luokka'], round(sum(x['tot'])), [round(e) for e in x['tot']],
                           [None if t is None else round(t) for t in x['ta']]] for x in suurimmat if sum(x['tot']) > 0]}
