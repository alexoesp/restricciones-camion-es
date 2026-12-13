#!/usr/bin/env python3
# Fabrica restricciones-es.json.gz: restricciones para camiones de España sacadas de OpenStreetMap.
# Datos: © OpenStreetMap contributors, licencia ODbL 1.0 (https://www.openstreetmap.org/copyright).
# Uso: python3 hacer_restricciones.py camion.geojsonseq espana.poly FECHA_DATOS FUENTE salida.json.gz
# (camion.geojsonseq sale de «osmium tags-filter» + «osmium export», ver el flujo de GitHub Actions)
import json, re, sys, gzip, datetime

HW = re.compile(r'^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street|road)(_link)?$')
MAX = ('maxheight', 'maxweight', 'maxwidth', 'maxlength', 'maxaxleload')
HAZ = re.compile(r'^hazmat(:water|:explosive|:[A-E])?$')

def limita(t):
    """Etiquetas que pueden limitar a un camión (lo mismo que mira la app en evaluar())."""
    out = {k: t[k] for k in MAX if k in t}
    if t.get('hgv') in ('no', 'destination', 'delivery', 'agricultural', 'private'): out['hgv'] = t['hgv']
    for k, v in t.items():
        if HAZ.match(k) and (v == 'no' or (k == 'hazmat' and v == 'destination')): out[k] = v
    return out

def leer_poly(ruta, tol=0.01):
    """Contorno de la zona del extracto (.poly de Geofabrik u OSM-FR), simplificado. Anillos de [lat, lon]."""
    anillos, actual = [], None
    for l in open(ruta, encoding='utf-8').read().split('\n')[1:]:
        l = l.strip()
        if not l: continue
        if l == 'END':
            if actual is None: break
            if not neg and len(actual) > 2: anillos.append(actual)
            actual = None
        elif actual is None: actual = []; neg = l.startswith('!')
        else: lon, lat = map(float, l.split()[:2]); actual.append((lat, lon))
    def dp(p):   # Douglas-Peucker
        if len(p) < 3: return p
        (a, b), (c, d) = p[0], p[-1]; L = ((c - a) ** 2 + (d - b) ** 2) ** .5 or 1e-12
        dm, im = 0, 0
        for i in range(1, len(p) - 1):
            x, y = p[i]; dd = abs((c - a) * (b - y) - (a - x) * (d - b)) / L
            if dd > dm: dm, im = dd, i
        return dp(p[:im + 1])[:-1] + dp(p[im:]) if dm > tol else [p[0], p[-1]]
    def anillo(r):   # cerrado: se parte por el punto más lejano al primero y se simplifica cada mitad
        k = max(range(len(r)), key=lambda i: (r[i][0] - r[0][0]) ** 2 + (r[i][1] - r[0][1]) ** 2)
        return dp(r[:k + 1])[:-1] + dp(r[k:] + [r[0]])
    return [[[round(x, 3), round(y, 3)] for x, y in anillo(r)] for r in anillos]

def main(geo, poly, fecha, fuente, salida):
    w, n, p = [], [], []
    for l in open(geo, encoding='utf-8'):
        f = json.loads(l.lstrip('\x1e')); t = f['properties']; g = f['geometry']; oid = f.get('id') or t.get('@id')
        if g['type'] == 'LineString':
            if not HW.match(t.get('highway', '')): continue
            lt = limita(t)
            if lt: w.append([oid, lt, [round(c, 5) for x, y in g['coordinates'] for c in (y, x)]])
        elif g['type'] == 'Point':
            x, y = g['coordinates']
            if t.get('barrier') == 'toll_booth': p.append([oid, t.get('name', ''), round(y, 5), round(x, 5)])
            lt = {k: t[k] for k in ('maxheight', 'maxweight', 'maxwidth', 'maxlength') if k in t}
            if lt: n.append([oid, lt, round(y, 5), round(x, 5)])
    if len(w) < 15000 or len(n) < 1000:   # algo ha ido mal: mejor no publicar que publicar un archivo cojo
        sys.exit(f'ARCHIVO INCOMPLETO: {len(w)} vías, {len(n)} puntos. No se publica.')
    d = {'ver': 1, 'fecha': fecha, 'generado': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
         'fuente': fuente, 'licencia': '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright',
         'poly': leer_poly(poly), 'w': w, 'n': n, 'p': p}
    b = json.dumps(d, separators=(',', ':'), ensure_ascii=False).encode()
    open(salida, 'wb').write(gzip.compress(b, 9, mtime=0))
    json.dump({k: d[k] for k in ('ver', 'fecha', 'generado', 'fuente', 'licencia')} | {'vias': len(w), 'puntos': len(n), 'peajes': len(p), 'bytes': len(b)},
              open(salida.replace('.json.gz', '-estado.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(w)} vías, {len(n)} puntos, {len(p)} peajes · {len(b)/1e6:.1f} MB · comprimido {len(gzip.compress(b, 9))/1e6:.2f} MB')

if __name__ == '__main__': main(*sys.argv[1:6])
