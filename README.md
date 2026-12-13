# Restricciones para camiones · España

Archivo con las restricciones para camiones de España sacadas de OpenStreetMap:
altura, peso, peso por eje, anchura y longitud máximas, prohibido camiones o solo carga y descarga,
mercancías peligrosas (ADR) y peajes. Lo usa la app «Centro de rutas camión» sin internet.

- `restricciones-es.json.gz`: el archivo (JSON comprimido con gzip).
- `restricciones-es-estado.json`: fecha de los datos, fuente y número de vías, puntos y peajes.
- Se renueva solo cada lunes con GitHub Actions (`.github/workflows/restricciones.yml`), a partir del
  extracto de España de Geofabrik (o, si no responde o va a menos de 2 MB/s, del espejo de OpenStreetMap Francia;
  el 13/12/2026 Geofabrik iba a 0,6 MB/s desde GitHub y Francia a 36 MB/s).

Este repositorio no contiene ningún dato personal.

## Licencia de los datos

Datos © OpenStreetMap contributors, disponibles bajo la Open Database License (ODbL) 1.0:
https://www.openstreetmap.org/copyright · https://opendatacommons.org/licenses/odbl/1-0/

El archivo `restricciones-es.json.gz` es una base de datos derivada de OpenStreetMap y se distribuye
bajo la misma licencia ODbL 1.0.

Los datos de OpenStreetMap pueden estar incompletos o equivocados: manda siempre la señal de la carretera.
