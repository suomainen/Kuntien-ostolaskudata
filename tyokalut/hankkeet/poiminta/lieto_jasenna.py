"""Jäsentää rivit.json -> hankerivit (raaka). Aja: python3 -I lieto_jasenna.py rivit.json raaka.json
Sarakkeet tunnistetaan otsikkosanojen x-sijainnista + aritmetiikasta (ta+muutos=mt, toteuma-mt=poikkeama).
"""
import sys, json, re, itertools, difflib

RIV = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = sys.argv[2]

NUMW = re.compile(r'^[-–—]?\d{1,3}$|^[-–—]?\d+$')
PCTW = re.compile(r'^[-–]?\d+([,.]\d+)?\s?%$|^%$|^#DIV/0!$|^\*+$|^Ύ+$')
FOOT = re.compile(r'^\d+\)$')
MINUS = {'-', '–', '—', 'Ͳ'}


def ocrfix(t):
    # tavalliset OCR-virheet numerosarakkeissa: [0, 10), [0], O -> 0
    t2 = t.replace('[0]', '0').replace('[0', '0').replace('10)', '0').replace('(0)', '0')
    if re.fullmatch(r'[\[\(]?[0O][\]\)]?', t2):
        t2 = '0'
    return t2


def numtokens(ws, ocr=False):
    """Palauttaa (label_words, nums[(val,x0,x1)], pct_tokens)."""
    toks = []
    for w in ws:
        t = w['t'].replace('−', '-')
        if ocr:
            t = ocrfix(t)
        toks.append(dict(w, t=t))
    # oikealta: kerätään lukuja/prosentteja/alaviitteitä
    i = len(toks)
    while i > 0:
        t = toks[i - 1]['t']
        if NUMW.match(t) or PCTW.match(t) or FOOT.match(t) or t in MINUS or t in ('%', '€') or re.match(r'^[-–]?\d+([,.]\d+)?%$', t) or re.match(r'^[-–]?\d+[,.]\d+$', t):
            i -= 1
            continue
        break
    lab = toks[:i]; rest = toks[i:]
    # etuliitenumero, joka on lähellä tekstiä (esim. "laajennus 22"), kuuluu nimeen
    while lab and rest and NUMW.match(rest[0]['t']) and len(rest[0]['t'].lstrip('-')) <= 2 \
            and rest[0]['x0'] - lab[-1]['x1'] < 4.5 and not rest[0]['t'].startswith('-'):
        lab.append(rest.pop(0))
    # yhdistä tuhaterottimet
    nums = []; pcts = []
    j = 0
    while j < len(rest):
        t = rest[j]['t']
        if FOOT.match(t):
            j += 1; continue
        if PCTW.match(t) or t == '%' or re.match(r'^[-–]?\d+([,.]\d+)?%?$', t) and not NUMW.match(t):
            pcts.append(t); j += 1; continue
        if t in MINUS:
            neg = True; x0 = rest[j]['x0']; j += 1
            if j >= len(rest) or not NUMW.match(rest[j]['t']):
                continue
            t = rest[j]['t']
        else:
            neg = False; x0 = rest[j]['x0']
        if not NUMW.match(t):
            j += 1; continue
        if j + 1 < len(rest) and rest[j + 1]['t'] == '%':
            pcts.append(t + '%'); j += 2; continue
        s = t; x1 = rest[j]['x1']; h = rest[j].get('h', 8)
        j += 1
        while j < len(rest) and re.fullmatch(r'\d{3}', rest[j]['t']) and rest[j]['x0'] - x1 < max(3.6, 0.42 * h):
            # seuraava 3-numeroinen ryhmä kuuluu samaan lukuun, ellei sen perässä ole prosenttia
            # (prosenttiluku on aina oma sarakkeensa)
            if j + 1 < len(rest) and rest[j + 1]['t'] in ('%',):
                break
            s += rest[j]['t']; x1 = rest[j]['x1']; j += 1
        v = int(s.replace('–', '-').replace('—', '-'))
        if neg:
            v = -abs(v)
        nums.append((v, x0, x1))
    return [w['t'] for w in lab], nums, pcts, (lab[0]['x0'] if lab else None)


HDR = {
    'ta': ['alkuperäinen', 'lkuperäinen', 'alkuperäin', 'lkuperäi-'],
    'tot': ['toteuma', 'toteu', 'toteutuma'],
    'poik': ['poikkeama', 'poikk.', 'poikke', 'poikk'],
    'mt': ['jälkeen'],
    'muut': ['muutokset', 'muutokse', 'tokset', 'vio-muu-'],
    'kust': ['kustannus-', 'kustannu'],
    'ed': ['ed.', 'käyttö', 'vuosien', 'vuosie'],
}


def hmatch(t, key, fuzzy=False):
    t = t.lower().strip(':;,')
    for c in HDR[key]:
        if t == c or (key in ('ta', 'kust') and len(t) > 3 and t.startswith(c)):
            return True
        if fuzzy and len(t) >= 5 and difflib.SequenceMatcher(None, t, c).ratio() > 0.72:
            return True
    return False


def header_anchors(block, ocr):
    """block: lista otsikkorivejä (sanat). Palauttaa {sarake: x-keskipiste}."""
    words = [w for l in block for w in l['w']]
    a = {}
    def cx(w): return (w['x0'] + w['x1']) / 2
    for key in ('ta', 'tot', 'poik'):
        c = [w for w in words if hmatch(w['t'], key, ocr)]
        if c:
            a[key] = min(cx(w) for w in c)
    c = [w for w in words if hmatch(w['t'], 'mt', ocr)]
    if c:
        a['mt'] = c[0]['x0'] / 2 + c[0]['x1'] / 2
    if 'ta' in a and 'mt' in a:
        c = [w for w in words if hmatch(w['t'], 'muut', ocr) and a['ta'] < cx(w) < a['mt']]
        if c:
            a['muut'] = cx(c[0])
        else:
            a['muut'] = (a['ta'] + a['mt']) / 2
    if 'ta' in a:
        c = [w for w in words if hmatch(w['t'], 'kust', ocr) and cx(w) < a['ta'] - 20]
        if c:
            a['kust'] = cx(c[0])
        c = [w for w in words if hmatch(w['t'], 'ed', ocr) and a.get('kust', 0) + 10 < cx(w) < a['ta'] - 10]
        if c:
            a['ed'] = sum(cx(w) for w in c) / len(c)
    return a


HFRAG = {'et', '31.12.', 's-', 'o', 't', 'n jälkeen', 'en', 'muutoks', 'io', 'ma', 'sen', 'e', 'n'}


def is_header_line(l, ocr):
    ws = l['w']
    if ' '.join(w['t'] for w in ws).strip() in HFRAG:
        return True
    n = sum(1 for w in ws for k in ('ta', 'tot', 'poik', 'mt') if hmatch(w['t'], k, ocr))
    t = ' '.join(w['t'] for w in ws).lower()
    if 'yhteensä' in t and not re.search(r'\d', t) and len(t) < 60:
        return True
    return n >= 1 or 'talousarvio' in t or 'talousar-' in t or 'talousarv' in t


def solve(nums, anchors, schema, tol, ocr=False):
    """Sijoittaa luvut sarakkeisiin. Palauttaa (dict, virheet, x-kustannus)."""
    n = len(nums)
    best = None
    if n > len(schema):
        nums = nums[:len(schema)]; n = len(nums)
    for pos in itertools.combinations(range(len(schema)), n):
        d = {schema[p]: nums[i][0] for i, p in enumerate(pos)}
        g = lambda k: d.get(k, 0)
        fails = 0
        if abs(g('ta') + g('muut') - g('mt')) > tol:
            fails += 1
        if 'poik' in d or 'tot' in d:
            if 'poik' in d and abs(g('tot') - g('mt') - g('poik')) > tol:
                fails += 1
        cost = 0.0
        for i, p in enumerate(pos):
            k = schema[p]
            if k in anchors:
                xc = (nums[i][1] + nums[i][2]) / 2
                cost += min(abs(xc - anchors[k]), abs(nums[i][2] - anchors[k]))
            else:
                cost += 40
        key = (fails, cost)
        if best is None or key < best[0]:
            best = (key, d)
    return best[1], best[0][0], best[0][1]


SKIPLINE = re.compile(r'^(Tilinpäätös 20\d\d|LIETO|\d{1,3}|Talousarvion toteutuminen|Tilinpäätös 20\d\d Talousarvion toteutuminen)$')
AREAS = {'Keskusta', 'Loukinainen', 'Ilmarinen', 'Asema', 'Avanti', 'Koko kunnan alue', 'Valaistus',
         'Puistot ja leikkipaikat', 'Asfaltointi', 'Hulevesi', 'Littoinen', 'Tarvasjoki', 'Irtain omaisuus',
         'Maa- ja vesialueet', 'Saukonoja', 'Liikunta', 'TEKNINEN LAUTAKUNTA', 'Talonrakennus'}
GROUPS_A = {'RAKENNUKSET': 'Rakennukset', 'R K NNUKS T': 'Rakennukset', 'INFRA': 'Infra', 'INFR': 'Infra',
            'VESI': 'Vesi', 'V SI': 'Vesi', 'LIIKUNTA': 'Liikunta', 'LIIKUNT': 'Liikunta',
            'IRTAIMISTO': 'Irtaimisto', 'IRT IMISTO': 'Irtaimisto', 'MAANHANKINTA': 'Maanhankinta',
            'M NH NKINT': 'Maanhankinta', 'OSAKKEET JA OSUUDET': 'Osakkeet ja osuudet'}


def joinname(parts):
    s = ''
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if not s:
            s = p; continue
        m = re.search(r'(\w+)-$', s)
        if m and p[0].islower() and len(m.group(1)) > 3 and not m.group(1).isupper():
            s = s[:-1] + p          # tavutus
        elif m and p[0].islower() and m.group(1).lower() not in ('led', 'lvi', 'iv', 'vj', 'kt', 'jv'):
            s = s[:-1] + p          # lyhyt tavu (esim. uu- + siminen)
        elif s.endswith('-') and not s.endswith(' -') and p[0].islower():
            s = s + p               # esim. led- + valaistukset -> led-valaistukset
        else:
            s = s + ' ' + p
    return re.sub(r'\s+', ' ', s)


def parse_A(year, lines, ocr):
    """2023-2025: nimi + Menot/Tulot/Netto -rivit, euroina; yhteenveto t€."""
    schema = ['ta', 'muut', 'mt', 'tot', 'poik']
    rows = []; summary = {}; issues = []
    anchors = {}; hdrblock = []; section = 'yht'; group = None; buf = []; cur = None
    sumgroup = None
    for l in lines:
        txt = ' '.join(w['t'] for w in l['w']).strip()
        if SKIPLINE.match(txt) or 'LIETO' in txt:
            continue
        if re.match(r'^2\.3\.2', txt):
            section = 'hank'; buf = []; continue
        if re.match(r'^2\.4', txt):
            break
        lab, nums, pcts, lx0 = numtokens(l['w'], ocr)
        labt = ' '.join(lab)
        if not nums and is_header_line(l, ocr) and not re.match(r'^(Menot|Tulot|Netto)', labt):
            hdrblock.append(l); anchors = header_anchors(hdrblock, ocr) or anchors; buf = []
            continue
        hdrblock = []
        lab0 = lab[0] if lab else ''
        if lab0 in ('Menot', 'Tulot', 'Netto') and nums:
            d, fails, cost = solve(nums, anchors, schema, 2 if section == 'hank' else 1, ocr)
            if section == 'yht':
                g = sumgroup or 'Yhteensä'
                summary.setdefault(g, {})[lab0.lower()] = {k: v * 1000 for k, v in d.items()}
                if fails:
                    issues.append((year, l['s'], g, lab0, 'yhteenveto: aritmetiikka ei täsmää', nums))
                continue
            if buf:
                cur = {'vuosi': year, 'ryhma': group, 'hanke': joinname(buf), 'sivu': l['s'], 'rivit': {}}
                rows.append(cur); buf = []
            if cur is None:
                issues.append((year, l['s'], None, lab0, 'rivi ilman hanketta', nums)); continue
            if lab0.lower() in cur['rivit']:
                issues.append((year, l['s'], cur['hanke'], lab0, 'TOISTUVA RIVI (nimi puuttuu?)', [n[0] for n in nums]))
            cur['rivit'][lab0.lower()] = {'arvot': d, 'tarkistus_ok': fails == 0, 'raaka': [n[0] for n in nums]}
            if fails:
                issues.append((year, l['s'], cur['hanke'], lab0, 'aritmetiikka ei täsmää', [n[0] for n in nums]))
            continue
        if lab0 in ('Menot', 'Tulot', 'Netto') and not nums:
            continue  # tyhjä Tulot-rivi
        if txt in GROUPS_A or txt.upper() in GROUPS_A and txt.isupper():
            g = GROUPS_A.get(txt, GROUPS_A.get(txt.upper()))
            if section == 'yht':
                sumgroup = g
            else:
                group = g
            buf = []; continue
        if section == 'yht':
            if txt.startswith('Investoinnit'):
                sumgroup = 'Yhteensä'
            continue
        if nums:   # esim. pienhankkeiden erittelyrivit -> ei hankerivejä
            buf = []; cur = None; continue
        if txt.startswith('(') and 'yhteensä' in txt:
            buf = []; continue
        if len(txt) <= 3:      # OCR-roska (esim. 'Sf')
            continue
        buf.append(txt)
        if len(buf) > 4:
            buf = buf[-4:]
    return rows, summary, issues


def parse_B(year, lines):
    """2020-2022: hankerivit t€, kustannusarvio + ed. vuosien käyttö -sarakkeet."""
    schemaB = ['kust', 'ed', 'ta', 'muut', 'mt', 'tot', 'poik']
    schemaS = ['ta', 'muut', 'mt', 'tot', 'poik']
    rows = []; summary = {}; issues = []
    anchors = {}; hdrblock = []; section = None; buf = []; alue = None
    tablename = None; after_total = False; last_data = False
    for l in lines:
        txt = ' '.join(w['t'] for w in l['w']).strip()
        if SKIPLINE.match(txt) or txt.startswith('Tilinpäätös 20'):
            continue
        m = re.match(r'^2\.3\.(\d)\s*(.*)$', txt)
        if m:
            section = m.group(2).strip() if m.group(1) != '1' else 'yht'; after_total = False; tablename = None
            buf = []; alue = None; continue
        if re.match(r'^2\.4', txt):
            break
        if re.match(r'^\d+\)\s', txt) or re.match(r'^\d+\s{1,3}[A-ZÄÖ]', txt):
            buf = []; continue   # alaviitteet
        lab, nums, pcts, lx0 = numtokens(l['w'])
        labt = ' '.join(lab)
        if not nums and is_header_line(l, False) and not labt.startswith(('Menot', 'Tulot', 'Netto')):
            if last_data:
                tablename = None; last_data = False
            hdrblock.append(l); anchors = header_anchors(hdrblock, False) or anchors; after_total = False
            # taulukon nimi (esim. 'Talonrakennus yhteensä', 'Liedon Vesi (ml.irtain)')
            tl = re.sub(r'\s*(Alkuperäin\w*|Talousarv\w*-?|muutosten|Toteu\w*|Poikk\w*|Kustannu\w*|Ed\.|vuosie\w*|arvio ja.*|€|%|1 000).*$', '', txt).strip()
            if tl and not tl.lower().startswith(('talousarv', 'alkuper', 'muutos', 'jälkeen', 'n jälkeen', 'io', 'o-', 'en ', 'en', 'sen', 'et', 's-', 'muutoks', 'käyttö', 'kustannusarv', 'ta käytetty', '31.12', 'viosta', 'arviost')):
                tablename = (tablename + ' ' + tl) if hdrblock[:-1] and tablename else tl
            if len(hdrblock) == 1 and not tl:
                tablename = None
            if 'yhteensä' in txt.lower() or txt.startswith('Yhteensä'):
                m2 = re.match(r'^(.*?yhteensä|Yhteensä)', txt, re.I)
                tablename = m2.group(1)
            buf = [] if len(hdrblock) == 1 else buf
            continue
        hdrblock_was = bool(hdrblock)
        hdrblock = []
        if hdrblock_was and tablename is None:
            pass
        if not nums:
            if txt in AREAS:
                alue = txt; buf = []; continue
            buf.append(txt); buf = buf[-4:]
            continue
        # summataulukot: yhteenveto-osio tai 'yhteensä'-taulukko
        last_data = True
        istotal = section == 'yht' or (tablename and ('yhteensä' in tablename.lower() or tablename.startswith('Yhteensä')))
        if istotal:
            d, fails, cost = solve(nums, anchors, schemaS, 1)
            tn = tablename or section
            summary.setdefault(tn, {})[labt] = {k: v * 1000 for k, v in d.items()}
            if fails:
                issues.append((year, l['s'], tn, labt, 'yhteenveto: aritmetiikka ei täsmää', [n[0] for n in nums]))
            buf = []; continue
        own = labt.strip()
        if after_total:
            continue
        if 'yhteensä' in own.lower():
            d, fails, cost = solve(nums, anchors, schemaS, 1)
            summary.setdefault(section, {})[own] = {k: v * 1000 for k, v in d.items()}
            after_total = True; buf = []; continue
        d, fails, cost = solve(nums, anchors, schemaB, 1)
        tyyppi = 'menot'
        if own in ('Menot', 'Tulot') and not buf and rows:
            name = rows[-1]['hanke']; tyyppi = own.lower()
        elif own in ('Menot', 'Tulot'):
            name = joinname(buf); tyyppi = own.lower()
        elif buf and re.search(r'[/,\-]$', buf[-1]):
            name = joinname(buf + [own])
        elif not own or own[0].islower() or own[0] in '(0123456789':
            name = joinname(buf + [own])
        else:
            if buf and not alue:
                alue = joinname(buf)
            name = own
        buf = []
        name = re.sub(r'^31\.12\.\s*', '', name)
        rec = {'vuosi': year, 'ryhma': section, 'alue': alue, 'hanke': name, 'sivu': l['s'], 'tyyppi': tyyppi,
               'arvot': {k: v * 1000 for k, v in d.items()}, 'tarkistus_ok': fails == 0,
               'raaka': [n[0] for n in nums], 'n': len(nums)}
        rows.append(rec)
        if fails:
            issues.append((year, l['s'], name, tyyppi, 'aritmetiikka ei täsmää', [n[0] for n in nums]))
    return rows, summary, issues


out = {}
for y in sorted(RIV):
    yi = int(y)
    if yi >= 2023:
        r, s, i = parse_A(yi, RIV[y], ocr=(yi == 2024))
    else:
        r, s, i = parse_B(yi, RIV[y])
    out[y] = {'rows': r, 'summary': s, 'issues': i}
    print(y, 'rivejä', len(r), 'ongelmia', len(i))
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
