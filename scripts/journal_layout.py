"""Fixed extraction geometry for the SHA-checked Hue University PDFs."""
import json
import re
import unicodedata as ud
import pdfplumber

def read_lines(f):
    pages = []
    with pdfplumber.open(f, unicode_norm='NFC') as pdf:
        for p in pdf.pages:
            lines = []
            for line in p.extract_text_lines(x_tolerance=1.7, y_tolerance=3):
                txt = ' '.join(ud.normalize('NFC', line['text']).split())
                if not txt or ('@' in txt and p.page_number == 1):
                    continue
                lines.append([round(line['x0']), round(line['top']), round(line['x1']), round(line['bottom']), round(max((c['size'] for c in line['chars'])), 1), txt])
            pages.append(lines)
            p.close()
    return pages
PROFILES = [(2, 4, 10, 17, (1, 18), 147), (2, 2, 6, 13, (1, 14), 109), (2, 3, 6, 17, (1, 19), 121), (2, 4, 7, 21, (1, 23), 15), (3, 4, 9, 20, (2, 9), 111), (2, 3, 7, 20, (2, 8), 85), (3, 6, 12, 21, (2, 12), 81), (3, 5, 8, 21, (1, 22), 171)]
BLOCKS = {1: {8: [(1, 5), (6, 11), (12, 15), (25, 56)], 9: [(15, 23)], 10: [(1, 7)]}, 2: {3: [(26, 26), (30, 33), (36, 39)], 4: [(3, 3), (6, 8), (13, 16), (20, 21), (34, 38)], 5: [(29, 34)], 6: [(1, 2), (20, 24), (28, 28), (32, 33)], 7: [(25, 34)], 8: [(1, 1), (5, 9), (23, 33)], 9: [(1, 14)]}, 3: {3: [(20, 20)]}, 4: {3: [(15, 38)], 4: [(1, 14)], 7: [(1, 41)], 8: [(18, 30)], 9: [(25, 32)], 10: [(1, 7), (15, 23)], 11: [(3, 9), (19, 21), (24, 26), (29, 31), (35, 37)], 12: [(3, 20)], 13: [(1, 17)]}, 5: {5: [(22, 32)], 6: [(1, 13)], 7: [(18, 34)]}, 6: {4: [(21, 44)], 5: [(2, 56)], 6: [(1, 41)], 9: [(27, 34)], 10: [(36, 39)], 11: [(2, 4)], 14: [(7, 14)], 15: [(37, 39)], 16: [(1, 4)]}, 7: {8: [(1, 20)], 9: [(1, 42)], 10: [(1, 22)], 11: [(4, 44)], 12: [(1, 28)], 13: [(7, 25)]}, 8: {10: [(19, 37)], 11: [(11, 28)], 12: [(19, 35)]}}
FIGURES = {3: {3: [(21, 24)], 6: [(17, 101)]}, 7: {5: [(1, 17)]}, 8: {7: [(1, 13), (25, 40)]}}
CAPTIONS = {3: {7: [(1, 2)], 8: [(1, 2), (3, 4)]}, 5: {10: [(1, 2)], 11: [(1, 2)]}, 8: {7: [(41, 42)], 9: [(1, 3)]}}
CONT = {(5, 10, 5), (5, 11, 13), (8, 9, 6), (8, 13, 18), (1, 5, 2), (4, 5, 34), (5, 15, 4), (8, 8, 10), (8, 14, 30)}
SYMBOL = str.maketrans({'\uf067': 'γ', '\uf03d': '=', '\uf02b': '+', '\uf02d': '−', '\uf024': '∃', '\uf0ce': '∈', '\uf0b7': '•'})

def flow(a, b):
    if a.endswith(('selectPromis-', 'simulateR-', 'Djan-')):
        return a[:-1] + b
    return a + ('' if a.endswith('-') else ' ') + b

def getpages(i, f):
    pages = []
    with pdfplumber.open(f, unicode_norm='NFC') as pdf:
        for p in pdf.pages:
            cells = [p]
            lines = []
            for col, cell in enumerate(cells):
                for line in cell.extract_text_lines(x_tolerance=1.7, y_tolerance=3):
                    txt = ' '.join(ud.normalize('NFC', line['text']).split())
                    if not txt:
                        continue
                    lines.append([round(line['x0']), round(line['top']), round(line['x1']), round(line['bottom']), round(max((c['size'] for c in line['chars'])), 1), txt, col])
            pages.append(lines)
            p.close()
    return pages
VERSION = 'academic-v2.0'
FRONT = {15: (3, 5, 10, 19, (2, 9), (23, 30)), 16: (3, 6, 12, 19, (2, 11), (18, 3))}
TABLE = 'TABLE'
MATH = 'FORMULA'
CAP = 'FIGURE_CAPTION'
U = 'UNKNOWN'
HEAD = 'SECTION_HEADING'
BODY = 'BODY_PARAGRAPH'
AB = 'VIETNAMESE_ABSTRACT'
HF = 'REPEATED_HEADER_FOOTER'
EN = 'ENGLISH_ABSTRACT'
REF = 'REFERENCE_SECTION'
CONTACT = 'CONTACT_INFORMATION'
zones = {15: {U: '23:2-8', HEAD: '8:19 10:30 18:25 19:6,24 20:19,26', CAP: '5:18-23 6:6-13,23-27 7:1,10-31 8:4-17 13:1-27', TABLE: '14:10-23 16:16-30 17:5-12,15-999 18:1-18,26-999 19:1,7-21 21:5-18'}, 16: {HEAD: '15:20 16:3,32', TABLE: '10:1-19 11:1-999 12:1-13,29-999 13:1-12,29-999 14:1-31', CAP: '7:1-2', U: '2:37'}}

def lookup(i):
    out = {}
    for typ, s in zones.get(i, {}).items():
        for field in s.split():
            pg, rs = field.split(':')
            for ran in rs.split(','):
                a, *b = map(int, ran.split('-'))
                for k in range(a, (b or [a])[0] + 1):
                    out[int(pg), k] = typ
    for src, typ in ((FIGURES, U), (CAPTIONS, CAP), (BLOCKS, TABLE)):
        for j, ranges in src.get(i, {}).items():
            for a, b in ranges:
                for k in range(a, b + 1):
                    eq = i == 1 and j == 8 or (i == 2 and j <= 6 and (not (j == 4 and k >= 34))) or (i == 3 and typ == TABLE) or (i == 4 and j == 11 and (k >= 19))
                    out[j, k] = MATH if eq else typ
    if i == 8:
        out[14, 33] = U
    if i == 2:
        for j, a, b in [(4, 22, 24), (5, 4, 5), (5, 25, 35), (6, 15, 33)]:
            for k in range(a, b + 1):
                out[j, k] = MATH
    if i == 3:
        for k in range(10, 19):
            out[5, k] = U
    if i == 5:
        for loc in [(8, 8), (9, 3), (9, 4), (12, 17), (14, 7)]:
            out[loc] = HEAD
    return out

def order(i, j, p):
    return range(len(p))
WRAP = CONT | {(5, 9, 4), (11, 5, 17), (14, 3, 2), (16, 6, 10), (16, 9, 21)}

def process(i, pages):
    doc = f'REF{i:03}'
    if i <= 8:
        a, z, ab, kw, start, pg = PROFILES[i - 1]
        last = kw - 1
        end = next(((j, k) for j, p in enumerate(pages, 1) for k, l in enumerate(p) if l[5].casefold() == 'tài liệu tham khảo'))
    else:
        a, z, ab, last, start, end = FRONT[i]
    zone = lookup(i)

    def kind(j, k, l):
        x, y, r, b, s, t = l[:6]
        loc = (j, k)
        if '@' in t and (i, j, k) != (2, 10, 13) or (re.search('liên hệ|Correspondence to|^E-?mail:', t, re.I) and j == 1):
            return CONTACT
        if j == 1 and a <= k <= z:
            return 'TITLE'
        if j == 1 and ab <= k <= last:
            return AB
        if i <= 8:
            if j > 1 and y < 90 or t.startswith(('Nhận bài:', 'DOI:')) or (y >= 650 and t == str(pg + j - 1)):
                return HF
            if loc >= {1: (11, 15), 2: (12, 17), 4: (15, 1), 8: (18, 3)}.get(i, (999, 0)):
                return EN
        if i in (9, 10, 11, 12, 15, 16) and (j > 1 and k == 0 or (i >= 15 and y >= 650 and t.isdigit())):
            return HF
        if i == 13 and 'TẠP CHÍ KHOA HỌC' in t:
            return HF
        if i == 14 and j > 1 and (y < 60 or y > 706):
            return HF
        if loc < start:
            if i == 13 and k in (24, 25):
                return CONTACT
            if loc >= {5: (1, 27), 6: (1, 26), 7: (2, 1), 9: (1, 48), 10: (1, 43), 11: (1, 45), 12: (1, 42), 13: (1, 14), 14: (1, 36), 15: (1, 29), 16: (2, 1)}.get(i, (999, 0)):
                return EN
            return U
        if i == 15 and j >= 28:
            return U
        if loc >= end and (not (i == 14 and j == 14 and (56 <= k <= 85))):
            return REF
        if i == 13:
            return zone.get(loc, U)
        if loc in zone:
            return zone[loc]
        if (i, j, k) == (12, 5, 30):
            return BODY
        if (i, j, k) in WRAP:
            return HEAD
        if re.match('^(?:Hình|Biểu đồ|Sơ đồ) \\d+\\.|^Nguồn:', t) and i != 14:
            return CAP
        if re.match('^(?:[1-9](?:\\.\\d+)*\\.?\\s+[A-ZĐÀ-Ỹ]|[ab][./] )', t) and (x < 130 or i == 14):
            return HEAD
        return BODY
    blocks = []
    prev = None
    body = None
    for j, p in enumerate(pages, 1):
        idx = order(i, j, p)
        assert sorted(idx) == list(range(len(p)))
        for k in idx:
            l = p[k]
            x, y, r, b, s, t = l[:6]
            typ = kind(j, k, l)
            t = t.translate(SYMBOL)
            if typ == CONTACT:
                t = '[redacted]'
            if typ == BODY:
                ind = {7: 122, 9: 93, 10: 98, 11: 98, 12: 93, 15: 122}.get(i, 85)
                indent = abs(x - ind) <= 2 if i not in (13, 14) else x in ((85, 319) if i == 13 else (65, 295))
                forced = bool(re.match('^(?:[•−●]|- |\\([iv]+\\) |H\\d+[.:] |Bước \\d+[:.])', t))
                gap = prev and j == prev[0] and (y - prev[1] >= 9) and (i != 13)
                new = not body or indent or forced or gap
                if i == 11 and j == 10 and (13 <= k <= 25):
                    new = k in (13, 15, 17, 19, 23)
                if (i, j, k) in {(14, 7, 58), (16, 16, 16)}:
                    new = False
                if (i, j, k) in {(9, 5, 60), (12, 6, 35), (15, 23, 9)}:
                    new = True
                if i == 13:
                    new = (j, k) in {(1, 27), (1, 47), (2, 12), (2, 28), (3, 47), (3, 60), (3, 69), (5, 8), (5, 32), (6, 2), (6, 30)}
                target = None if new else body
                prev = (j, b)
            else:
                if typ in (HEAD, MATH):
                    body = None
                target = blocks[-1] if blocks and blocks[-1]['block_type'] == typ and (blocks[-1]['page_end'] == j) else None
                if typ == HEAD and (i, j, k) not in WRAP:
                    target = None
            if target is None:
                target = dict(document_id=doc, block_id=f'{doc}-B{len(blocks) + 1:04}', block_type=typ, page_start=j, page_end=j, paragraph_order=None, text='', start_char=None, end_char=None, included_in_benchmark=typ in (BODY, AB), exclusion_reason=None if typ in (BODY, AB) else 'unclassified / out of scope' if typ == U else typ.lower(), extraction_version=VERSION, source_lines=[])
                blocks.append(target)
            if typ == BODY:
                body = target
            spans = target['source_lines']
            if spans and spans[-1][0] == j and (spans[-1][2] == k):
                spans[-1][2] = k + 1
            else:
                spans.append([j, k, k + 1])
            target['page_end'] = j
            if not target['text']:
                target['text'] = t
            elif typ in (BODY, AB, HEAD, 'TITLE'):
                target['text'] = flow(target['text'], t)
            else:
                target['text'] += '\n' + t
    prose = []
    pos = 0
    section = None
    for v in blocks:
        t = v['text'] = ud.normalize('NFC', v['text'])
        if v['block_type'] == HEAD:
            section = v['block_id']
        if v['included_in_benchmark']:
            v.update(paragraph_order=len(prose) + 1, start_char=pos, end_char=pos + len(t), section_id=section, possible_citation=bool(re.search('\\[\\d|\\([^)]*\\b(?:19|20)\\d\\d', t)))
            prose.append(t)
            pos += len(t) + 2
    txt = '\n\n'.join(prose)
    assert all((txt[v['start_char']:v['end_char']] == v['text'] for v in blocks if v['included_in_benchmark']))
    return (txt, blocks)
