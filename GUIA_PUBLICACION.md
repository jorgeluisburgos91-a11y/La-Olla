# Publicar La Olla con precios actualizados (GitHub Pages)

1. Creá una cuenta en github.com (si no tenés) y un repositorio nuevo, por ejemplo `la-olla`, público.
2. Subí todo el contenido de esta carpeta, incluida la carpeta oculta `.github`. Desde la web: "Add file" → "Upload files" y arrastrá los archivos. Si la carpeta `.github` no se sube desde la web, creá el archivo a mano: "Add file" → "Create new file", nombre `.github/workflows/actualizar-precios.yml`, y pegá el contenido.
3. En el repositorio: Settings → Pages → "Deploy from a branch" → rama `main`, carpeta `/ (root)` → Save. Tu app queda en `https://TU-USUARIO.github.io/la-olla/`.
4. En Settings → Actions → General → "Workflow permissions", elegí "Read and write permissions".
5. En la pestaña Actions, elegí "Actualizar precios" → "Run workflow". Cuando termine, el repositorio tendrá un `prices.json`.
6. Abrí la app: la insignia de arriba debería decir "Precios SIPC · fecha". Desde ahí se actualiza sola cada lunes.

## Revisión recomendada la primera vez
Descargá el repositorio y corré en tu computadora:

    python3 actualizar_precios.py --diagnostico

Mirá qué productos del SIPC se asignaron a cada ingrediente y los precios resultantes. Si algo no cuadra (por ejemplo un precio por kilo absurdo), ajustá `mapeo_ingredientes.json`.

## Si el paso "Generar prices.json" falla al descargar el SIPC
El script ahora reintenta cuatro veces, se presenta como un navegador y, si cambió la dirección de un archivo, la busca en el catálogo. Si igual falla, es probable que el sitio del Estado bloquee los servidores de GitHub. Plan B, desde tu computadora:

1. Instalá Python 3 (python.org) si no lo tenés.
2. Descargá del repositorio `actualizar_precios.py` y `mapeo_ingredientes.json` (en la misma carpeta).
3. Abrí una terminal en esa carpeta y corré: `python3 actualizar_precios.py` (en Windows, `py actualizar_precios.py`). Se crea `prices.json`.
4. En el repositorio: "Add file" → "Upload files" → subí ese `prices.json` → Commit changes.
5. Recargá la app: la insignia debería decir "Precios SIPC" con la fecha. Repetí el proceso cuando quieras actualizar (por ejemplo una vez por semana).

Si tampoco te deja descargar desde tu computadora, bajá a mano los archivos `productos.csv`, `establecimiento.csv` y `precios_2026.csv` del catálogo de datos abiertos y corré: `python3 actualizar_precios.py --productos productos.csv --establecimientos establecimiento.csv --precios precios_2026.csv`.
