# La Olla

Menú semanal, lista de compras con precios y valor nutricional para Uruguay.

## Archivos
- `index.html`: la app (un solo archivo). Lee `prices.json` si está al lado; si no, usa precios de ejemplo.
- `actualizar_precios.py`: genera `prices.json` desde los datos abiertos del SIPC (MEF, catalogodatos.gub.uy). Solo usa la biblioteca estándar de Python.
- `mapeo_ingredientes.json`: expresiones que asocian productos del SIPC con los ingredientes de la app.
- `.github/workflows/actualizar-precios.yml`: corre el script cada semana y guarda el resultado.

## Puesta en marcha
1. Subí esta carpeta a un repositorio de GitHub y activá GitHub Pages (rama principal, carpeta raíz).
2. En la pestaña Actions, ejecutá "Actualizar precios" una vez a mano.
3. Abrí la página: la insignia dirá "Precios SIPC · fecha".

## Antes de confiar en los precios
El mapeo se validó contra el catálogo real de productos del SIPC (381 filas): 44 ingredientes de la app tienen producto equivalente. El SIPC no releva muzzarella, ricota, crema, leche, lentejas, garbanzos, avena, pechuga, cerdo, atún, miel ni cacao, y esos ingredientes usan precios de ejemplo. La polenta se aproxima con harina de maíz y la fruta con pera, durazno, ciruela, uva, kiwi, frutilla, melón, sandía y pomelo. Lo que no se pudo validar sin red es el archivo de precios del año: conviene correr una vez

    python3 actualizar_precios.py --diagnostico

y revisar los precios resultantes. Ver también `GUIA_PUBLICACION.md`.

## Cantidades y precios: qué se registra y qué se estima
- **Registrado por el SIPC (se usa tal cual):** el precio y la presentación de cada producto. Las frutas y verduras se registran por kilo y se muestran en gramos redondos (de a 50 g hasta 500 g, de a 100 g hasta 1 kg y de a 250 g más allá, siempre hacia arriba), con el precio de 100 g, 250 g, 500 g y 1 kg. Los productos envasados se compran en el envase que registra el SIPC: arroz, azúcar, harina (1 kg), fideos (500 g), sal (500 g), polenta (harina de maíz, 450 g), aceite (900 cc), pulpa de tomate (1 l), manteca (200 g), queso rallado (80 g), mayonesa (500 g), yogur (sachet de 1 l), huevos (media docena) y pan flauta (unidad de unos 215 g). El costo se calcula con envases enteros.
- **Registrado por unidad, sin peso:** lechuga, acelga, espinaca, brócoli, puerro y remolacha se registran en el SIPC como "1 unidad" o "atado 1 unidad". El precio por unidad es el del SIPC. El peso, que solo sirve para convertir los gramos de las recetas en unidades, se tomó de la web de Tienda Inglesa: lechuga crespa 250 g, palta Hass 300 g (confirmado también por Disco; una ficha vieja de Devoto/Géant decía 160 g), perejil 60 g (Devoto; el orgánico de Tienda Inglesa y Don Quico es de 80 g), espinaca envasada 320 g, acelga envasada 800 g, remolacha atado 1 kg y brócoli unos 500 g (Devoto lo publica en 600 g). Ajo (40 g), puerro y cebolla de verdeo no indican peso en ninguna web: son estimaciones. Disco publica algunas frutas y verduras como "aprox. 100 g" (zanahoria) o "aprox. 250 g" (zapallito), y los pesos de Ta-Ta no se pudieron leer. Ojo: el SIPC registra acelga y espinaca por atado y la web de Tienda Inglesa pesa la versión envasada, así que ese peso es una aproximación para el atado. Los pesos están en `UNITW` dentro de `index.html` y, los que tienen precio SIPC, también en `mapeo_ingredientes.json`; conviene mantenerlos iguales.
- **Lista de compras:** cada renglón muestra la cantidad en unidades de venta y el precio por unidad (c/u). Para los envases que no son de 1 kg o 1 l (por ejemplo 80, 200, 450 o 500 g) se agrega el valor por kilo como referencia. La leche se calcula por litro y los huevos por media docena y docena (la docena es dos medias docenas).
- Cada renglón de la lista muestra el producto SIPC que respalda el precio (campo `referencias` de `prices.json`).
- En las recetas, las cantidades de frutas y verduras se muestran redondeadas (a 10 g por debajo de 100 g y a 50 g por encima).

## Funciones
- Favoritas y excluidas: en cada receta, "Me gusta" la prioriza en los menús y "No la quiero" la saca (se revierte en Ajustes).
- La lista de compras muestra envases reales del SIPC (paquete de 1 kg, botella de 900 ml, etc.) para los productos que los tienen.
- Imprimir la lista desde la pestaña Compras.
- Despensa dentro de Ajustes.

## Recetas
119 recetas: 34 de desayuno, 52 de almuerzo, 39 de merienda y 55 de cena (algunas sirven para más de una comida). 31 están marcadas para la pestaña "Peques". Las de los dos recetarios usan sus valores de calorías, grasas y sodio; las propias se calculan con el peso de cada ingrediente.

## Otros productos

En la pestaña Compras, "Sumar otros productos" permite agregar a la lista aceite de oliva, de canola y de maíz, vinagres, mostaza, ketchup, mayonesa, condimentos, yerba mate, dulce de leche, café, té, galletitas, mermelada, miel, edulcorante, sacarina y stevia. Cada uno suma un envase con su precio. Sus precios son de ejemplo hasta que el SIPC los releve: el mapeo para aceites, vinagre, mostaza, ketchup, yerba y dulce de leche está en `mapeo_ingredientes.json`, pero no pude comprobar en el catálogo real que el SIPC los incluya (los condimentos secos seguro no).

## Imágenes de productos

Cada ingrediente muestra un ícono. Si querés fotos reales, poné una imagen cuadrada `fotos/<ingrediente>.jpg` (por ejemplo `fotos/cebolla.jpg`, `fotos/huevo.jpg`) junto a `index.html` al publicar en GitHub Pages: la app la usa sola y, si falta, deja el ícono. Los nombres son los códigos de `mapeo_ingredientes.json`. Usá fotos propias o con licencia libre.

## Recetas aptas (sin TACC, diabéticos, veganas)

Cada receta muestra un ícono cuando cumple, y en Ajustes se pueden mostrar solo las aptas. Los criterios salen de los ingredientes: **Sin TACC** si ninguno lleva gluten (trigo, avena, y también salsa de soja, copos de maíz azucarados, granola y galletitas); **Para diabéticos** si no tiene azúcar, miel, dulce de leche, mermelada, ketchup, pasas, copos ni galletitas y aporta hasta 60 g de hidratos por porción; **Vegana** si no lleva carne, pescado, lácteos, huevo ni miel. Es una orientación, no una indicación médica: en los envasados hay que verificar el sello Sin TACC y conviene consultar a un nutricionista.

## Presupuesto

En la pestaña Menú se escribe el presupuesto de la semana. La app arma el menú más barato que alcanza y después lo sube de nivel con recetas más completas hasta llegar al 95 % o más del monto, sin pasarse. Si el presupuesto es mayor al que pueden usar las recetas disponibles, avisa cuánto usa; si es menor al mínimo posible, avisa cuánto se pasa.

## Porciones

La app se calcula para 1, 2 o 4 personas (Ajustes). En cada receta se puede elegir 1, 2 o 4 porciones. En las meriendas del recetario "Meriendas saludables" también está "Receta original", con el rendimiento y las cantidades completas del libro (por ejemplo, el wrap: 20 porciones, 480 g de harina). Las 20 recetas de Cocina Uruguay también tienen "Receta original", con el rendimiento que indica el libro (de 1 a 8 porciones).

## Gastos
La pestaña Gastos permite anotar lo que se gasta en comida, ver el total por semana (lunes a domingo) o por mes, compararlo con el presupuesto y ver el desglose por lugar. El presupuesto mensual es el semanal × 52 ÷ 12. El gráfico de barras muestra los últimos 8 períodos contra el presupuesto; tocar una barra selecciona ese período. Los datos se guardan solo en el navegador del dispositivo; se pueden respaldar y restaurar en formato CSV desde la misma pestaña.

## Cadenas
El script unifica sucursales por cadena usando el campo `cadena` del SIPC. Frog y Kinko figuran con ese nombre; "Ta - Ta" y "Geant" se normalizan, y "Devoto Express" queda separada de "Devoto". Una cadena aparece en la app si tiene precio para al menos 6 ingredientes (`--min-ingredientes-cadena`).

## Límites
- El SIPC publica sus datos abiertos de forma trimestral; los informes mensuales salen antes pero en planilla. Los precios son promedios de locales relevados, sin ofertas.
- Los sitios de las cadenas (Disco, Tienda Inglesa, Frog, Kinko, etc.) no se consultan: no se pudieron revisar sus términos de uso y desde el entorno de desarrollo no hay acceso a la red.
- Los recetarios (Intendencia de Montevideo, Meriendas saludables) no declaran licencia: conviene pedir autorización antes de publicar la app. 
