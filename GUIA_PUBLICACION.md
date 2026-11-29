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
