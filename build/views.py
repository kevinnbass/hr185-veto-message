#!/usr/bin/env python3
"""views.py: views/ of every card at 1200, 430 and 390 px wide, VIEWS.tsv (source sha256 of each) and contact_sheet.png.  python3 -I build/views.py"""
import hashlib, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = ('card_1_the_bill_and_the_objections', 'card_2_what_he_will_sign', 'card_3_the_objections_on_the_signed_pages_a', 'card_4_the_objections_on_the_signed_pages_b')
os.makedirs(os.path.join(R, 'views'), exist_ok=True); rows = ['view\tsource\tsource_sha256\tview_sha256']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ims = []
for n in N:
    src = os.path.join(R, 'cards', n + '.png'); im = Image.open(src).convert('RGB'); ims.append(im)
    for w in ((3000, 1200, 430, 390) if n.startswith('card_2') else (1200, 430, 390)):
        v = os.path.join(R, 'views', f'{n}_{w}.png'); im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(v)
        rows.append(f'views/{n}_{w}.png\tcards/{n}.png\t{sha(src)}\t{sha(v)}')
open(os.path.join(R, 'views', 'VIEWS.tsv'), 'w').write('\n'.join(rows) + '\n')
w = 900; hs = [round(i.height * w / i.width) for i in ims]
s = Image.new('RGB', (4 * w + 5 * 40, max(hs) + 80), '#e1dcd0')
for k, (i, h) in enumerate(zip(ims, hs)): s.paste(i.resize((w, h), Image.LANCZOS), (40 + k * (w + 40), 40))
s.save(os.path.join(R, 'contact_sheet.png')); print('views', len(rows) - 1, 'contact sheet', s.size)
