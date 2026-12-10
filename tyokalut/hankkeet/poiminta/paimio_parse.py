"""Poimii Paimion tilinpäätösten luvun 2.4 Investointien toteutuminen (pdftotext -layout -tekstistä).
Käyttö: python3 -I paimio_parse.py <txt-kansio> <out.json-raaka>
"""
import sys, re, json, os

NUM = re.compile(r'-?\d{1,3}(?: \d{3})*(?:,\d+)?')
SKIP = re.compile(r'Alkuperäinen|talousarvio|Toteutunut|^\s*TA\s*$|TOTEUTUMINEN|TILINPÄÄTÖS|^\s*\d+\s*$|__|Tilinpäätöslaskelmat|^2\.4\. Investointien')
KIND = ('Menot', 'Tulot', 'Nettomeno')


def tonum(s):
    return float(s.replace(' ', '').replace(',', '.'))


def tokens(rest, offset):
    """palauttaa [(arvo, loppusarake)] ilman %-saraketta"""
    rest = re.sub(r'(-?\d+(?:,\d+)?\s?%|#JAKO/0!)\s*$', '', rest.rstrip())
    out = []
    for m in NUM.finditer(rest):
        out.append((tonum(m.group()), offset + m.end()))
    return out


def parse_year(path):
    txt = open(path, encoding='utf-8').read()
    start = txt.find('2.4. Investointien toteutuminen\n')
    end = txt.find('2.5. Rahoitusosan toteutuminen', start)
    page0 = txt[:start].count('\f') + 1
    sec = txt[start:end]
    lines = sec.split('\n')
    entries = []
    label = []
    page = page0
    cur = None
    for ln in lines:
        page_here = page
        page += ln.count('\f')
        ln = ln.replace('\f', '')
        s = ln.strip()
        if not s:
            continue
        m = re.match(r'^(Menot|Tulot|Nettomeno)\b', s)
        if m:
            k = m.group(1)
            if k == 'Menot' or cur is None or k in cur['rivit']:
                if label:
                    cur = {'label_lines': label, 'sivu': page_here, 'rivit': {}}
                    entries.append(cur)
                    label = []
                elif cur is None or k in cur['rivit']:
                    raise SystemExit(f'nimetön rivi {path}: {ln}')
            pos = ln.find(k) + len(k)
            cur['rivit'][k] = tokens(ln[pos:], pos)
            continue
        # INVESTOINTIOSA YHTEENSÄ -rivillä voi olla otsakkeen sanoja perässä
        if s.startswith('INVESTOINTIOSA YHTEENSÄ'):
            label.append('INVESTOINTIOSA YHTEENSÄ'); continue
        if SKIP.search(s):
            continue
        label.append(s)
    return page0, entries


def join_label(lines):
    out = ''
    for l in lines:
        if out.endswith('-') and l[:1].islower():
            out = out[:-1] + l
        elif out:
            out += ' ' + l
        else:
            out = l
    return out


def assign(entries):
    """täydennä vajaat rivit sarakepaikkojen avulla"""
    # kerää sarakkeiden loppupaikat sivuittain täysistä riveistä
    edges = {}
    for e in entries:
        for k, t in e['rivit'].items():
            if len(t) == 5:
                edges.setdefault(e['sivu'], []).append([p for _, p in t])
    allfull = [x for v in edges.values() for x in v]
    for e in entries:
        e['arvot'] = {}
        e['huom'] = []
        for k, t in e['rivit'].items():
            if len(t) == 5:
                vals = [v for v, _ in t]
            elif len(t) == 0:
                vals = [None] * 5
                e['huom'].append(f'{k}: rivi tyhjä lähteessä')
            else:
                ref = edges.get(e['sivu']) or allfull
                cols = [sum(r[i] for r in ref) / len(ref) for i in range(5)]
                vals = [None] * 5
                for v, p in t:
                    i = min(range(5), key=lambda j: abs(cols[j] - p))
                    if vals[i] is not None:
                        e['huom'].append(f'{k}: sarakepäättely epävarma')
                    vals[i] = v
                # tyhjä TA-muutos = 0
                if vals[1] is None and vals[0] is not None and vals[2] is not None:
                    vals[1] = 0.0
                if vals[0] is None and vals[1] is not None and vals[2] is not None:
                    vals[0] = vals[2] - vals[1]
            e['arvot'][k] = vals
            ta, mu, mt, tot, poik = vals
            if None not in (ta, mu, mt) and abs(ta + mu - mt) > 1:
                e['huom'].append(f'{k}: lähteen TA+muutos≠muutettu ({ta:.0f}+{mu:.0f}≠{mt:.0f})')
            if None not in (mt, tot, poik) and abs(mt - tot - poik) > 1.5:
                e['huom'].append(f'{k}: muutettu−toteuma≠poikkeama')
        a = e['arvot']
        if all(k in a and a[k][3] is not None for k in KIND):
            if abs(a['Menot'][3] - a['Tulot'][3] - a['Nettomeno'][3]) > 1:
                e['huom'].append('toteuma: menot−tulot≠netto')


def rahoituslaskelma(path):
    txt = open(path, encoding='utf-8').read()
    i = txt.find('2.5. Rahoitusosan toteutuminen')
    seg = txt[i:i + 6000]
    res = {}
    for key, pat in (('investointimenot', r'Investointimenot(.*)'), ('rahoitusosuudet', r'Rahoitusosuudet investointi\s?menoi[^\n]*?(\s{2}.*)')):
        m = re.search(pat, seg)
        if m:
            t = [tonum(x) for x in NUM.findall(re.sub(r'-?\d+,\d+\s?%\s*$', '', m.group(1).rstrip()))]
            res[key] = t
    return res


def main():
    d, out = sys.argv[1], sys.argv[2]
    res = {}
    for y in range(2020, 2026):
        p = os.path.join(d, f'{y}.txt')
        page0, ents = parse_year(p)
        assign(ents)
        rows = [{'label': join_label(e['label_lines']), 'sivu': e['sivu'], 'arvot': e['arvot'], 'huom': e['huom']} for e in ents]
        res[y] = {'alkusivu': page0, 'rivit': rows, 'rahoitus': rahoituslaskelma(p)}
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


main()
