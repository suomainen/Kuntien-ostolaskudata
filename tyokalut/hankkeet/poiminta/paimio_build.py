"""Rakentaa paimio.json raakapoiminnasta. Käyttö: python3 -I paimio_build.py raw.json txtkansio out.json"""
import sys, json, re, os, unicodedata

raw = json.load(open(sys.argv[1], encoding='utf-8'))
TXT = sys.argv[2]
OUT = sys.argv[3]

URL = {
    '2025': 'https://www.paimio.fi/uploads/2026/06/362b2c88-tilinpaatos-ja-toimintakertomus-2025-paimion-kaupunki.pdf',
    '2024': 'https://www.paimio.fi/uploads/2025/05/040434f9-tilinpaatoskirja-2024.pdf',
    '2023': 'https://www.paimio.fi/uploads/2024/06/2ba83380-tilinpaatoskirja-2023.pdf',
    '2022': 'https://www.paimio.fi/uploads/2023/08/78979b7a-tilinpaatos-2022.pdf',
    '2021': 'https://www.paimio.fi/uploads/2022/06/14d436c1-tilinpaatos-2021.pdf',
    '2020': 'https://www.paimio.fi/uploads/2022/03/7b1da7f1-tilinpaatoskirja-2020.pdf',
}
NUM = re.compile(r'-?\d{1,3}(?: \d{3})*(?:,\d+)?')
LTK = re.compile(r'^(\d{2}) ([A-ZÄÖÅ][A-ZÄÖÅ\- ]*?)( YHTEENSÄ)?(?: (\d{4} .*|(?:UUSINVESTOINNIT|KORVAUSINVESTOINNIT|LAAJENNUSINVESTOINNIT)))?$')
TILI = re.compile(r'^(\d{4}) (.+?)(?: ((?:UUSINVESTOINNIT|KORVAUSINVESTOINNIT|LAAJENNUSINVESTOINNIT)))?$')
LAJI = re.compile(r"^(UUSINVESTOINNIT|KORVAUSINVESTOINNIT|LAAJENNUSINVESTOINNIT)$")


def slug(s):
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def r2(x):
    return None if x is None else round(x, 2)


def rahoituslaskelma(y):
    t = open(os.path.join(TXT, f'{y}.txt'), encoding='utf-8').read()
    i = t.find('2.4. Investointien toteutuminen\n')
    j = t.find('\n2.5. Rahoitusosan toteutuminen', i)
    # 3.2 rahoituslaskelma: ensimmäinen 'Investointimenot' 2.5-taulukon jälkeen, jossa vain toteumasarakkeet
    occ = [m.start() for m in re.finditer(r'Investointimenot', t[j:])]
    res = {}
    for o in occ[1:2]:
        seg = t[j + o:j + o + 400].split('\n')
        res['investointimenot'] = -float(NUM.findall(seg[0])[0].replace(' ', '').replace(',', '.'))
        rr = [l for l in seg[1:4] if 'Rahoitusosuudet' in l]
        if rr:
            res['rahoitusosuudet'] = float(NUM.findall(rr[0].split('menoihin')[-1])[0].replace(' ', '').replace(',', '.'))
    return res


hankkeet, valisummat, yhteensa, epavarmat = [], [], {}, []
for y, v in raw.items():
    yi = int(y)
    ents = []
    ltk = tili = laji = None
    for r in v['rivit']:
        lab = r['label']
        e = {'r': r, 'lab': lab}
        if lab == 'INVESTOINTIOSA YHTEENSÄ':
            e.update(kind='kaikki', level=0); ents.append(e); continue
        m = LTK.match(lab)
        rest = lab
        if m:
            ltk = f'{m.group(1)} {m.group(2).strip()}'
            tili = laji = None
            rest = m.group(4) or ''
            if m.group(3):
                e.update(kind='ltk_yht', ltk=ltk, level=0)
                if rest:  # lautakunnalla vain yksi rivi: sama rivi on myös poimittava määrärahariivi
                    e['leaf_name'] = rest
                ents.append(e); continue
        mt = TILI.match(rest)
        if mt:
            code = mt.group(1)
            if code == '8460':
                code = '9460'; epavarmat.append({'vuosi': yi, 'sivu': r['sivu'], 'syy': 'Tiliryhmän koodi lähteessä 8460, tulkittu 9460 (IRTAIN OMAISUUS, tekninen lautakunta) - ilmeinen kirjoitusvirhe'})
            tili = f'{code} {mt.group(2)}'
            laji = mt.group(3)
            e.update(kind='tili', ltk=ltk, tili=tili, laji=laji, level=1)
        elif LAJI.match(rest):
            laji = rest
            e.update(kind='laji', ltk=ltk, tili=tili, laji=laji, level=2)
        else:
            e.update(kind='kohde', ltk=ltk, tili=tili, laji=laji, level=3)
        ents.append(e)
    # lehtirivit
    for i, e in enumerate(ents):
        nxt = ents[i + 1] if i + 1 < len(ents) else None
        if e['kind'] in ('tili', 'laji', 'kohde'):
            e['leaf'] = not (nxt and nxt['kind'] in ('tili', 'laji', 'kohde') and nxt['level'] > e['level'])
        elif e['kind'] == 'ltk_yht':
            e['leaf'] = 'leaf_name' in e
        else:
            e['leaf'] = False
    # lapset tarkistuksia varten
    for i, e in enumerate(ents):
        e['children'] = []
        if e['kind'] in ('tili', 'laji', 'kohde'):
            for f in ents[i + 1:]:
                if f['kind'] not in ('tili', 'laji', 'kohde') or f['level'] <= e['level']:
                    break
                if not e['children'] or f['level'] == e['children'][0]['level']:
                    if not e['children'] or f['level'] == min(c['level'] for c in e['children']):
                        e['children'].append(f)
    # lautakunnan tilirivit
    def vals(e, k):
        return e['r']['arvot'].get(k, [None] * 5)

    def rec(e, name):
        a = e['r']['arvot']
        me, tu, ne = vals(e, 'Menot'), vals(e, 'Tulot'), vals(e, 'Nettomeno')
        huom = list(e['r']['huom'])
        if tu[3] is None and me[3] is not None and ne[3] is not None and abs(me[3] - ne[3]) < 0.01:
            huom.append('Tulot-toteuma tyhjä lähteessä, tulkittu 0 (netto = menot)')
            tu = tu[:3] + [0.0] + tu[4:]
        d = {
            'vuosi': yi,
            'lautakunta': e.get('ltk'),
            'ryhma': e.get('tili') or e.get('ltk'),
            'laji': (e.get('laji') or '').capitalize() or None,
            'hanke': name,
            'tyyppi': 'hanke' if e['kind'] == 'kohde' and re.match(r'^\d{3} ', name) else 'maararaha',
            'ta': r2(me[0]), 'ta_muutos': r2(me[1]), 'ta_muutettu': r2(me[2]), 'toteuma': r2(me[3]),
            'tulot_ta_muutettu': r2(tu[2]), 'tulot': r2(tu[3]),
            'netto_ta_muutettu': r2(ne[2]), 'netto': r2(ne[3]),
            'kustannusarvio': None, 'valmistuminen': None,
            'sivu': e['r']['sivu'],
        }
        if huom:
            d['huom'] = huom
        return d

    for e in ents:
        if e['leaf']:
            if e['kind'] == 'ltk_yht':
                name = e['leaf_name']
            elif e['kind'] == 'tili':
                name = e['tili'] + (' ' + e['laji'] if e['laji'] else '')
            elif e['kind'] == 'laji':
                name = e['laji']
            else:
                name = e['lab']
            d = rec(e, name)
            if e['kind'] == 'ltk_yht':
                d['ryhma'] = e['ltk']
                d['huom'] = d.get('huom', []) + ['lautakunnan ainoa rivi = lautakunnan yhteensä-rivi']
                m4 = re.match(r'^(\d{4}) (.+)$', name)
                if m4:
                    d['ryhma'] = name; d['laji'] = None
                else:
                    d['laji'] = name.capitalize()
            # avain
            if d['tyyppi'] == 'hanke':
                d['avain'] = slug(re.sub(r'^\d{3} ', '', name))
            else:
                base = d['ryhma'] if re.match(r'^\d{4}', d['ryhma'] or '') else (d['lautakunta'] or '')
                if not re.match(r'^\d{4}', base):
                    base = re.sub(r'^\d{2} ', '', base)
                parts = [base] + ([d['laji']] if d['laji'] else []) + ([name] if e['kind'] == 'kohde' else [])
                d['avain'] = slug(' '.join(parts))
            mr = re.match(r'^(\d{4})', d['ryhma'] or '')
            d['avain_ryhma'] = mr.group(1) if mr else slug(re.sub(r'^\d{2} ', '', d['ryhma'] or ''))
            hankkeet.append(d)
        else:
            nm = e['lab']
            valisummat.append({**rec(e, nm), 'taso': e['kind']})

    # tarkistukset
    tark = []
    def tot(e, k=3, kk='Menot'):
        x = vals(e, kk)[k]
        return x
    for e in ents:
        if e['children']:
            for kk in ('Menot', 'Tulot'):
                for k, nm in ((0, 'TA'), (2, 'muutettu TA'), (3, 'toteuma')):
                    s = sum((tot(c, k, kk) or 0) for c in e['children'])
                    p = tot(e, k, kk)
                    if p is not None and abs(s - p) > 1:
                        tark.append(f"{e['lab']} {kk} {nm}: alarivit {s:,.2f} vs rivi {p:,.2f} (ero {s - p:,.2f})".replace(',', ' '))
    ltk_tot = {}
    cur_ltk = None
    sums = {}
    for e in ents:
        if e['kind'] == 'tili':
            sums.setdefault(e['ltk'], [0, 0])
            sums[e['ltk']][0] += vals(e, 'Menot')[3] or 0
            sums[e['ltk']][1] += vals(e, 'Tulot')[3] or 0
        if e['kind'] == 'ltk_yht':
            me = vals(e, 'Menot')[3]; tu = vals(e, 'Tulot')[3]
            ltk_tot[e['ltk']] = me
            if e['ltk'] in sums:
                if abs(sums[e['ltk']][0] - me) > 1:
                    tark.append(f"{e['ltk']} menot: tiliryhmät {sums[e['ltk']][0]:.2f} vs yhteensä {me:.2f}")
                if abs(sums[e['ltk']][1] - (tu or 0)) > 1:
                    tark.append(f"{e['ltk']} tulot: tiliryhmät {sums[e['ltk']][1]:.2f} vs yhteensä {tu:.2f}")
    leaf_sum = sum(h['toteuma'] or 0 for h in hankkeet if h['vuosi'] == yi)
    leaf_tulot = sum(h['tulot'] or 0 for h in hankkeet if h['vuosi'] == yi)
    kaikki_e = [e for e in ents if e['kind'] == 'kaikki'][0]
    kaikki = vals(kaikki_e, 'Menot')[3]
    kaikki_tulot = vals(kaikki_e, 'Tulot')[3]
    ltk_sum = sum(v_ for v_ in ltk_tot.values() if v_ is not None)
    if kaikki is None:
        tark.append(f'INVESTOINTIOSA YHTEENSÄ -rivin Menot-rivi tyhjä lähteessä; kaikki yhteensä laskettu lautakuntien summana {ltk_sum:.2f}')
        epavarmat.append({'vuosi': yi, 'sivu': kaikki_e['r']['sivu'], 'syy': 'INVESTOINTIOSA YHTEENSÄ: Menot-rivillä ei lukuja lähteessä'})
        kaikki_lahde = None
        kaikki = round(ltk_sum, 2)
    else:
        kaikki_lahde = kaikki
        if abs(ltk_sum - kaikki) > 1:
            tark.append(f'lautakunnat yhteensä {ltk_sum:.2f} vs investointiosa {kaikki:.2f}')
    if abs(leaf_sum - kaikki) > 1:
        tark.append(f'poimitut rivit yhteensä {leaf_sum:.2f} vs kaikki {kaikki:.2f} (ero {leaf_sum - kaikki:.2f})')
    rl = rahoituslaskelma(y)
    ero_rl = round(kaikki - rl['investointimenot'], 2) if 'investointimenot' in rl else None
    tl = [e for e in ents if e['kind'] == 'ltk_yht' and e['ltk'].startswith('38')][0]
    tl_tulot = vals(tl, 'Tulot')[3]
    tark_txt = []
    tark_txt.append('ryhmäsummat ok' if not tark else 'ryhmäsummissa eroja')
    tark_txt.append('rahoituslaskelma ok' if ero_rl is not None and abs(ero_rl) <= 1 else f'ero rahoituslaskelmaan {ero_rl:+.2f} €')
    for e in ents:
        for h in e['r']['huom']:
            if 'lähteen' in h:
                epavarmat.append({'vuosi': yi, 'sivu': e['r']['sivu'], 'syy': f"{e['lab']}: {h}"})
    if ero_rl is not None and abs(ero_rl) > 1:
        epavarmat.append({'vuosi': yi, 'sivu': kaikki_e['r']['sivu'], 'syy': f'Investointiosan menot {kaikki:.2f} vs rahoituslaskelman investointimenot {rl["investointimenot"]:.2f} (ero {ero_rl:+.2f} €); erotusta ei selitetä investointiosassa'})
    if 'rahoitusosuudet' in rl and tl_tulot is not None and abs(rl['rahoitusosuudet'] - tl_tulot) > 1:
        epavarmat.append({'vuosi': yi, 'sivu': tl['r']['sivu'], 'syy': f'Rahoituslaskelman rahoitusosuudet {rl["rahoitusosuudet"]:.2f} ≠ teknisen ltk:n investointitulot {tl_tulot:.2f}; tulojen jako rahoitusosuuksiin/luovutustuloihin ei näy investointiosasta'})
    yhteensa[y] = {
        'ryhmat': {k: r2(v_) for k, v_ in ltk_tot.items()},
        'tiliryhmat': {f"{e['ltk']} / {e['tili']}": r2(vals(e, 'Menot')[3]) for e in ents if e['kind'] == 'tili'},
        'kaikki': r2(kaikki), 'kaikki_lahteessa': r2(kaikki_lahde),
        'tulot_kaikki': r2(kaikki_tulot),
        'poimitut_rivit_summa': r2(leaf_sum), 'poimitut_tulot_summa': r2(leaf_tulot),
        'rahoituslaskelma_investointimenot': rl.get('investointimenot'),
        'rahoituslaskelma_rahoitusosuudet': rl.get('rahoitusosuudet'),
        'teknisen_ltk_tulot': r2(tl_tulot),
        'tarkistus': '; '.join(tark_txt),
        'tarkistus_erot': tark,
    }

out = {
    'kunta': 'paimio',
    'kuvaus': ('Paimion tilinpäätösten luku 2.4 Investointien toteutuminen. Lähde raportoi investoinnit sitovalla tasolla '
               '(lautakunta / tiliryhmä 9xxx / investointilaji); nimettyjä hankkeita on vain yksi (128 Vistan koulun peruskorjaus). '
               "'hankkeet' = hienoimman tason rivit (tyyppi 'hanke' = nimetty hanke, 'maararaha' = tiliryhmä/investointilaji-määräraha); "
               "'valisummat' = ylemmät summarivit. ta/ta_muutos/ta_muutettu/toteuma = menot, tulot/netto = toteuma. "
               'Kustannusarvio- ja valmistumistietoja ei taulukoissa ole. sivu = PDF-sivu (1-pohjainen).'),
    'lahteet': {y: {'url': URL[y], 'sivut': f"{raw[y]['alkusivu']}-{max(r['sivu'] for r in raw[y]['rivit'])}"} for y in sorted(raw)},
    'hankkeet': hankkeet,
    'valisummat': valisummat,
    'yhteensa': yhteensa,
    'epavarmat': epavarmat,
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
