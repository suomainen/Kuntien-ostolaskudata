"""Poimii Liedon tilinpäätösten investointiosan sivuilta rivit (sanat + x-koordinaatit).
Aja: python3 -I lieto_rivit.py <pdf-kansio> <ocr-kansio> <ulos.json>
Lähteet: teksti (pdfplumber) 2020-2023, 2025 (fonttikoodaus puretaan), OCR (tesseract TSV) 2024.
"""
import sys, json, csv, os
import pdfplumber

PDFDIR, OCRDIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

SIVUT = {  # investointiosan toteutumisvertailun sivut (1-pohjainen), tarkistettu otsikoista
    2020: (135, 141), 2021: (154, 162), 2022: (149, 155), 2023: (128, 137),
    2024: (130, 139), 2025: (133, 145),
}

# 2025: Calibri-fontin glyyfi-id:t on kirjoitettu Unicode-merkeiksi. Puretaan kartalla.
# Isot kirjaimet A,B,C,D,E,G (glyyfi-id < 32) putoavat tekstikerroksesta kokonaan pois.
DEC = {
    'Ă': 'a', 'Ě': 'd', 'Ğ': 'e', 'Ĩ': 'f', 'Ő': 'g', 'Ś': 'h', 'ŝ': 'i', 'ũ': 'j', 'Ŭ': 'k',
    'ů': 'l', 'ŵ': 'm', 'Ŷ': 'n', 'Ž': 'o', 'Ɖ': 'p', 'ƌ': 'r', 'Ɛ': 's', 'ƚ': 't', 'Ƶ': 'u',
    'ǀ': 'v', 'Ǉ': 'y', 'ć': 'ä', 'Ƃ': 'ö',
    '&': 'F', ',': 'H', '/': 'I', ':': 'J', '<': 'K', '>': 'L', 'D': 'M', 'E': 'N', 'K': 'O',
    'W': 'P', 'Z': 'R', '^': 'S', 'd': 'T', 'h': 'U', 's': 'V', 'z': 'Y',
    '͕': ',', '͖': ';', '͗': ':', '͘': '.', 'ͬ': '/', 'Ͳ': '-', '\u037e': '(', 'Ϳ': ')', 'Φ': '€',
    'й': '%', 'н': '–', '\xa0': ' ',
}
for i in range(10):
    DEC[chr(0x3EC + i)] = str(i)
# lisämerkit, joita voi esiintyä muilla sivuilla
DEC.update({'Ϭ': '0'})


def dec(s):
    return ''.join(DEC.get(c, c if ord(c) < 0x80 and c.isdigit() else ('?' if ord(c) >= 0x80 else c)) for c in s)


def chars_to_words(chars):
    # oma sananmuodostus (2022: osa sivuista pilkkoutuu pdfplumberilla merkeiksi)
    rows = []
    for c in sorted(chars, key=lambda c: (round(c['top']), c['x0'])):
        for r in rows:
            if abs(r[0] - c['top']) < 2:
                r[1].append(c); break
        else:
            rows.append([c['top'], [c]])
    ws = []
    for top, cs in rows:
        cs.sort(key=lambda c: c['x0'])
        cur = None
        for c in cs:
            if c['text'].isspace():
                cur = None; continue
            if cur and c['x0'] - cur['x1'] < 1.2:
                cur['text'] += c['text']; cur['x1'] = c['x1']; cur['bottom'] = max(cur['bottom'], c['bottom'])
            else:
                cur = {'text': c['text'], 'x0': c['x0'], 'x1': c['x1'], 'top': top, 'bottom': c['bottom']}
                ws.append(cur)
    return ws


def words_pdf(path, a, b, decode=False, XT=1.5):
    out = []
    with pdfplumber.open(path) as pdf:
        for pn in range(a, b + 1):
            p = pdf.pages[pn - 1]
            if XT == 'chars':
                ws = chars_to_words(p.chars)
            else:
                ws = p.extract_words(keep_blank_chars=False, use_text_flow=False, x_tolerance=XT)
            for w in ws:
                t = w['text']
                if decode:
                    t = ''.join(DEC.get(c, c) for c in t)
                out.append({'s': pn, 't': t, 'x0': round(w['x0'], 1), 'x1': round(w['x1'], 1),
                            'top': round(w['top'], 1), 'h': round(w['bottom'] - w['top'], 1)})
    return out


def words_ocr(a, b):
    out = []
    for pn in range(a, b + 1):
        f = os.path.join(OCRDIR, 'p-%d.tsv' % pn)
        with open(f, encoding='utf-8') as fh:
            r = csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE)
            for row in r:
                if row['level'] != '5' or not row['text'].strip():
                    continue
                x0 = int(row['left']); w = int(row['width']); top = int(row['top']); h = int(row['height'])
                # 300 dpi -> pt (72/300)
                k = 72 / 300
                out.append({'s': pn, 't': row['text'], 'x0': round(x0 * k, 1), 'x1': round((x0 + w) * k, 1),
                            'top': round(top * k, 1), 'h': round(h * k, 1),
                            'conf': float(row['conf']),
                            'line': (row['block_num'], row['par_num'], row['line_num'])})
    return out


def to_lines(ws, ocr=False):
    lines = []
    if ocr:
        key = {}
        for w in ws:
            k = (w['s'],) + w['line']
            key.setdefault(k, []).append(w)
        for k, v in key.items():
            v.sort(key=lambda w: w['x0'])
            lines.append({'s': k[0], 'top': min(w['top'] for w in v), 'w': v})
    else:
        ws = sorted(ws, key=lambda w: (w['s'], w['top'], w['x0']))
        for w in ws:
            if lines and lines[-1]['s'] == w['s'] and abs(lines[-1]['top'] - w['top']) < 3:
                lines[-1]['w'].append(w)
            else:
                lines.append({'s': w['s'], 'top': w['top'], 'w': [w]})
        for l in lines:
            l['w'].sort(key=lambda w: w['x0'])
    lines.sort(key=lambda l: (l['s'], l['top']))
    return lines


res = {}
for y, (a, b) in SIVUT.items():
    if y == 2024:
        ws = words_ocr(a, b); ls = to_lines(ws, ocr=True)
    else:
        ws = words_pdf(os.path.join(PDFDIR, 'tp%d.pdf' % y), a, b, decode=(y == 2025), XT=('chars' if y == 2022 else 1.5)); ls = to_lines(ws)
    res[y] = ls
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump(res, fh, ensure_ascii=False)
print({y: len(v) for y, v in res.items()})
