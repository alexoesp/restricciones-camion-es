#!/usr/bin/env python3
"""Mapa de rutas de España para calcular sin conexión (Valhalla), en trozos para el teléfono.

Uso: hacer_mapa_rutas.py <carpeta de salida> <fecha del extracto> <etiqueta de la entrega> <extracto.osm.pbf>...
Necesita pyvalhalla (3.9.3) y osmium (4.4.0) de PyPI.

1. Quita lo que un camión no usa (sendas, caminos agrícolas, pasillos de aparcamiento, entradas particulares).
2. Fabrica las teselas de rutas de Valhalla y las junta en un tar.
3. Calcula rutas de prueba de camión. Si una falla, termina con error y no se publica nada.
4. Parte el tar en trozos de 64 MiB, comprime cada uno (xz) y escribe rutas-es-estado.json con su SHA-256.
"""
import hashlib, json, lzma, os, pathlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import osmium
import valhalla
from valhalla.config import get_config

REPO = 'https://github.com/alexoesp/restricciones-camion-es/releases/download/'
TROZO = 64 << 20
FUERA = {'footway', 'path', 'steps', 'cycleway', 'pedestrian', 'track', 'corridor', 'bridleway', 'construction', 'proposed',
         'platform', 'elevator', 'raceway', 'bus_guideway'}
SERVICIO = {'parking_aisle', 'driveway', 'drive-through', 'emergency_access'}
CAMION = {'height': 4.0, 'width': 2.55, 'length': 16.5, 'weight': 44, 'axle_count': 5}
# nombre, salida, llegada, km mínimos y máximos. El túnel de Cartagena (3,5 m) mide 2 km: un camión de 4 m tiene que rodearlo
PRUEBAS = [
    ('Túnel de Cartagena, con 4 m', (37.5946, -0.9695), (37.5819, -0.9738), 5, 25),
    ('Cartagena - Vigo', (37.6, -0.98), (42.2406, -8.7207), 950, 1200),
    ('Cartagena - San Sebastián', (37.6, -0.98), (43.3183, -1.9812), 750, 950),
    ('Cartagena - Barcelona', (37.6, -0.98), (41.35, 2.15), 550, 700),
    ('Mallorca', (39.5696, 2.6502), (39.8520, 3.1230), 45, 80),
    ('Tenerife', (28.4636, -16.2518), (28.0500, -16.7170), 60, 120),
    ('Gran Canaria', (28.1235, -15.4363), (27.7606, -15.5860), 40, 80),
    ('Ceuta', (35.8883, -5.3162), (35.8700, -5.3400), 2, 12),
    ('Melilla', (35.2923, -2.9381), (35.2700, -2.9450), 2, 12),
]


def filtrar(origen, destino):
    n = 0
    claves = osmium.filter.KeyFilter('highway', 'route', 'restriction', 'restriction:hgv')
    with osmium.BackReferenceWriter(str(destino), ref_src=str(origen), overwrite=True, relation_depth=0) as w:
        for o in osmium.FileProcessor(str(origen), osmium.osm.WAY | osmium.osm.RELATION).with_filter(claves):
            g = o.tags
            via = g.get('highway')
            if o.is_way():
                if (not via and g.get('route') != 'ferry') or via in FUERA or (via == 'service' and g.get('service') in SERVICIO):
                    continue
            elif not g.get('type', '').startswith('restriction'):
                continue
            w.add(o)
            n += 1
    print(f'{origen}: {n} elementos', flush=True)


def herramienta(nombre, *args):
    # pyvalhalla busca sus programas en el PATH: se añade la carpeta de este Python
    carpeta = pathlib.Path(sys.executable).parent
    subprocess.run([str(carpeta / nombre), *map(str, args)], check=True, env={**os.environ, 'PATH': f"{carpeta}{os.pathsep}{os.environ['PATH']}"})


def probar(cfg):
    actor, mal = valhalla.Actor(str(cfg)), 0
    for nombre, a, b, minimo, maximo in PRUEBAS:
        try:
            km = actor.route({'locations': [{'lat': a[0], 'lon': a[1]}, {'lat': b[0], 'lon': b[1]}], 'costing': 'truck',
                              'costing_options': {'truck': CAMION}, 'units': 'kilometers'})['trip']['summary']['length']
            bien = minimo <= km <= maximo
        except Exception as e:  # noqa: BLE001 (se cuenta como fallo y se enseña)
            km, bien = str(e), False
        mal += not bien
        print('bien' if bien else 'MAL ', nombre, km, flush=True)
    if mal:
        sys.exit(f'{mal} rutas de prueba fallan: no se publica')


def main():
    salida, fecha, etiqueta, extractos = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4:]
    salida.mkdir(parents=True, exist_ok=True)
    trabajo = salida / 'trabajo'
    trabajo.mkdir(exist_ok=True)
    ligeros = []
    for i, x in enumerate(extractos):
        ligeros.append(trabajo / f'{i}.osm.pbf')
        if not ligeros[-1].exists():
            filtrar(x, ligeros[-1])
    tar, cfg = trabajo / 'rutas-es.tar', get_config('', '')
    m = cfg['mjolnir']
    m.update(tile_extract=str(tar), tile_dir=str(trabajo / 'teselas'), include_bicycle=False, include_pedestrian=False, include_construction=False, admin='', timezone='', traffic_extract='', landmarks='')
    m['data_processing']['use_admin_db'] = False
    fcfg = trabajo / 'valhalla.json'
    fcfg.write_text(json.dumps(cfg))
    herramienta('valhalla_build_tiles', '-c', fcfg, *ligeros)
    herramienta('valhalla_build_extract', '-c', fcfg, '-O')
    probar(fcfg)

    # los trozos se numeran por orden: el teléfono los descomprime y los añade uno detrás de otro
    total, todo, trozos = tar.stat().st_size, hashlib.sha256(), []
    with open(tar, 'rb') as f, ThreadPoolExecutor(os.cpu_count()) as grupo:
        def comprime(i, crudo):
            x = lzma.compress(crudo, preset=6)
            nombre = f'rutas-es-{i:02d}.xz'
            (salida / nombre).write_bytes(x)
            return {'nombre': nombre, 'bytes': len(x), 'sha256': hashlib.sha256(x).hexdigest(), 'mide': len(crudo)}
        tareas = []
        while crudo := f.read(TROZO):
            todo.update(crudo)
            tareas.append(grupo.submit(comprime, len(tareas), crudo))
        trozos = [t.result() for t in tareas]
    estado = {'ver': 1, 'fecha': fecha, 'generado': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'licencia': '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright',
              'motor': 'Valhalla ' + valhalla.__version__, 'base': REPO + etiqueta + '/', 'mide': total, 'sha256': todo.hexdigest(),
              'bytes': sum(t['bytes'] for t in trozos), 'trozos': trozos}
    (salida / 'rutas-es-estado.json').write_text(json.dumps(estado, ensure_ascii=False, indent=1) + '\n')
    print(f"{total / 1e6:.0f} MB en el teléfono, {estado['bytes'] / 1e6:.0f} MB de descarga, {len(trozos)} trozos")


if __name__ == '__main__':
    t0 = time.time()
    main()
    print(f'{time.time() - t0:.0f} s')
