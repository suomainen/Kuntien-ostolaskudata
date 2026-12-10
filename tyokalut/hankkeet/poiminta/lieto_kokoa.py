"""Kokoaa raaka.json -> lieto.json (hankerivit, yhteensä-tarkistukset, avaimet).
Aja: python3 -I lieto_kokoa.py raaka.json ../lieto.json
Merkkikäytäntö: menot ja tulot positiivisina euroina, netto = menot - tulot.
"""
import sys, json, re
from collections import defaultdict, OrderedDict

RAW = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = sys.argv[2]

LAHTEET = {
    '2025': {'url': 'https://www.lieto.fi/wp-content/uploads/2026/06/Tilinpaatos-2025-Liedon-kaupunki.pdf', 'sivut': '133-142 (2.3 Investointiosan toteutuminen); rahoituslaskelma s. 143',
             'menetelma': 'teksti: tekstikerroksen fonttikoodaus (glyyfi-id:t Unicode-merkkeinä) purettu merkkikartalla; pudonneet isot alkukirjaimet (A–G) korjattu tekstintunnistuksen (tesseract fin) perusteella'},
    '2024': {'url': 'https://www.lieto.fi/wp-content/uploads/2025/06/Tilinpaatos-2024-Liedon-kunta-lopullinen-allekirjoitettu.pdf', 'sivut': '130-139 (2.3); rahoituslaskelma s. 140',
             'menetelma': 'ocr: skannattu PDF, tesseract 5 (fin, 300 dpi, psm 6), sarakkeet x-sijainnista ja aritmetiikasta; yhteenvetotaulukko tarkistettu kuvasta'},
    '2023': {'url': 'https://www.lieto.fi/wp-content/uploads/2024/08/Tilinpaatos-2023-1.pdf', 'sivut': '128-137 (2.3); rahoituslaskelma s. 138', 'menetelma': 'teksti (pdfplumber)'},
    '2022': {'url': 'https://www.lieto.fi/wp-content/uploads/2023/06/FINAL-Tilinpaatos-2022-Liedon-kunta-Korjaukset.pdf', 'sivut': '149-155 (2.3); rahoituslaskelma s. 156', 'menetelma': 'teksti (pdfplumber, merkkitason sananmuodostus); taulukot 1 000 €'},
    '2021': {'url': 'https://www.lieto.fi/wp-content/uploads/2022/06/tilinpaatos_2021_liedon_kunta_262696_lopullinen.pdf', 'sivut': '154-162 (2.3); rahoituslaskelma s. 163', 'menetelma': 'teksti (pdfplumber); taulukot 1 000 €'},
    '2020': {'url': 'https://lieto.fi/wp-content/uploads/2021/06/Tilinpaatos-2020.pdf', 'sivut': '135-141 (2.3); rahoituslaskelma s. 142', 'menetelma': 'teksti (pdfplumber); taulukot 1 000 €'},
}
RAHOITUS = {'2025': 16175000, '2024': 19341000, '2023': 13125000, '2022': 11443000, '2021': 9961000, '2020': 12005000}

NIMIKORJAUS = {  # vain rikkinäisten tekstikerrosten/rivinvaihtojen korjaukset
    ('2025', 'nergiatehokkuushankkeet - suunnittelu ja toteutus'): 'Energiatehokkuushankkeet - suunnittelu ja toteutus',
    ('2025', 'sfaltointi, asuinalueiden ensimmäinen asfaltointi ja pintaukset'): 'Asfaltointi, asuinalueiden ensimmäinen asfaltointi ja pintaukset',
    ('2025', 'sfaltointi, teollisuusalueiden ensimmäinen asfaltointi ja pin-taukset'): 'Asfaltointi, teollisuusalueiden ensimmäinen asfaltointi ja pintaukset',
    ('2025', '18 Kehätie vaihe 1 ( estia)'): 'E18 Kehätie vaihe 1 (Destia)',
    ('2025', 'Säkyläntie - rosuontie työ-paikka-alue'): 'Säkyläntie - Arosuontie työpaikka-alue',
    ('2025', 'Säkyläntie - rosuontie'): 'Säkyläntie - Arosuontie',
    ('2025', 'Tarvasjoen vesijohtoverkoston sa-neeraus'): 'Tarvasjoen vesijohtoverkoston saneeraus',
    ('2025', 'Ilmaristen kentän tekonurmi ja lä-hiliikuntapaikka'): 'Ilmaristen kentän tekonurmi ja lähiliikuntapaikka',
    ('2024', 'Liikuntatilojen valaistuksen uu-siminen (Jokilaakso, Ilmarinen, Littoinen, Loukinainen)'): 'Liikuntatilojen valaistuksen uusiminen (Jokilaakso, Ilmarinen, Littoinen, Loukinainen)',
    ('2024', 'Tammentuvan päiväkodin vie-märisaneeraus'): 'Tammentuvan päiväkodin viemärisaneeraus',
    ('2024', 'Vanhojen valaistusten peruskorjaus / yhteiskavuukohteet, jat-kuva hanke'): 'Vanhojen valaistusten peruskorjaus / yhteiskavuukohteet, jatkuva hanke',
    ('2024', 'Kaavateiden sillat, kuntokartoitus / saneeraus 4 ) % LIETO'): 'Kaavateiden sillat, kuntokartoitus / saneeraus',
    ('2024', 'Asfaltointi, teollisuusalueiden ensimmäinen asfaltointi ja pin-taukset'): 'Asfaltointi, teollisuusalueiden ensimmäinen asfaltointi ja pintaukset',
    ('2024', 'Keskustan matonpesupaikan sa-neeraus'): 'Keskustan matonpesupaikan saneeraus',
    ('2024', 'Tarvasjoen vesijohtoverkoston sa-neeraus'): 'Tarvasjoen vesijohtoverkoston saneeraus',
    ('2024', 'Laakkari-Rauhakylä-keskusta VJ- Haara, vaihe 4'): 'Laakkari-Rauhakylä-keskusta VJ-Haara, vaihe 4',
    ('2020', 'Muurassuontie, Alisippaantie, Välitie'): 'KT 40 hanke / rinnakkaistie / Tuulissuontien parantaminen / Muurassuontie, Alisippaantie, Välitie',
    ('2020', 'Avanti - Tammi liik.järjestelyistä johtuvat putkista ym. Muutokset'): 'Avanti - Tammi liik.järjestelyistä johtuvat putkista ym. muutokset',
    ('2021', 'Avanti - Tammi liik.järjestelyistä johtuvat putkista ym. Muutokset'): 'Avanti - Tammi liik.järjestelyistä johtuvat putkista ym. muutokset',
    ('2022', 'Muutokset'): 'Avanti - Tammi liik.järjestelyistä johtuvat putkista ym. muutokset',
    ('2022', 'Maa-alueiden hankinnat Tonttikauppojen yhteydessä kunnan omistukseen tulleet rakennukset'): 'Tonttikauppojen yhteydessä kunnan omistukseen tulleet rakennukset',
}

RYHMA_B = {'Talonrakennus': 'Talonrakennus', 'Tiet, puistot, liikuntapaikat': 'Tiet, puistot, liikuntapaikat',
           'Liedon Vesi': 'Liedon Vesi', 'Irtaimisto': 'Irtaimisto'}


def fix_name(y, n):
    n = re.sub(r'\s+', ' ', n).strip()
    n = NIMIKORJAUS.get((y, n), n)
    if y == '2025':   # pudonneet isot alkukirjaimet, tarkistettu OCR:stä
        n = re.sub(r'^sfaltointi', 'Asfaltointi', n)
        n = re.sub(r'^nergiatehokkuus', 'Energiatehokkuus', n)
        n = n.replace('18 Kehätie vaihe 1 ( estia)', 'E18 Kehätie vaihe 1 (Destia)')
        n = re.sub(r'\brosuontie', 'Arosuontie', n)
        n = n.replace('pin-taukset', 'pintaukset').replace('työ-paikka', 'työpaikka')
    if y == '2024':
        n = re.sub(r'\s+4 \)( % LIETO)?$', '', n)
    return n


AVAIMET = [  # (regex nimeen, avain); ensimmäinen osuma voittaa. Vesi-ryhmän rivit saavat etuliitteen 'Vesi: '.
    (r'keskuskoulu.*paja', 'Keskuskoulu, Paja-rakennus'),
    (r'keskuskoulun väistö', 'Keskuskoulun väistötila'),
    (r'keskuskoulu', 'Keskuskoulu'),
    (r'avanti.{0,3}eritasoliittymä', 'Avantin eritasoliittymä'),
    (r'avanti ?- ?tammi', 'Avanti-Tammi (E18) liikennejärjestelyjen putkimuutokset'),
    (r'^terveyskeskuksen saneeraus|pääterveysaseman peruskorjaus', 'Terveyskeskuksen saneeraus'),
    (r'tarvasjoen koulun liikunta', 'Tarvasjoen koulun liikuntasali'),
    (r'matintalo ?2', 'Matintalo 2 ja 3'),
    (r'matintalo 4', 'Matintalo 4'),
    (r'teijula', 'Teijulan alueen laajennus'),
    (r'^pääskyntie', 'Pääskyntie, Haarapääskyntie, Luolakalliontie'),
    (r'pääskykalli', 'Pääskykalliontien saneeraus ja Louhoskuja'),
    (r'kt ?40 ?2', 'KT40 2-vaihe'),
    (r'kt ?40 ?1|kt 40 hanke', 'KT40 1-vaihe ja rinnakkaistiet'),
    (r'vt 10 parantaminen', 'VT10 parantaminen (MAL)'),
    (r'vt 10 (ruohomäentie )?risteysalue|talviniityn alue', 'VT10 Ruohomäentien risteysalue / Talviniitty'),
    (r'talviniitty kt', 'Talviniitty KT'),
    (r'nuolemontie', 'Nuolemontien kevyen liikenteen väylä'),
    (r'kaunistont', 'Kaunistontien kevyen liikenteen väylä'),
    (r'tastonmetsä', 'Tastonmetsä 2 / Louhenpolku'),
    (r'vikkeläkuja', 'Vikkeläkuja'),
    (r'suopohja', 'Suopohjan asemakaava'),
    (r'tammentaan as', 'Tammentaan asemakaava'),
    (r'haapakummun|sulkakuja', 'Haapakummuntien jatke / Sulkakuja'),
    (r'säkyläntie', 'Säkyläntie - Arosuontie'),
    (r'sillilä 4', 'Sillilä 4'),
    (r'loukinaistentie hallinnollinen', 'Loukinaistentie hallinnollinen muutos'),
    (r'e18 .*vaihe 1', 'E18 Kehätie vaihe 1 (Destia)'),
    (r'puutarhan alue|vanhalinna', 'Vanhalinna (Puutarhan alue / Yliopistosäätiö)'),
    (r'ilmaristen kaava-alue', 'Ilmaristen kaava-alueen toteutus'),
    (r'halmelan laajennus', 'Halmelan laajennus'),
    (r'tiemestarintie', 'Tiemestarintie'),
    (r'laakkari.*vaihe 1', 'Laakkari - Liedon asema, vaihe 1'),
    (r'laakkari.*vaihe 2', 'Laakkari - Liedon asema, vaihe 2'),
    (r'laakkari.*(3\.? ?vaihe|vaihe 3)', 'Laakkari - Rauhakylä - keskusta, vaihe 3'),
    (r'laakkari.*vaihe 4', 'Laakkari - Rauhakylä - keskusta, vaihe 4'),
    (r'laakkarin kalliosäiliö', 'Laakkarin kalliosäiliö'),
    (r'kärpijoentie', 'Kärpijoentien VH-saneeraus'),
    (r'tarvasjoen vesitorni', 'Tarvasjoen vesitornin saneeraus'),
    (r'vesijohtoverko(n|ston) saneeraus', 'Tarvasjoen vesijohtoverkoston saneeraus'),
    (r'vesijohtolinjojen saneeraus', 'Vesijohtolinjojen saneeraus'),
    (r'viemärilinjojen saneeraus', 'Viemärilinjojen saneeraus'),
    (r'viemäriverkoston kuntotutkimus', 'Viemäriverkoston kuntotutkimus'),
    (r'vesihuollon pienhankkeet', 'Vesihuollon pienhankkeet'),
    (r'^pienhankkeet', 'Rakennusten pienhankkeet'),
    (r'infran pienhankkeet', 'Infran pienhankkeet'),
    (r'kävelyn, pyöräilyn', 'Kävelyn, pyöräilyn ja joukkoliikenteen pienhankkeet'),
    (r'asfaltointi.*teollisuus', 'Asfaltointi, teollisuusalueet'),
    (r'^asfaltointi', 'Asfaltointi, asuinalueet ja kaava-alueet'),
    (r'hulevesi', 'Hulevesijärjestelmät'),
    (r'kaavateiden valaistus', 'Kaavateiden valaistus'),
    (r'kaavateiden sillat', 'Kaavateiden sillat'),
    (r'vanhojen valaistusten', 'Vanhojen valaistusten peruskorjaus'),
    (r'led.{0,3}valaisim', 'LED-valaisimien ohjaus'),
    (r'liikenteenohjauslaitteet', 'Liikenteenohjauslaitteet'),
    (r'kyltity', 'Teollisuusalueiden kyltitykset'),
    (r'leikkikentät ja puistot', 'Yleiset leikkikentät ja puistot'),
    (r'leikkivälineet', 'Koulujen ja päiväkotien leikkivälineet'),
    (r'liikuntapihojen|liik\.pihojen', 'Koulujen ja päiväkotien liikuntapihat ja ulkoliikuntavälineet'),
    (r'ulkoliikuntapaikkojen pinnoitukset', 'Ulkoliikuntapaikkojen pinnoitukset ja LED-valaistukset'),
    (r'ilmaristen kentän tekonurmi', 'Ilmaristen kentän tekonurmi'),
    (r'kentän huoltorakennus|koulunkentän huoltorakennus', 'Ilmaristen koulun kentän huoltorakennus'),
    (r'ulkokuntosali keskus', 'Ulkokuntosali keskusurheilukentän viereen'),
    (r'viertolan kenttä', 'Viertolan kenttäalueen peruskorjaus'),
    (r'kiinteistön lämmitysjärjestelmän', 'Kiinteistön lämmitysjärjestelmän muutos'),
    (r'jokilaakson koulun (rakn|automaation)', 'Jokilaakson koulun korjaukset'),
    (r'lietohallin esteet', 'Lietohallin esteettömyys'),
    (r'lietohallin kosteiden', 'Lietohallin kosteiden tilojen korjaus'),
    (r'liikuntatilojen valaistuksen', 'Liikuntatilojen valaistuksen uusiminen'),
    (r'loukilinnan', 'Loukilinnan lisätilat'),
    (r'tarvasjoen (koulun (ja päiväko.*)?julkisivu|esikoulurakennus.*julkisivu)', 'Tarvasjoen koulun julkisivun korjaus'),
    (r'järvikoto', 'Järvikoto'),
    (r'varautumisen investoinnit', 'Varautumisen investoinnit'),
    (r'lvia?.?-?järjestelmien', 'LVI(A)-järjestelmien saneeraus'),
    (r'vanha(n)? kunnantalo', 'Vanha kunnantalo, perusparannuksen suunnittelu'),
    (r'tammentu(van|pa).*viemär', 'Tammentuvan päiväkodin viemärisaneeraus'),
    (r'tonttikauppojen yhteydessä', 'Tonttikauppojen yhteydessä kunnan omistukseen tulleet rakennukset'),
    (r'kukonharjan', 'Kukonharjan päiväkodin kosteuskorjaus'),
    (r'pahkamäen esiopetu', 'Pahkamäen esiopetuksen tilat'),
    (r'maununtupa', 'Maununtupa kunnostus'),
    (r'jokilaakson päiväko', 'Jokilaakson päiväkoti'),
    (r'loukinaisten uusi päiväkoti', 'Loukinaisten uusi päiväkoti'),
    (r'^maanhankinta', 'Maanhankinta'),
    (r'^irtaimisto$', 'Irtaimisto (ryhmätaso)'),
]


def avain(nimi, ryhma):
    n = nimi.lower()
    a = None
    for rx, k in AVAIMET:
        if re.search(rx, n):
            a = k; break
    if a is None:
        a = re.sub(r'\s+(\d\d(-\d\d)?)$', '', nimi.strip())        # vuosiliite '22', '22-23'
        a = re.sub(r',?\s*(menot|investointimenot)$', '', a, flags=re.I)
        a = a[:1].upper() + a[1:]
    if ryhma in ('Vesi', 'Liedon Vesi') and not a.startswith('Vesi: '):
        a = 'Vesi: ' + a
    if ryhma == 'Irtaimisto' and not a.startswith('Irtaimisto'):
        a = 'Irtaimisto: ' + a
    return a


def neg(v):
    return None if v is None else -v


hankkeet = []
yhteensa = OrderedDict()
huomiot = []

# ---------------- 2023-2025 ----------------
GROUP_A_ORDER = ['Rakennukset', 'Infra', 'Vesi', 'Liikunta', 'Irtaimisto', 'Osakkeet ja osuudet', 'Maanhankinta']
for y in ('2023', '2024', '2025'):
    R = RAW[y]
    summ = R['summary']
    if y == '2024':
        # OCR-virheet yhteenvetotaulukossa, tarkistettu sivun 130 kuvasta
        summ['Infra']['menot']['poik'] = 2511000
        summ['Infra']['tulot']['tot'] = 117000; summ['Infra']['tulot']['poik'] = 117000
        summ['Liikunta']['tulot']['tot'] = 75000; summ['Liikunta']['tulot']['poik'] = 75000
    menetelma = 'ocr' if y == '2024' else 'teksti'
    for r in R['rows']:
        name = fix_name(y, r['hanke'])
        m = r['rivit'].get('menot', {}).get('arvot', {})
        t = r['rivit'].get('tulot', {}).get('arvot', {})
        nt = r['rivit'].get('netto', {}).get('arvot', {})
        ok = all(v.get('tarkistus_ok', True) for v in r['rivit'].values())
        rec = OrderedDict(vuosi=int(y), ryhma=r['ryhma'], hanke=name,
                          ta=neg(m.get('ta', 0)) if m else None, ta_muutos=neg(m.get('muut', 0)) if m else None,
                          ta_muutettu=neg(m.get('mt', 0)) if m else None, toteuma=neg(m.get('tot', 0)) if m else None,
                          tulot=(t.get('tot', 0) if t else None), netto=(neg(nt.get('tot', 0)) if nt else None),
                          ta_tulot=(t.get('mt') if t else None),
                          kustannusarvio=None, sivu=r['sivu'], menetelma=menetelma, taso='hanke', tarkkuus_eur=1)
        if not ok:
            rec['huom'] = 'lähteen rivillä toteuma - TA ≠ poikkeama (luvut poimittu sellaisinaan)'
            huomiot.append((y, r['sivu'], name, rec['huom']))
        hankkeet.append(rec)
    # ryhmätason määrärahariivit ryhmille, joilla ei ole hanketaulukkoa
    hanke_ryhmat = {r['ryhma'] for r in R['rows']}
    for g, v in summ.items():
        if g == 'Yhteensä' or g in hanke_ryhmat:
            continue
        m = v.get('menot', {}); t = v.get('tulot', {}); nt = v.get('netto', {})
        if not any(m.values()) and not any(t.values() if t else []):
            continue
        hankkeet.append(OrderedDict(vuosi=int(y), ryhma=g, hanke=g + ' (määräraha, ei hanke-erittelyä)',
                                    ta=neg(m.get('ta')), ta_muutos=neg(m.get('muut')), ta_muutettu=neg(m.get('mt')),
                                    toteuma=neg(m.get('tot')), tulot=(t.get('tot') if t else None),
                                    netto=neg(nt.get('tot')) if nt else None, ta_tulot=(t.get('mt') if t else None),
                                    kustannusarvio=None, sivu={'2023': 128, '2024': 130, '2025': 133}[y], menetelma=menetelma,
                                    taso='ryhma', tarkkuus_eur=1000))

# 2023: vesihuollon pienhankkeiden toteuma on vain erillisessä erittelyssä (s. 136), taulukkorivillä 0 €
RIV = json.load(open(sys.argv[1].replace('raaka.json', 'rivit.json'), encoding='utf-8'))
_on = False
for l in RIV['2023']:
    if l['s'] != 136:
        continue
    txt = ' '.join(w['t'] for w in l['w'])
    if txt.startswith('Nimi'):
        _on = True; continue
    if txt.startswith('(Pienhankkeet yhteensä'):
        break
    m_ = re.match(r'^(.*?)\s+(-\s?[\d ]+)$', txt)
    if _on and m_:
        v_ = int(m_.group(2).replace(' ', '').replace('-', ''))
        hankkeet.append(OrderedDict(vuosi=2023, ryhma='Vesi', hanke='Vesihuollon pienhankkeet: ' + m_.group(1).strip(),
                                    ta=None, ta_muutos=None, ta_muutettu=None, toteuma=v_, tulot=None, netto=None, ta_tulot=None,
                                    kustannusarvio=None, sivu=136, menetelma='teksti', taso='pienhanke-erittely', tarkkuus_eur=1,
                                    huom='vesihuollon pienhankkeiden toteuma esitetty vain erittelynä (yhteensä 592 973 €); taulukkorivillä Vesihuollon pienhankkeet toteuma 0 €'))

# ---------------- 2020-2022 ----------------
for y in ('2020', '2021', '2022'):
    R = RAW[y]
    rows = R['rows']
    out = []
    in_pien = False
    for r in rows:
        name = fix_name(y, r['hanke'])
        a = r['arvot']
        lname = name.lower()
        # pienhankkeiden erittelyrivit (vain toteuma) -> ei hankerivejä (sisältyvät pienhankeriviin)
        erillinen = (y == '2022' and name in ('Maununtupa kunnostus 22', 'Seudullinen Joukkoliikenne'))
        if re.search(r'pienhankkeet', lname):
            in_pien = True
        elif in_pien and erillinen:
            pass
        elif in_pien and r['n'] <= 2 and not a.get('ta') and not a.get('mt'):
            continue
        else:
            in_pien = False
        g = RYHMA_B.get(r['ryhma'], r['ryhma'])
        val = {k: a.get(k) for k in ('kust', 'ed', 'ta', 'muut', 'mt', 'tot', 'poik')}
        is_tulo = (r['tyyppi'] == 'tulot' or re.search(r'tulot|avustus', lname)) and (val['tot'] or 0) <= 0 and (val['mt'] or 0) <= 0
        out.append(dict(name=name, g=g, alue=r.get('alue'), val=val, tulo=bool(is_tulo), sivu=r['sivu'], ok=r['tarkistus_ok']))
    # yhdistä tulorivit menoriviin
    merged = []
    for o in out:
        v = o['val']
        if o['tulo']:
            base = re.sub(r'(,?\s*(inv\.|investointi)?\s*tulot.*$|,\s*avustus$)', '', o['name'], flags=re.I).strip()
            tgt = None
            for mrec in reversed(merged[-3:]):
                mb = re.sub(r'(,?\s*(inv\.|investointi)?\s*menot$)', '', mrec['hanke'], flags=re.I).strip()
                if mrec['ryhma'] == o['g'] and (mb == base or mrec['hanke'] == o['name'] or (base and mb.startswith(base))):
                    tgt = mrec; break
            if tgt is not None and tgt['tulot'] is None:
                tgt['tulot'] = -(v['tot'] or 0)
                tgt['ta_tulot'] = -(v['mt'] or 0)
                tgt['netto'] = (tgt['toteuma'] or 0) - tgt['tulot']
                tgt['hanke'] = re.sub(r',\s*menot$|\s*(inv\.|investointi)menot$|\s+inv\. menot$', '', tgt['hanke']).strip()
                continue
            rec = OrderedDict(vuosi=int(y), ryhma=o['g'], alue=o['alue'], hanke=o['name'], ta=None, ta_muutos=None,
                              ta_muutettu=None, toteuma=None, tulot=-(v['tot'] or 0), netto=(v['tot'] or 0),
                              ta_tulot=-(v['mt'] or 0), kustannusarvio=v['kust'], ed_vuosien_kaytto=v['ed'],
                              sivu=o['sivu'], menetelma='teksti', taso='hanke', tarkkuus_eur=1000)
            merged.append(rec); continue
        rec = OrderedDict(vuosi=int(y), ryhma=o['g'], alue=o['alue'], hanke=o['name'], ta=v['ta'] or 0,
                          ta_muutos=v['muut'] or 0, ta_muutettu=v['mt'] or 0, toteuma=v['tot'] or 0, tulot=None, netto=None,
                          ta_tulot=None, kustannusarvio=v['kust'], ed_vuosien_kaytto=v['ed'], sivu=o['sivu'],
                          menetelma='teksti', taso='hanke', tarkkuus_eur=1000)
        if y == '2022' and o['name'] in ('Maununtupa kunnostus 22', 'Seudullinen Joukkoliikenne'):
            rec['huom'] = 'lähteessä kursiivilla pienhankkeiden alla, mutta ei sisälly pienhankkeiden 324 t€:n summaan; sisältyy Talonrakennus yhteensä -summaan (3 177 t€)'
            huomiot.append((y, o['sivu'], o['name'], rec['huom']))
        if not o['ok']:
            rec['huom'] = 'aritmetiikka ei täsmää lähteessä tai poiminnassa'
            huomiot.append((y, o['sivu'], o['name'], rec['huom']))
        merged.append(rec)
    fin = []
    for rec in merged:
        p_ = fin[-1] if fin else None
        if p_ and p_['hanke'] == rec['hanke'] and p_['ryhma'] == rec['ryhma'] and p_['toteuma'] is None and rec['tulot'] is None:
            rec['tulot'] = p_['tulot']; rec['ta_tulot'] = p_['ta_tulot']; rec['netto'] = (rec['toteuma'] or 0) - (rec['tulot'] or 0)
            fin[-1] = rec; continue
        fin.append(rec)
    hankkeet.extend(fin)
    # ryhmätason rivit: maanhankinta, osakkeet
    S = R['summary']
    for key, label in (('Maanhankinta', 'Maanhankinta, tonttien ja rakennusten myynti (määräraha, ei hanke-erittelyä)'),):
        k = [x for x in S if x.startswith('Maanhankinta')][0]
        m = S[k]['Menot']; t = S[k].get('Tulot (tasearvot)', {}); nt = S[k]['Netto']
        hankkeet.append(OrderedDict(vuosi=int(y), ryhma='Maanhankinta', alue=None, hanke=label, ta=m['ta'],
                                    ta_muutos=m['muut'], ta_muutettu=m['mt'], toteuma=m['tot'], tulot=-t.get('tot', 0),
                                    netto=nt['tot'], ta_tulot=-t.get('mt', 0), kustannusarvio=None, ed_vuosien_kaytto=None,
                                    sivu={'2020': 135, '2021': 154, '2022': 150}[y], menetelma='teksti', taso='ryhma',
                                    tarkkuus_eur=1000, huom='tulot = tonttien ja rakennusten myynnin tasearvot'))
    os_ = S.get('Osakkeet ja osuudet', {}).get('Osakkeet hankinnat', {})
    if os_.get('tot'):
        hankkeet.append(OrderedDict(vuosi=int(y), ryhma='Osakkeet ja osuudet', alue=None, hanke='Osakkeet ja osuudet (määräraha)',
                                    ta=os_['ta'], ta_muutos=os_['muut'], ta_muutettu=os_['mt'], toteuma=os_['tot'], tulot=None,
                                    netto=None, ta_tulot=None, kustannusarvio=None, ed_vuosien_kaytto=None,
                                    sivu={'2020': 135, '2021': 154, '2022': 150}[y], menetelma='teksti', taso='ryhma', tarkkuus_eur=1000))

# ---------------- avaimet ----------------
for h in hankkeet:
    h['avain'] = avain(h['hanke'], h['ryhma'])

# ---------------- yhteensä-tarkistukset ----------------
def ryhmasumma(y, g):
    return sum((h['toteuma'] or 0) for h in hankkeet if str(h['vuosi']) == y and h['ryhma'] == g)


def tulosumma(y, g):
    return sum((h['tulot'] or 0) for h in hankkeet if str(h['vuosi']) == y and h['ryhma'] == g)


for y in ('2020', '2021', '2022', '2023', '2024', '2025'):
    S = RAW[y]['summary']
    ry = OrderedDict(); tark = []
    if y in ('2023', '2024', '2025'):
        tot_m = -S['Yhteensä']['menot']['tot']; tot_t = S['Yhteensä']['tulot']['tot']
        for g in GROUP_A_ORDER:
            if g not in S:
                continue
            gm = -S[g]['menot'].get('tot', 0)
            gt = S[g].get('tulot', {}).get('tot', 0)
            hs = ryhmasumma(y, g); ts = tulosumma(y, g)
            n = sum(1 for h in hankkeet if str(h['vuosi']) == y and h['ryhma'] == g and h['taso'] == 'hanke')
            ry[g] = OrderedDict(toteuma_menot=gm, tulot=gt, hankerivien_summa=hs, hankerivien_tulot=ts, hankerivejä=n,
                                ero_menot=hs - gm, tarkistus=('ok' if abs(hs - gm) <= 1000 else 'ero %d €' % (hs - gm)))
        ylahde = 'yhteenvetotaulukko 2.3.1 (1 000 €)'
    else:
        Y = S['Yhteensä']; tot_m = Y['Investointimenot']['tot']; tot_t = -Y['Rahoitustuotot']['tot']
        mapping = [('Talonrakennus', 'Talonrakennus yhteensä'), ('Tiet, puistot, liikuntapaikat', 'Tiet, puistot, liikuntapaikat yhteensä'),
                   ('Liedon Vesi', 'Liedon Vesi yhteensä'), ('Irtaimisto', 'Irtaimisto'), ('Maanhankinta', None), ('Osakkeet ja osuudet', None)]
        for g, k in mapping:
            if k == 'Irtaimisto':
                gm = S['Irtain omaisuus']['Menot']['tot']; gt = -S['Irtain omaisuus']['Rahoitustuotot']['tot']
            elif k is None and g == 'Maanhankinta':
                kk = [x for x in S if x.startswith('Maanhankinta')][0]
                gm = S[kk]['Menot']['tot']; gt = -S[kk]['Tulot (tasearvot)']['tot']
            elif k is None:
                gm = S['Osakkeet ja osuudet']['Osakkeet hankinnat']['tot']; gt = 0
            else:
                kk = [x for x in S if x.startswith(k)][0]
                gm = S[kk]['Menot']['tot']; gt = -S[kk]['Tulot']['tot']
            hs = ryhmasumma(y, g); ts = tulosumma(y, g)
            n = sum(1 for h in hankkeet if str(h['vuosi']) == y and h['ryhma'] == g and h['taso'] == 'hanke')
            tol = max(1000, 500 * n)
            ry[g] = OrderedDict(toteuma_menot=gm, tulot=gt, hankerivien_summa=hs, hankerivien_tulot=ts, hankerivejä=n,
                                ero_menot=hs - gm, tarkistus=('ok' if abs(hs - gm) <= tol else 'ero %d €' % (hs - gm)))
        ylahde = 'yhteenvetotaulukko 2.3.1 (1 000 €), Talonrakennus/Tiet/Vesi: osion yhteensä-taulukko'
    kaikki_h = sum((h['toteuma'] or 0) for h in hankkeet if str(h['vuosi']) == y)
    ryhmat_sum = sum(v['toteuma_menot'] for v in ry.values())
    rl = RAHOITUS[y]
    yhteensa[y] = OrderedDict(
        ryhmat={g: v['toteuma_menot'] for g, v in ry.items()},
        ryhmat_tarkistus=ry,
        kaikki=tot_m, tulot=tot_t,
        hankerivien_summa=kaikki_h,
        rahoituslaskelma_investointimenot=rl,
        tarkistus=('ok' if abs(kaikki_h - rl) <= 2000 else 'ero %d €' % (kaikki_h - rl)) + ' (rivit vs. rahoituslaskelma)',
        tarkistus_ryhmat_vs_yhteensa=('ok' if abs(ryhmat_sum - tot_m) <= 3000 else 'ero %d €' % (ryhmat_sum - tot_m)),
        lahde=ylahde)
    if abs(kaikki_h - ryhmat_sum) <= 3000 and abs(ryhmat_sum - tot_m) > 3000:
        yhteensa[y]['selitys'] = ('hankerivit täsmäävät ryhmien yhteissummiin; ero on lähteen yhteenvetotaulukossa: ryhmien summa %d € vs. Yhteensä/Investointimenot %d € (ero %d €), jota ei ole kohdistettu millekään ryhmälle'
                                  % (ryhmat_sum, tot_m, ryhmat_sum - tot_m))

# monivuotiset hankkeet (sama avain >= 2 vuotena)
kert = defaultdict(lambda: OrderedDict())
for h in hankkeet:
    if h['taso'] == 'ryhma':
        continue
    k = h['avain']; yv = str(h['vuosi'])
    kert[k][yv] = kert[k].get(yv, 0) + (h['toteuma'] or 0)
monivuotiset = []
for k, v in kert.items():
    if len([x for x in v.values() if x]) >= 2:
        monivuotiset.append(OrderedDict(avain=k, vuodet=OrderedDict(sorted(v.items())), kertyma=sum(v.values())))
monivuotiset.sort(key=lambda x: -x['kertyma'])

doc = OrderedDict(
    kunta='lieto',
    huom_kunta='Lieto: kunta vuoteen 2024, kaupunki 2025 alkaen (tilinpäätöksissä nimitys "Liedon kaupunki" jo 2023 alkaen).',
    merkkikaytanto='menot (ta, ta_muutos, ta_muutettu, toteuma) ja tulot positiivisina euroina; ta_muutos > 0 = määrärahan korotus; netto = menot - tulot. 2020-2022 taulukot ovat 1 000 €:n tarkkuudella (tarkkuus_eur=1000) ja muunnettu euroiksi. taso="ryhma" = määrärahariivi ilman hanke-erittelyä.',
    lahteet=LAHTEET,
    menetelma_kuvaus=('PDF:t ladattu kansioon pdf/lieto; rivit poimittu skripteillä lieto_rivit.py (sanat + x-koordinaatit; 2024 tesseract-OCR, 2025 fonttikoodauksen purku), '
                      'lieto_jasenna.py (sarakkeet otsikkosanojen x-sijainnista + tarkistus ta+muutos=muutettu ja toteuma-muutettu=poikkeama) ja lieto_kokoa.py (nimikorjaukset, tulorivien yhdistäminen, '
                      'pienhankkeiden erittelyrivien poisto, ryhmätason määrärahariivit, summatarkistukset). Pienhankkeiden alakohdat (erittelyt) eivät ole omia rivejä, paitsi 2023 vesihuolto, jossa toteuma on vain erittelyssä.'),
    hankkeet=hankkeet,
    yhteensa=yhteensa,
    monivuotiset=monivuotiset,
    yleiset_huomiot=[
        '2020-2022 Liedon Vesi on oma ryhmänsä (taseyksikkö), sen investoinnit sisältyvät kunnan Investointimenot-summaan.',
        '2020 Talonrakennus: yhteenvedossa (s. 135) tulot -25 t€, osion taulukossa (s. 137) tulot 0 t€.',
        '2022 Talonrakennus yhteensä -taulukossa poikkeama -1 748 t€, laskennallisesti -1 701 t€ (lähteen virhe).',
        '2023 Kiinteistön lämmitysjärjestelmän muutos: tulot TA 35 000, toteuma 72 210, poikkeama lähteessä 42 210 (laskennallisesti 37 210).',
        '2024 yhteenvedon Menot-rivin poikkeama 714 t€ (laskennallisesti 1 214 t€); ryhmien alkuperäiset TA:t summautuvat 19 915 t€, Yhteensä 20 415 t€ -> yhteenvedosta puuttuu ilmeisesti yksi ryhmä (esim. osakkeet; TA 500 t€, toteuma 112 t€).',
        '2025 rahoitusosuudet investointimenoihin 48 t€ (rahoituslaskelma), investointiosan tulot 113 t€ (liikunta 39 + maanhankinta 74 t€); maanhankinnan tulot eivät ole rahoitusosuuksia.',
    ],
    huomiot=[dict(vuosi=int(a), sivu=b, hanke=c, huom=d) for a, b, c, d in huomiot],
)
json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for y, v in yhteensa.items():
    print(y, 'rivejä', sum(1 for h in hankkeet if str(h['vuosi']) == y), '| kaikki', v['kaikki'], '| rivisumma', v['hankerivien_summa'], '| RL', v['rahoituslaskelma_investointimenot'], '|', v['tarkistus'], '|', v['tarkistus_ryhmat_vs_yhteensa'])
    for g, t in v['ryhmat_tarkistus'].items():
        print('   ', g, t['toteuma_menot'], t['hankerivien_summa'], t['tarkistus'], 'tulot', t['tulot'], t['hankerivien_tulot'])
