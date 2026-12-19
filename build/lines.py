#!/usr/bin/env python3
"""lines.py: finds every printed line of the signed pages (dark rows) and lays the typed text of the message on them.
The signed copy is typed in a monospaced face: a line's ink width divided by the letter pitch gives its number of characters.
Each typed line is broken where the page breaks it (the count of characters that fits the ink), so a letter more or less shows.
Writes record/lines.tsv: page, line, x0, y0, x1, y1 (ink box), characters counted from the ink, characters of the typed words,
start offset in the normalised typed text, the typed words.   python3 -I build/lines.py"""
import os, re, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def norm(t):
    for a, b in (('\u2018', "'"), ('\u2019', "'"), ('\u201c', '"'), ('\u201d', '"'), ('\u00a0', ' ')):
        t = t.replace(a, b)
    return re.sub(r'\s+', ' ', t).strip()
def ink_lines(p):
    a = np.array(Image.open(os.path.join(ROOT, 'record/page_images', f'veto_p-{p}.png')).convert('L')) < 140
    a[:, :170] = 0; a[:, 1505:] = 0; a[:150 if p == 1 else 240] = 0; a[2640:] = 0
    # the page is slightly turned: straighten the rows for finding lines only
    best = None
    for sl in np.arange(-0.004, 0.0161, 0.0005):
        ys, xs = np.nonzero(a[:1500 if p == 6 else 2640])
        r = np.round(ys - sl * (xs - 180)).astype(int)
        h = np.bincount(r[r >= 0], minlength=2800)
        if best is None or (h == 0).sum() > best[0]:
            best = ((h == 0).sum(), sl)
    sl = best[1]
    ys, xs = np.nonzero(a); r = np.round(ys - sl * (xs - 180)).astype(int)
    h = np.bincount(r[r >= 0], minlength=2800) > 0
    out, s = [], None
    for y in range(2800):
        if h[y] and s is None: s = y
        if not h[y] and s is not None:
            if y - s >= 12:
                m = (r >= s) & (r < y)
                out.append([int(xs[m].min()), int(ys[m].min()), int(xs[m].max()) + 1, int(ys[m].max()) + 1])
            s = None
    return sl, out
if __name__ == '__main__':
    typed = norm(open(os.path.join(ROOT, 'record/veto_message_body_from_the_html.txt'), encoding='utf-8').read())
    pos, rows, bad = 0, [], 0
    for p in range(1, 7):
        sl, L = ink_lines(p)
        print('page', p, 'slope', round(sl, 4), 'lines', len(L))
        for i, b in enumerate(L, 1):
            if b[3] - b[1] > 90: print('  not a text line', b); continue
            rest = typed[pos:]
            if p == 6 and b[1] > 1650 and 'THE WHITE HOUSE' in rest: pos += rest.index('THE WHITE HOUSE'); rest = typed[pos:]
            n = (b[2] - b[0]) / 20.5
            ends = [m.start() for m in re.finditer(' ', rest[:80])] + ([len(rest)] if len(rest) < 80 else [])
            if not ends: print('  text used up at', p, i, b); continue
            e = min(ends, key=lambda v: abs(v - n))
            w = rest[:e]; rows.append((p, i, *b, round(n, 1), e, pos, w)); pos += e + 1
            if abs(n - e) > 1.0: bad += 1; print('  CHECK', rows[-1])
    with open(os.path.join(ROOT, 'record/lines.tsv'), 'w', encoding='utf-8') as f:
        f.write('page\tline\tx0\ty0\tx1\ty1\tcharacters_by_ink\tcharacters_typed\toffset\ttyped_words\n')
        for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    print(len(rows), 'lines laid;', bad, 'differ by more than one character; typed text left over:', repr(typed[pos:][:80]))
