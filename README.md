# Restricciones para camiones · España

Archivo con las restricciones para camiones de España sacadas de OpenStreetMap:
altura, peso, peso por eje, anchura y longitud máximas, prohibido camiones o solo carga y descarga,
mercancías peligrosas (ADR) y peajes. Lo usa la app «Centro de rutas camión» sin internet.

- `restricciones-es.json.gz`: el archivo (JSON comprimido con gzip).
- `restricciones-es-estado.json`: fecha de los datos, fuente y número de vías, puntos y peajes.
- Se renueva solo cada lunes con GitHub Actions (`.github/workflows/restricciones.yml`), a partir del
  extracto de España de Geofabrik (o, si no responde o va a menos de 2 MB/s, del espejo de OpenStreetMap Francia;
  el 13/12/2026 Geofabrik iba a 0,6 MB/s desde GitHub y Francia a 36 MB/s).

## Mapa de rutas de España (para calcular sin conexión)

Teselas de rutas de [Valhalla](https://github.com/valhalla/valhalla) de España entera (península, Baleares, Canarias, Ceuta y
Melilla), para que la app calcule una ruta de camión en el teléfono cuando no hay cobertura.

- `rutas-es-estado.json`: fecha de los datos, tamaño y lista de trozos con su SHA-256.
- Los trozos (`rutas-es-NN.xz`) están en las [entregas](../../releases). Cada uno son 64 MiB de un archivo tar, comprimidos con xz;
  descomprimidos y unidos por orden forman el tar que abre Valhalla (`mjolnir.tile_extract`).
- No llevan sendas, caminos agrícolas, pasillos de aparcamiento ni entradas particulares.
- Se rehace solo el día 2 de cada mes (`.github/workflows/mapa-rutas.yml`, con `hacer_mapa_rutas.py`). Si alguna de las rutas de
  prueba no sale bien, no se publica y sigue valiendo el mapa anterior.

Este repositorio no contiene ningún dato personal.

## Licencia de los datos

Datos © OpenStreetMap contributors, disponibles bajo la Open Database License (ODbL) 1.0:
https://www.openstreetmap.org/copyright · https://opendatacommons.org/licenses/odbl/1-0/

El archivo `restricciones-es.json.gz` y el mapa de rutas son bases de datos derivadas de OpenStreetMap y se distribuyen
bajo la misma licencia ODbL 1.0.

Los datos de OpenStreetMap pueden estar incompletos o equivocados: manda siempre la señal de la carretera.
