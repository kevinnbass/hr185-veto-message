#!/usr/bin/env python3
"""build.py: draws the four cards on the President's message of Dec. 16, 2026 returning H.R. 185.

  python3 -I build/build.py            (no arguments; run build/lines.py first if record/lines.tsv is missing)

Reads record/ (page images of the signed copy, the typed text of the same message, the enrolled bill's text, lines.tsv) and build/fonts/.
Writes cards/card_1, card_2, card_2b, card_3 (.png and a positioned .html), elements.tsv, crops.tsv, quotations.tsv, layout.tsv.
A quotation not found letter for letter in the typed text (curly quotation marks set straight, runs of spaces made one) stops the
build (exit 2); so does a string under 70 px, a card over 3750 px, a mark outside its crop (exit 3)."""
import base64, csv, html, os, re, sys
from PIL import Image, ImageChops, ImageDraw, ImageFont

# ============ THE ONE TABLE: colours and type sizes (the figure look of Dec. 18, 2026) ============
PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20'
SHEET, TINT = '#ffffff', '#f3d9cf'      # the scanned page's own white; the accent laid thinly over it (multiplied, letters stay black)
PALETTE = (PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT, SHEET, TINT)
SIZE = {'kicker': 70, 'headline': 106, 'quote': 78, 'body': 72, 'small': 70}
FONTS = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650)}
W, MAXH, MARGIN, SMALLEST = 3000, 3750, 135, 70
PITCH = 20.5                            # letter pitch of the typed pages, in pixels of the page image
CROP_X = (172, 1494)                    # left and right edge of every crop on its page image
# ==================================================================================================
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
KICK = "THE VETO OF H.R. 185 · THE PRESIDENT'S MESSAGE OF DEC. 16, 2026"
FOOT_BILL = " The bill's words: H.R. 185, enrolled bill, Government Publishing Office."
FOOT = ("Source: the President's message to the House of Representatives returning H.R. 185, The White House, Dec. 16, 2026 "
        "(signed copy, page numbers as printed).")

class Refused(Exception): pass
class CannotDraw(Exception): pass

def norm(t):
    for a, b in (('\u2018', "'"), ('\u2019', "'"), ('\u201c', '"'), ('\u201d', '"'), ('\u00a0', ' ')):
        t = t.replace(a, b)
    return re.sub(r'\s+', ' ', t).strip()

TYPED = norm(open(os.path.join(ROOT, 'record/veto_message_body_from_the_html.txt'), encoding='utf-8').read())
FS = norm(open(os.path.join(ROOT, 'record/whitehouse_fact_sheet_epstein_victims_bill_of_rights.txt'), encoding='utf-8').read())
FS_IMG, FS_BOX = 'record/page_images/fact_sheet_page_3300.png', (605, 5414, 2806, 5820)   # the bullet's first five lines, found by looking
FS_MARKS = ((2239, 2724, 5426, 5475), (625, 2749, 5510, 5558), (628, 2681, 5593, 5641), (626, 2786, 5676, 5724), (625, 864, 5760, 5808))  # ink of the marked words, line by line
FS_CAP = 37                              # cap height of the fact sheet's letters on its page picture, in pixels (measured on "DOJ", "60", "S")
BILL = norm(open(os.path.join(ROOT, 'record/h_r_185_enrolled_bill.txt'), encoding='utf-8').read().replace('``', '"').replace("''", '"'))
with open(os.path.join(ROOT, 'record/lines.tsv'), encoding='utf-8') as f:
    LINES = [{k: (v if k == 'typed_words' else float(v) if '.' in v else int(v)) for k, v in r.items()}
             for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)]

def find(q):
    """(start, end, printed pages) of a quotation in the typed text; it must stand there exactly once."""
    i = TYPED.find(q)
    if i < 0: raise Refused('not in the typed text letter for letter: ' + repr(q))
    if len(q) > 40 and TYPED.find(q, i + 1) >= 0: raise Refused('stands more than once: ' + repr(q))
    pages = sorted({l['page'] for l in LINES if l['offset'] < i + len(q) and l['offset'] + l['characters_typed'] > i})
    return i, i + len(q), pages

# ---------- the words quoted ----------
Q = {
 'fourth': 'Fourth, and most importantly for our system of Justice and Government, this legislation, H.R. 185, is patently UNCONSTITUTIONAL.',
 'patently': 'patently UNCONSTITUTIONAL',
 'a': "Congress cannot use legislation to abrogate the President's authority to control the dissemination and disclosure of confidential Executive Branch information",
 'b': 'Congress cannot require the Executive Branch to share classified documents with people who do not have the necessary security clearances',
 'b_long': 'under Article II of the Constitution, Congress cannot require the Executive Branch to share classified documents with people who do not have the necessary security clearances',
 'c_long': "exceeds Congress's authority by purporting to give standing to sue in Federal Court to State and local officials, who do not have standing under our Constitution",
 'd_long': 'this unlawful bill wrongly allows State officials to supervise Federal Officials in carrying out Federal Law. See Sec. 4(a). That violates our Constitution, including the all-important Supremacy Clause.',
 'e_long': 'an attempt to make it a crime, punishable by fines and imprisonment, for Department of Justice and FBI officials to do their jobs and protect victims \u2014 and it undoes the protections that victims expect, and have a due process right to, under our Constitution and the Law as it stands.',
 'if': "if Congress sends me a Constitutional Bill where there's no liability for innocent prosecutors, agents, and people who had nothing to do with Epstein",
 'sign': 'I will gladly sign it.',
 'whole': "if Congress sends me a Constitutional Bill where there's no liability for innocent prosecutors, agents, and people who had nothing to do with Epstein, and don't even know who he was, so that they can continue to protect sensitive victim and witness information, I will gladly sign it. We do want special attention paid to Reid Hoffman, Bill Clinton, Hillary Clinton, and Larry Summers, specifically regarding their relationship with Epstein.",
 'l1': 'a Constitutional Bill',
 'l2': 'no liability for innocent prosecutors, agents, and people who had nothing to do with Epstein',
 'l3': 'so that they can continue to protect sensitive victim and witness information',
 'l4': 'We do want special attention paid to Reid Hoffman, Bill Clinton, Hillary Clinton, and Larry Summers, specifically regarding their relationship with Epstein.',
 'k1': 'hundreds of public servants',
 'k2': 'more than 3.5 million pages',
 'k3': 'tens of thousands of hours more',
 'fs': 'Within 60 days, DOJ would be required to use subpoenas and other investigative tools to collect Epstein- and Maxwell-related records from named persons of interest and organizations, including William J. Clinton, the Clinton Global Foundation, Reid Hoffman, MIT Media Lab, and Larry Summers.',
}
# ---------- the enrolled bill's words: the paragraph each row quotes (its first words), the section as the bill numbers it ----------
PARA = {'B1': ('Sec. 2(b)', '"(2) The Attorney General of the United States may not invoke', 'under subsection (c).'),
        'B2': ('Sec. 4(d)', '"(1) In general.--For purposes of any investigation or judicial proceeding', 'classified record.'),
        'B3': ('Sec. 4(a)(3)', '"(3) Harm.--For purposes of this subsection,', 'with this Act.'),
        'B4': ('Sec. 4(a)(1)', '"(1) In general.--The attorney general of a State', 'equitable relief.'),
        'B5': ('Sec. 4(f)', '"(1) In general.--Any officer or employee', 'required to be met.')}
Q.update({
 'B1a': 'The Attorney General of the United States may not invoke any common law privilege',
 'B2a': 'shall make available to such attorney general of a State', 'B2b': 'for full, unredacted review any such classified record',
 'B3a': 'a State', 'B3b': 'shall be considered to have been harmed if the State', 'B3c': 'have experienced harm',
 'B4a': 'The attorney general of a State', 'B4b': 'may bring an action', 'B4c': 'against the Attorney General of the United States',
 'B5a': 'Any officer or employee of the Department of Justice', 'B5b': 'who conceals', 'B5c': 'withholds', 'B5d': 'shall be fined or imprisoned',
 'a1': "Congress cannot use legislation to abrogate the President's authority to control", 'a2': 'confidential Executive Branch information',
 'c': 'purporting to give standing to sue in Federal Court to State and local officials, who do not have standing under our Constitution',
 'd': 'wrongly allows State officials to supervise Federal Officials in carrying out Federal Law',
 'e1': 'an attempt to make it a crime', 'e2': 'for Department of Justice and FBI officials to do their jobs and protect victims',
})
def source(key): return BILL if re.match(r'B\d', key) else FS if key.startswith('fs') else TYPED

def locate(key):
    q = Q[key]
    if source(key) is BILL:          # inside its own paragraph, after the piece quoted before it
        sec, first, last = PARA[key[:2]]; s = BILL.find(first)
        if s < 0 or BILL.find(first, s + 1) >= 0: raise Refused('the paragraph of the bill is not found once: ' + first)
        end = BILL.index(last, s) + len(last)
        for k in sorted(k for k in Q if k[:2] == key[:2] and k <= key):
            i = BILL.find(Q[k], s, end)
            if i < 0: raise Refused("not in the bill's paragraph letter for letter: " + repr(Q[k]))
            s = i + len(Q[k])
        return i, s, [sec]
    if key.startswith('fs'):
        i = FS.find(q)
        if i < 0 or FS.find(q, i + 1) >= 0: raise Refused('not once in the fact sheet letter for letter: ' + repr(q))
        return i, i + len(q), ['fact sheet']
    return find(q)

# ---------- the crops: card, page, first and last printed line, the marked words (keys of Q), the excerpt beside it ----------
CROPS = {
 'c1_fourth': ('card_1_the_bill_and_the_objections', 3, 13, 15, ['fourth'], 'fourth'),
 'c2_a': ('card_3_the_objections_on_the_signed_pages_a', 3, 20, 22, ['a'], 'a'),
 'c2_b': ('card_3_the_objections_on_the_signed_pages_a', 4, 1, 4, ['b_long'], 'b_long'),
 'c2_c': ('card_3_the_objections_on_the_signed_pages_a', 4, 10, 13, ['c_long'], 'c_long'),
 'c2b_d': ('card_4_the_objections_on_the_signed_pages_b', 4, 20, 23, ['d_long'], 'd_long'),
 'c2b_e': ('card_4_the_objections_on_the_signed_pages_b', 5, 1, 7, ['e_long'], 'e_long'),
 'c3_sign': ('card_2_what_he_will_sign', 5, 9, 17, ['whole'], 'l1'),
}

def line(p, n): return next(l for l in LINES if l['page'] == p and l['line'] == n)

def mark_boxes(key, page):
    s, e, _ = locate(key); out = []
    for l in LINES:
        a, b = max(s, l['offset']), min(e, l['offset'] + l['characters_typed'])
        if b > a:
            if l['page'] != page: raise CannotDraw(f'{key}: part of the marked words stands on page {l["page"]}')
            out.append((round(l['x0'] + (a - l['offset']) * PITCH - 5), l['y0'] - 7, round(l['x0'] + (b - l['offset']) * PITCH + 2), l['y1'] + 7))
    return out

_fc = {}
def F(k, s):
    if (k, s) not in _fc:
        fam, wt = WEIGHTS[k]
        f = ImageFont.truetype(os.path.join(HERE, 'fonts', FONTS[fam]), s)
        f.set_variation_by_axes([32, wt] if fam == 'inter' else [wt, 72])
        _fc[(k, s)] = f
    return _fc[(k, s)]

class Card:
    def __init__(self, name, n, of):
        self.name, self.n, self.of = name, n, of
        self.im = Image.new('RGB', (W, MAXH + 1500), PAPER); self.dr = ImageDraw.Draw(self.im)
        self.el, self.lay, self.svg = [], [], []
    def string(self, x, y, t, k, s, col):
        if s < SMALLEST: raise CannotDraw(f'a string under {SMALLEST} px: {t!r}')
        if col not in PALETTE: raise CannotDraw(f'a colour outside the table: {col}')
        xy = (round(x), round(y + s * 0.95)); self.dr.text(xy, t, font=F(k, s), fill=col, anchor='ls')
        bb = self.dr.textbbox(xy, t, font=F(k, s), anchor='ls')
        if bb[0] < 0 or bb[2] > W: raise CannotDraw(f'text runs off the card: {t!r}')
        fam, wt = WEIGHTS[k]
        self.svg.append(f'<text x="{xy[0]}" y="{xy[1]}" font-family="{fam}" font-weight="{wt}" font-size="{s}" fill="{col}" '
                        f'textLength="{F(k, s).getlength(t):.1f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">{html.escape(t, quote=False)}</text>')
        return bb
    def text(self, x, y, runs, width, lh=1.2):
        """runs: (text, font, size, colour, kind, key of Q or ''). Quotation marks round a quotation belong to its run. Returns new y."""
        words = []
        for ri, r in enumerate(runs):
            for m in re.finditer(r'(\S+)(\s*)', r[0]): words.append([m.group(1), bool(m.group(2)), ri])
            if r[0][:1] == ' ' and ri:
                for w in reversed(words):
                    if w[2] < ri: w[1] = True; break
        lines, cur, cw = [], [], 0
        for w in words:
            f = F(runs[w[2]][1], runs[w[2]][2]); wl = f.getlength(w[0])
            if cur and cw + wl > width: lines.append(cur); cur, cw = [], 0
            cur.append(w); cw += wl + (f.getlength(' ') if w[1] else 0)
        if cur: lines.append(cur)
        boxes = {}
        for ln in lines:
            size, xx, i = max(runs[w[2]][2] for w in ln), x, 0
            while i < len(ln):
                j = i
                while j + 1 < len(ln) and ln[j + 1][2] == ln[i][2] and ln[j][1]: j += 1
                seg = ' '.join(w[0] for w in ln[i:j + 1]); r = runs[ln[i][2]]
                bb = self.string(xx, y + (size - r[2]) * 0.95, seg, r[1], r[2], r[3])
                boxes.setdefault(ln[i][2], []).append(bb)
                xx += F(r[1], r[2]).getlength(seg) + (F(r[1], r[2]).getlength(' ') if ln[j][1] else 0); i = j + 1
            y += size * lh
        for ri, r in enumerate(runs):
            b = boxes[ri]; s = e = pg = ''
            if r[5]:
                s, e, pages = locate(r[5]); pg = ','.join(map(str, pages))
                if Q[r[5]] not in r[0]: raise Refused(f'the drawn words are not the quotation {r[5]}: {r[0]!r}')
            self.el.append(dict(card=self.name, element=f'{self.name}.e{len(self.el) + 1}', kind=r[4], text=r[0].strip(), quotation=r[5], source=('' if not r[5] else 'enrolled bill' if source(r[5]) is BILL else 'message'), page_or_section=pg, start=s, end=e,
                                font=r[1], size=r[2], color=r[3], x0=min(v[0] for v in b), y0=min(v[1] for v in b), x1=max(v[2] for v in b), y1=max(v[3] for v in b)))
        return y
    def rect(self, kind, x0, y0, x1, y1, col, detail=''):
        x0, y0, x1, y1 = map(round, (x0, y0, x1, y1))
        self.dr.rectangle([x0, y0, x1 - 1, y1 - 1], fill=col)
        self.svg.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="{col}"/>')
        self.lay.append(dict(card=self.name, kind=kind, x0=x0, y0=y0, x1=x1, y1=y1, color=col, detail=detail))
    def rule(self, y): self.rect('rule', MARGIN, y, W - MARGIN, y + 4, HAIR)
    def head(self, title):
        s = f'{self.n} / {self.of}'
        self.text(MARGIN, 100, [(KICK, 'b', SIZE['kicker'], MUTED, 'kicker', '')], 2560)
        self.text(W - MARGIN - F('b', SIZE['kicker']).getlength(s), 100, [(s, 'b', SIZE['kicker'], SECOND, 'card number', '')], 400)
        self.rule(214)
        return self.text(MARGIN, 256, title, W - 2 * MARGIN, 1.06) + 34
    def crops(self, y, ids):
        """Slices of the signed pages laid across the card's full width on the soft panel; the quoted words tinted and underlined."""
        sc = (W - 100) / (CROP_X[1] - CROP_X[0]); top = y = round(y); pad = 24
        boxes = []
        for cid in ids:
            _, p, a, b, marks, ex = CROPS[cid]
            box = (CROP_X[0], min(line(p, n)['y0'] for n in range(a, b + 1)) - 20, CROP_X[1], max(line(p, n)['y1'] for n in range(a, b + 1)) + 20)
            boxes.append(box)
        tot = sum(round((b[3] - b[1]) * sc) for b in boxes) + pad * (len(boxes) + 1)
        self.rect('panel', 0, top, W, top + tot, PANEL)
        yy = top + pad
        for cid, box in zip(ids, boxes):
            _, p, a, b, marks, ex = CROPS[cid]
            page = Image.open(os.path.join(ROOT, 'record/page_images', f'veto_p-{p}.png')).convert('RGB')
            if not (0 <= box[0] < box[2] <= page.width and 0 <= box[1] < box[3] <= page.height): raise CannotDraw(f'{cid}: the crop runs off its page')
            h = round((box[3] - box[1]) * sc); cut = page.crop(box).resize((W - 100, h), Image.LANCZOS)
            mb = [m for k in marks for m in mark_boxes(k, p)]
            tint = Image.new('RGB', cut.size, SHEET); td = ImageDraw.Draw(tint); und = []
            for m in mb:
                if not (box[0] <= m[0] < m[2] <= box[2] and box[1] <= m[1] < m[3] <= box[3]): raise CannotDraw(f'{cid}: a mark outside its crop: {m} {box}')
                r = [round((m[0] - box[0]) * sc), round((m[1] - box[1]) * sc), round((m[2] - box[0]) * sc), round((m[3] - box[1]) * sc)]
                td.rectangle([r[0], r[1], r[2] - 1, r[3] - 1], fill=TINT); und.append(r)
            self.im.paste(ImageChops.multiply(cut, tint), (50, yy))
            self.svg.append(f'<svg x="50" y="{yy}" width="{W - 100}" height="{h}" viewBox="{box[0]} {box[1]} {box[2] - box[0]} {box[3] - box[1]}" preserveAspectRatio="none">'
                            f'<image href="../record/page_images/veto_p-{p}.png" width="{page.width}" height="{page.height}"/></svg>')
            for r in und:
                self.svg.append(f'<rect x="{50 + r[0]}" y="{yy + r[1]}" width="{r[2] - r[0]}" height="{r[3] - r[1]}" fill="{TINT}" style="mix-blend-mode:multiply"/>')
            self.lay.append(dict(card=self.name, kind='crop', x0=50, y0=yy, x1=W - 50, y1=yy + h, color='', detail=f'{cid} scale={sc:.3f}'))
            for r in und: self.rect('underline', 50 + r[0], yy + r[3], 50 + r[2], yy + r[3] + 8, ACCENT, cid)
            CROP_ROWS.append(dict(crop=cid, card=self.name, page_image=f'record/page_images/veto_p-{p}.png', printed_page=p, first_line=a, last_line=b,
                                  box=','.join(map(str, box)), marked_boxes=';'.join(','.join(map(str, m)) for m in mb),
                                  marked_words=' | '.join(Q[k] for k in marks), stands_beside=Q[ex]))
            yy += h + pad
        return top + tot
    def crop_fs(self, y):
        """The fact sheet's bullet as the browser drew it, across the card's full width on the soft panel; the sentence tinted and underlined."""
        box, pad = FS_BOX, 16; sc = (W - 100) / (box[2] - box[0]); top = y = round(y)
        page = Image.open(os.path.join(ROOT, FS_IMG)).convert('RGB')
        if not (0 <= box[0] < box[2] <= page.width and 0 <= box[1] < box[3] <= page.height): raise CannotDraw('fact sheet: the crop runs off its page')
        h = round((box[3] - box[1]) * sc); tot = h + 2 * pad
        self.rect('panel', 0, top, W, top + tot, PANEL); yy = top + pad
        cut = page.crop(box).resize((W - 100, h), Image.LANCZOS)
        mb = [(a - 6, b - 8, c + 6, d + 8) for a, c, b, d in FS_MARKS]
        tint = Image.new('RGB', cut.size, SHEET); td = ImageDraw.Draw(tint); und = []
        for m in mb:
            if not (box[0] <= m[0] < m[2] <= box[2] and box[1] <= m[1] < m[3] <= box[3]): raise CannotDraw(f'fact sheet: a mark outside its crop: {m} {box}')
            r = [round((m[0] - box[0]) * sc), round((m[1] - box[1]) * sc), round((m[2] - box[0]) * sc), round((m[3] - box[1]) * sc)]
            td.rectangle([r[0], r[1], r[2] - 1, r[3] - 1], fill=TINT); und.append(r)
        self.im.paste(ImageChops.multiply(cut, tint), (50, yy))
        self.svg.append(f'<svg x="50" y="{yy}" width="{W - 100}" height="{h}" viewBox="{box[0]} {box[1]} {box[2] - box[0]} {box[3] - box[1]}" preserveAspectRatio="none">'
                        f'<image href="../{FS_IMG}" width="{page.width}" height="{page.height}"/></svg>')
        for r in und:
            self.svg.append(f'<rect x="{50 + r[0]}" y="{yy + r[1]}" width="{r[2] - r[0]}" height="{r[3] - r[1]}" fill="{TINT}" style="mix-blend-mode:multiply"/>')
        self.lay.append(dict(card=self.name, kind='crop', x0=50, y0=yy, x1=W - 50, y1=yy + h, color='', detail=f'c2_factsheet scale={sc:.3f} cap={FS_CAP * sc:.1f}'))
        for r in und: self.rect('underline', 50 + r[0], yy + r[3], 50 + r[2], yy + r[3] + 8, ACCENT, 'c2_factsheet')
        CROP_ROWS.append(dict(crop='c2_factsheet', card=self.name, page_image=FS_IMG, printed_page='fact sheet', first_line=1, last_line=5,
                              box=','.join(map(str, box)), marked_boxes=';'.join(','.join(map(str, m)) for m in mb), marked_words=Q['fs'], stands_beside='(the crop alone)'))
        return top + tot
    def end(self, y):
        """The card ends without the source line: its kicker names the message and each crop carries its own label."""
        self.h = round(y)
        if self.h > MAXH: raise CannotDraw(f'{self.name} is {self.h} px high; the rule allows {MAXH}')
        self.im = self.im.crop((0, 0, W, self.h))
    def foot(self, y):
        self.rule(y)
        y = self.text(MARGIN, y + 34, [(FOOT + (FOOT_BILL if self.name.startswith('card_1') else ''), 'r', SIZE['small'], MUTED, 'source', '')], W - 2 * MARGIN, 1.2) + 50
        self.h = round(y)
        if self.h > MAXH: raise CannotDraw(f'{self.name} is {self.h} px high; the rule allows {MAXH}')
        self.im = self.im.crop((0, 0, W, self.h))
    def save(self):
        self.im.save(os.path.join(ROOT, 'cards', self.name + '.png'))
        faces = ''.join(f"@font-face{{font-family:{n};src:url(../build/fonts/{f}) format('woff2');font-weight:100 900}}" for n, f in FONTS.items())
        with open(os.path.join(ROOT, 'cards', self.name + '.html'), 'w', encoding='utf-8') as f:
            f.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{html.escape(KICK)} ({self.n} / {self.of})</title><style>{faces}body{{margin:0;background:{PAPER}}}svg{{display:block}}</style>\n'
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}">\n' + '\n'.join(self.svg) + '\n</svg></html>\n')

CROP_ROWS = []
def q(key, k='r', s=None, col=INK): return ('"' + Q[key] + '"', k, s or SIZE['body'], col, 'quotation', key)

def arrow(c, x, y):
    c.rect('arrow', x, y - 4, x + 84, y + 4, MUTED)
    c.dr.polygon([(x + 78, y - 22), (x + 116, y), (x + 78, y + 22)], fill=MUTED)
    c.svg.append(f'<polygon points="{x + 78},{y - 22} {x + 116},{y} {x + 78},{y + 22}" fill="{MUTED}"/>')

def H(*parts):
    """A headline: strings in ink; a tuple (words, key) is a quotation in the accent."""
    return [(p, 'h', SIZE['headline'], INK, 'headline', '') if isinstance(p, str) else (p[0], 'h', SIZE['headline'], ACCENT_TEXT, 'headline quotation', p[1]) for p in parts]

def pieces(*keys):
    """Excerpts of one passage, each in its own quotation marks, three dots where words are left out."""
    out = []
    for k in keys: out += ([(' ... ', 'r', SIZE['body'], INK, 'gap', '')] if out else []) + [q(k)]
    return out

ROWS = [('B1', ['B1a'], ['a1', 'a2']), ('B2', ['B2a', 'B2b'], ['b']), ('B3', ['B3a', 'B3b', 'B3c'], ['c']),
        ('B4', ['B4a', 'B4b', 'B4c'], ['d']), ('B5', ['B5a', 'B5b', 'B5c', 'B5d'], ['e1', 'e2'])]

def card_1(n):
    c = Card('card_1_the_bill_and_the_objections', 1, n)
    y = c.head(H('The Epstein files veto: five constitutional objections, and the bill the President says will be signed'))
    y = c.crops(y, ['c1_fourth']) + 16
    y = c.text(MARGIN, y, [('The signed message, page 3', 'b', SIZE['small'], MUTED, 'page label', '')], 2000) + 18
    LW, AX, RX = 1235, 1400, 1555
    c.rule(y); y += 20
    c.text(MARGIN, y, [('H.R. 185, ENROLLED BILL', 'b', SIZE['small'], MUTED, 'column head', '')], LW)
    y = c.text(RX, y, [('WHAT THE MESSAGE OBJECTS', 'b', SIZE['small'], MUTED, 'column head', '')], W - MARGIN - RX) + 10
    for i, (para, left, right) in enumerate(ROWS, 1):
        c.rule(y); y += 20
        pg = locate(right[0])[2][0]
        yl = c.text(MARGIN, y, [(f'{i}. {PARA[para][0]} ', 'x', SIZE['body'], INK, 'row label', '')] + pieces(*left), LW, 1.15)
        arrow(c, AX, y + 46)
        yr = c.text(RX, y, pieces(*right) + [(f' p. {pg}', 'b', SIZE['small'], MUTED, 'page label', '')], W - MARGIN - RX, 1.15)
        y = max(yl, yr) + 18
    c.rule(y); y += 22; top = y
    y = c.text(MARGIN + 50, y, [('What the President says will be signed: ', 'x', SIZE['body'], ACCENT_TEXT, 'row label', ''), q('if'),
                                (' ... ', 'r', SIZE['body'], INK, 'gap', ''), q('sign', 'x', None, ACCENT_TEXT), (' p. 5', 'b', SIZE['small'], MUTED, 'page label', '')], W - 2 * MARGIN - 50, 1.15)
    c.rect('accent bar', MARGIN, top + 4, MARGIN + 20, y - 4, ACCENT)
    c.foot(y + 14); return c

def objection(c, y, i, topic, key, crops, page, gap):
    y = c.text(MARGIN, y, [(f'{i}. {topic} ', 'x', SIZE['quote'], ACCENT_TEXT, 'row label', ''), (f' page {page}', 'b', SIZE['small'], MUTED, 'page label', '')], W - 2 * MARGIN, 1.2)
    y = c.text(MARGIN, y, [q(key, 'r', SIZE['quote'] if gap else SIZE['body'])], W - 2 * MARGIN, 1.17) + 16 + gap
    return c.crops(y, crops) + 30 + gap

def card_2(n):
    GAP = 2
    c = Card('card_3_the_objections_on_the_signed_pages_a', 3, n)
    y = c.head(H('What the Epstein files veto says Congress cannot do'))
    y = objection(c, y, 1, 'Confidential records', 'a', ['c2_a'], 3, GAP)
    y = objection(c, y, 2, 'Classified files', 'b_long', ['c2_b'], 4, GAP)
    y = objection(c, y, 3, 'Standing to sue', 'c_long', ['c2_c'], 4, GAP)
    c.foot(y); return c

def card_2b(n):
    c = Card('card_4_the_objections_on_the_signed_pages_b', 4, n)
    y = c.head(H('The Epstein files veto objects to State officials over Federal Officials, and to criminal penalties')) + 30
    y = objection(c, y, 4, "State officials' role", 'd_long', ['c2b_d'], 4, 14)
    y = objection(c, y, 5, 'Criminal penalties', 'e_long', ['c2b_e'], 5, 14)
    c.foot(y); return c

def card_3(n):
    """What the President says will be signed (round 1's card 3), the cost row replaced by the fact sheet of the next day."""
    c = Card('card_2_what_he_will_sign', 2, n)
    y = c.head(H(('"' + Q['sign'] + '"', 'sign'), ' What the Epstein files veto asks of a new bill'))
    y = c.crops(y, ['c3_sign']) + 14
    y = c.text(MARGIN, y, [('The signed message, page 5', 'b', SIZE['small'], MUTED, 'page label', '')], 2000) + 18
    for k in ('l1', 'l2', 'l3', 'l4'):
        c.rule(y); y += 18
        c.rect('bullet', MARGIN, y + 28, MARGIN + 28, y + 56, ACCENT)
        y = c.text(MARGIN + 80, y, [q(k, 'x' if k == 'l1' else 'r', SIZE['quote'])], W - 2 * MARGIN - 80, 1.15) + 16
    c.rule(y); y += FS_GAP[0]
    y = c.text(MARGIN, y, [("THE NEXT DAY: THE WHITE HOUSE'S FACT SHEET, DEC. 17, 2026", 'b', SIZE['small'], ACCENT_TEXT, 'column head', '')], W - 2 * MARGIN) + FS_GAP[1]
    y = c.crop_fs(y) + FS_GAP[2]
    y = c.text(MARGIN, y, [('The White House, fact sheet, Dec. 17, 2026 (web page)', 'b', SIZE['small'], MUTED, 'page label', '')], 2600) + FS_GAP[3]
    c.end(y); return c
FS_GAP = (18, 8, 12, 40)

def tsv(name, rows):
    with open(os.path.join(ROOT, name), 'w', encoding='utf-8') as f:
        f.write('\t'.join(rows[0]) + '\n')
        for r in rows: f.write('\t'.join(str(v) for v in r.values()) + '\n')

def main():
    os.makedirs(os.path.join(ROOT, 'cards'), exist_ok=True)
    try:
        for k in Q: locate(k)
        cards = []
        for fn in (card_1, card_3, card_2, card_2b):
            c = fn(4); c.save(); cards.append(c); print(c.name, W, c.h, round(c.h / W, 3))
    except Refused as e: print('REFUSED:', e); return 2
    except CannotDraw as e: print('CANNOT DRAW:', e); return 3
    tsv('elements.tsv', [e for c in cards for e in c.el]); tsv('layout.tsv', [e for c in cards for e in c.lay]); tsv('crops.tsv', CROP_ROWS)
    used = {e['quotation'] for c in cards for e in c.el if e['quotation']} | {k for v in CROPS.values() for k in v[4]} | {'fs'}
    rows = []
    for k in Q:
        if k in used:
            s, e, p = locate(k); rows.append(dict(quotation=k, source='enrolled bill' if source(k) is BILL else 'fact sheet' if source(k) is FS else 'message', page_or_section=','.join(map(str, p)), start=s, end=e, words=Q[k], cards=','.join(c.name for c in cards if any(x['quotation'] == k for x in c.el) or any(v[0] == c.name and k in v[4] for v in CROPS.values()) or (k == 'fs' and any(r['crop'] == 'c2_factsheet' and r['card'] == c.name for r in CROP_ROWS)))))
    tsv('quotations.tsv', rows); return 0

if __name__ == '__main__': sys.exit(main())
