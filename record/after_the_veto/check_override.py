"""Check that every quotation in OVERRIDE.tsv is found again, letter for letter, in its saved page.

Usage (from the tree's top folder): python3 -I record/after_the_veto/check_override.py record/after_the_veto/OVERRIDE.tsv
Column 3 is the quotation, column 4 starts with the saved file (relative to this folder; an absolute path is refused),
then ' :: ' and where in it. Page text: tags stripped, HTML entities decoded, runs of whitespace made one space;
JSON: every string value, so treated. A planted false quotation is checked too and must be NOT FOUND.
"""
import html, json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))

def norm(s):
    return re.sub(r'\s+', ' ', s).strip()

def strip_markup(t):
    t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    return html.unescape(t)

def page_text(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    if path.endswith('.json'):
        out = []
        def walk(o):
            if isinstance(o, dict):
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
            elif isinstance(o, str):
                out.append(strip_markup(o))
        walk(json.loads(raw))
        return norm(' \n '.join(out))
    if path.endswith(('.html', '.htm', '.xml')):
        return norm(strip_markup(raw))
    return norm(raw)

def resolve(f):
    if os.path.isabs(f):
        raise SystemExit('absolute path refused: ' + f)
    return os.path.join(BASE, f)

def main():
    rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1], encoding='utf-8')][1:]
    cache, bad = {}, 0
    planted = ['PLANTED', 'planted false quotation',
               'Blanche said the Justice Department will comply with every part of the new law',
               'cnn_20261217_veto_override_trump_epstein_bill__excerpts.txt :: planted']
    for i, r in enumerate(rows + [planted], start=1):
        q, src = r[2], r[3].split(' :: ')[0].strip()
        p = resolve(src)
        if p not in cache:
            cache[p] = page_text(p)
        found = norm(q) in cache[p]
        nwords = len(q.split())
        tag = 'FOUND' if found else 'NOT FOUND'
        label = 'planted' if r[0] == 'PLANTED' else f'row {i}'
        print(f'{tag}\t{label}\t{nwords} words\t{src}\t{q[:90]}')
        if r[0] != 'PLANTED' and (not found or nwords > 30):
            bad += 1
        if r[0] == 'PLANTED' and found:
            bad += 1
            print('CONTROL FAILED: the planted quotation was found')
    print(f'SUMMARY: {len(rows)} quotations checked, {bad} problems; planted control '
          f'{"reported NOT FOUND (control works)" if not (planted[2] in cache[resolve(planted[3].split(" :: ")[0])]) else "FOUND (control broken)"}')
    sys.exit(1 if bad else 0)

main()
