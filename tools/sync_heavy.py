#!/usr/bin/env python3
"""Copy the boat list from boats.html (the Boat Board) into heavy.html (Heavy Load page).

Run this every time boats.html changes, so both pages show the same boats,
numbers and FollowMe positions.  Usage:  python3 tools/sync_heavy.py
"""
import json, re, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
boats_src = (root / 'boats.html').read_text()
i = boats_src.index('const BOATS=') + len('const BOATS=')
BOATS, _ = json.JSONDecoder().raw_decode(boats_src[i:])

def slug(n):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', n.lower()))

routes = {}
for b in BOATS:
    t = (b.get('t') or '').lower()
    if 'speed' in t or 'launch' in t:
        continue  # speedboats never carry heavy loads
    for isl in b.get('i') or []:
        routes.setdefault(isl, []).append([b['n'], b.get('p') or '', b.get('id') or slug(b['n'])])
# extra routes kept from the Heavy Load page (stores, atoll groups, boats Mumtaz used) - not on the Boat Board
extra_path = root / 'tools' / 'heavy_extra_routes.json'
if extra_path.exists():
    for isl, lst in json.loads(extra_path.read_text()).items():
        cur = routes.setdefault(isl, [])
        for n, p in lst:
            if not any(r[0] == n for r in cur):
                cur.append([n, p, slug(n)])
# every boat id (incl. speedboats / Handheygiri) so positions are found under the right key
ids = {b['n']: (b.get('id') or slug(b['n'])) for b in BOATS}

heavy_path = root / 'heavy.html'
h = heavy_path.read_text()
h, n1 = re.subn(r'const ROUTES=\{.*?\};\n', 'const ROUTES=' + json.dumps(routes, ensure_ascii=False) + ';\n', h, count=1, flags=re.S)
h, n2 = re.subn(r'const BIDS=\{.*?\};\n', 'const BIDS=' + json.dumps(ids, ensure_ascii=False) + ';\n', h, count=1, flags=re.S)
if n1 != 1 or n2 != 1:
    raise SystemExit(f'ROUTES/BIDS not found in heavy.html ({n1},{n2})')
heavy_path.write_text(h)
print(f'heavy.html: {len(routes)} islands, {sum(len(v) for v in routes.values())} boat routes, {len(ids)} boat ids')
