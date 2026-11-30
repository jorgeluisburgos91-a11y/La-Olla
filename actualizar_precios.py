#!/usr/bin/env python3
"""
Genera prices.json para La Olla a partir de los datos abiertos del SIPC
(Sistema de Información de Precios al Consumidor, Ministerio de Economía y Finanzas).

Fuente: https://catalogodatos.gub.uy/dataset/c2edcd30-8a99-45da-b208-b76056de430e
Licencia de los datos: Licencia de Datos Abiertos de Gobierno de Uruguay.

Uso:
  python actualizar_precios.py                       # baja los datos del año en curso y escribe prices.json
  python actualizar_precios.py --dias 14 --anio 2026
  python actualizar_precios.py --productos p.csv --establecimientos e.csv --precios precios_2026.csv   # archivos locales
  python actualizar_precios.py --listar-productos    # lista los nombres de productos del SIPC para ajustar el mapeo
  python actualizar_precios.py --diagnostico         # muestra qué productos del SIPC se asignaron a cada ingrediente

Solo usa la biblioteca estándar de Python 3.8 o superior.
"""
import argparse
import csv
import datetime as dt
import io
import itertools
import json
import os
import re
import statistics
import time
import sys
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict

BASE = "https://catalogodatos.gub.uy/dataset/c2edcd30-8a99-45da-b208-b76056de430e/resource/"
URLS = {
    "productos": BASE + "03e4e104-5a4a-4597-988f-7ba6df749ff8/download/productos.csv",
    "establecimientos": BASE + "26a1743a-2a63-4712-a220-a5a19879e748/download/establecimiento.csv",
    "precios": BASE + "8226cb72-6ff0-4ed5-84a4-6eb7ee3be208/download/precios_{anio}.csv",
}
AQUI = os.path.dirname(os.path.abspath(__file__))


def sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower().strip()


CKAN = "https://catalogodatos.gub.uy/api/3/action/package_show?id=c2edcd30-8a99-45da-b208-b76056de430e"
CABECERAS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "text/csv,application/json,*/*",
    "Accept-Language": "es-UY,es;q=0.9",
}


def descargar(url, intentos=4):
    """Descarga con reintentos. Devuelve un objeto de bytes."""
    ultimo = None
    for n in range(1, intentos + 1):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=180)
        except urllib.error.HTTPError as e:
            ultimo = "HTTP %s" % e.code
            if e.code == 404:
                break
        except Exception as e:  # timeout, DNS, reset...
            ultimo = "%s: %s" % (type(e).__name__, e)
        print("  intento %d/%d falló (%s): %s" % (n, intentos, ultimo, url), file=sys.stderr)
        time.sleep(5 * n)
    raise IOError("%s -> %s" % (url, ultimo))


def url_por_catalogo(nombre_archivo):
    """Plan B: pregunta al catálogo (CKAN) cuál es hoy la URL del archivo."""
    datos = json.load(io.TextIOWrapper(descargar(CKAN, 2), encoding="utf-8"))
    for r in datos["result"]["resources"]:
        if nombre_archivo.lower() in (r.get("url") or "").lower() or nombre_archivo.lower() in (r.get("name") or "").lower():
            return r["url"]
    raise IOError("el catálogo no lista %s" % nombre_archivo)


def url_precios_reciente(anio):
    """Elige en el catálogo el archivo de precios más reciente (la URL fija quedaba desactualizada)."""
    try:
        datos = json.load(io.TextIOWrapper(descargar(CKAN, 3), encoding="utf-8"))
        os.makedirs(os.path.join(AQUI, "diagnostico"), exist_ok=True)
        with open(os.path.join(AQUI, "diagnostico", "recursos_catalogo.json"), "w", encoding="utf-8") as fh:
            json.dump([{k: r.get(k) for k in ("name", "url", "format", "last_modified", "created", "size")} for r in datos["result"]["resources"]], fh, ensure_ascii=False, indent=1)
        cand = []
        for r in datos["result"]["resources"]:
            txt = ((r.get("name") or "") + " " + (r.get("url") or "")).lower()
            if "precio" in txt and (r.get("url") or "").lower().split("?")[0].endswith((".csv", ".zip")) is not None and "anterior" not in txt:
                cand.append((r.get("last_modified") or r.get("created") or "", r.get("name") or "", r["url"]))
        cand.sort(reverse=True)
        print("Archivos de precios en el catálogo (más reciente primero):", file=sys.stderr)
        for c in cand[:8]:
            print("  %s | %s | %s" % c, file=sys.stderr)
        if cand:
            return cand[0][2]
    except Exception as e:
        print("No pude consultar el catálogo (%s); uso la dirección fija." % e, file=sys.stderr)
    return URLS["precios"].format(anio=anio)


def abrir(origen):
    """Abre una ruta local o una URL y devuelve un archivo de texto."""
    if os.path.exists(origen):
        raw = open(origen, "rb")
    else:
        try:
            raw = descargar(origen)
        except IOError as e1:
            try:
                raw = descargar(url_por_catalogo(os.path.basename(origen)))
            except Exception as e2:
                raise SystemExit(
                    "No pude descargar los datos del SIPC.\n  %s\n  Plan B: %s\n"
                    "Si el sitio bloquea las conexiones desde servidores del exterior (como los de GitHub), "
                    "corré este script en tu computadora (python3 actualizar_precios.py) o descargá los CSV "
                    "a mano y pasalos con --productos, --establecimientos y --precios." % (e1, e2))
    return decodificar(raw)


def decodificar(raw):
    buf = io.BufferedReader(raw) if not hasattr(raw, "peek") else raw
    muestra = buf.peek(1 << 16)[: 1 << 16]
    try:
        muestra.decode("utf-8")
        codif = "utf-8-sig"
    except UnicodeDecodeError as e:
        # un corte justo en medio de un carácter al final de la muestra no cuenta como error
        codif = "utf-8-sig" if e.start >= len(muestra) - 3 else "cp1252"
    return io.TextIOWrapper(buf, encoding=codif, errors="replace", newline="")


def pedir_rango(url, desde, hasta, intentos=4):
    """Descarga solo un tramo del archivo (HTTP Range). Devuelve (bytes, tamaño_total) o (None, None)."""
    ultimo = None
    for n in range(1, intentos + 1):
        try:
            req = urllib.request.Request(url, headers=dict(CABECERAS, Range="bytes=%d-%d" % (desde, hasta)))
            r = urllib.request.urlopen(req, timeout=300)
            if r.status != 206:
                return None, None
            total = int(r.headers.get("Content-Range", "bytes 0-0/0").rsplit("/", 1)[1])
            datos = bytearray()
            while True:
                bloque = r.read(1 << 20)
                if not bloque:
                    break
                datos += bloque
            esperado = hasta - desde + 1 if hasta < total else total - desde
            if len(datos) < esperado:
                raise IOError("descarga cortada: %d de %d bytes" % (len(datos), esperado))
            return bytes(datos), total
        except Exception as e:
            ultimo = e
            print("  rango, intento %d/%d falló: %s" % (n, intentos, e), file=sys.stderr)
            time.sleep(5 * n)
    print("  no se pudo pedir un tramo: %s" % ultimo, file=sys.stderr)
    return None, None


def leer_csv_cola(origen, mb):
    """El archivo de precios es enorme (más de 1 GB) y viene ordenado por fecha: los datos nuevos están
    al final. Si el servidor lo permite, se baja solo el final (últimos `mb` MB) en vez de todo."""
    if os.path.exists(origen) or mb <= 0:
        return leer_csv(origen)
    cab_bytes, total = pedir_rango(origen, 0, 16383)
    if not cab_bytes or not total or total <= mb * 1048576:
        return leer_csv(origen)
    encab = cab_bytes.split(b"\n", 1)[0] + b"\n"
    # El servidor corta las descargas largas (~37 MB): se baja en tramos chicos, cada uno con sus reintentos.
    TRAMO = 8 * 1048576
    ini = total - mb * 1048576
    partes = []
    while ini < total:
        fin = min(ini + TRAMO, total) - 1
        dato, _ = pedir_rango(origen, ini, fin, intentos=6)
        if not dato:
            print("  tramo %d-%d no se pudo bajar; se usa lo conseguido hasta acá" % (ini, fin), file=sys.stderr)
            break
        partes.append(dato)
        ini = fin + 1
    if not partes:
        return leer_csv(origen)
    cola = b"".join(partes)
    cola = cola.split(b"\n", 1)[1]  # descarta la línea cortada del comienzo
    print("Leyendo solo el final del archivo de precios: %d MB de %d MB" % (mb, total // 1048576), file=sys.stderr)
    f = decodificar(io.BytesIO(encab + cola))
    primera = f.readline()
    sep = ";" if primera.count(";") > primera.count(",") else ","
    lector = csv.reader(itertools.chain([primera], f), delimiter=sep)
    return [h.strip() for h in next(lector)], lector


def leer_csv(origen):
    """Lee un CSV detectando si separa con ; o con , (el SIPC usa ambos según el archivo)."""
    f = abrir(origen)
    primera = f.readline()
    sep = ";" if primera.count(";") > primera.count(",") else ","
    lector = csv.reader(itertools.chain([primera], f), delimiter=sep)
    cab = next(lector)
    return [h.strip() for h in cab], lector


def buscar_col(cab, *claves, excluir=()):
    norm = [sin_acentos(h) for h in cab]
    for clave in claves:
        for i, h in enumerate(norm):
            if clave in h and not any(x in h for x in excluir):
                return i
    raise SystemExit("No encontré una columna parecida a %s en %s" % (claves, cab))


def numero(txt):
    t = txt.strip().replace(" ", "")
    if not t or t.upper() in ("NA", "NULL"):
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


# ---------- cantidades ----------
RE_PESO = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|kgs|kilo|kilos|gr|grs|g|gramos)\b")
RE_VOL = re.compile(r"(\d+(?:\.\d+)?)\s*(lt|lts|l|litro|litros|cc|ml)\b")
RE_UNI = re.compile(r"(\d+(?:\.\d+)?)\s*(unidad|unidades|un|u)\b")


def cantidad(texto):
    """Devuelve (tipo, valor) con tipo 'kg', 'l' o 'u'. Los precios se llevan a pesos por kg o litro."""
    t = sin_acentos(texto).replace(",", ".")
    if "media docena" in t or "1/2 docena" in t:
        return "u", 6.0
    if "docena" in t:
        m = re.search(r"(\d+(?:\.\d+)?)\s*docena", t)
        return "u", 12.0 * (float(m.group(1)) if m else 1.0)
    m = RE_PESO.search(t)
    if m:
        v = float(m.group(1))
        return "kg", v if m.group(2) in ("kg", "kgs", "kilo", "kilos") else v / 1000.0
    m = RE_VOL.search(t)
    if m:
        v = float(m.group(1))
        return "l", v if m.group(2) in ("lt", "lts", "l", "litro", "litros") else v / 1000.0
    m = RE_UNI.search(t)
    if m:
        return "u", float(m.group(1))
    if "unidad" in t:
        return "u", 1.0
    return None, None


def precio_unitario(precio, regla, espec, nombre):
    tipo, valor = cantidad(espec)
    if tipo is None:
        tipo, valor = cantidad(nombre)
    if tipo is None or not valor:
        return None
    modo = regla.get("modo", "kg")
    if modo in ("kg", "l"):
        if tipo != modo:
            return None
        return precio / valor
    if modo == "unidad":
        if tipo != "u":
            return None
        kg = valor * regla["gramos_por_unidad"] / 1000.0
        return precio / kg
    return None


# Variantes de escritura del campo "cadena" del SIPC (ej.: "Ta - Ta"). Frog, Kinko, Disco, Devoto y Tienda Inglesa figuran con su nombre. Coincidencia exacta, para no mezclar "Devoto Express" con "Devoto".
ALIAS_CADENAS = {"ta - ta": "Ta-Ta", "ta-ta": "Ta-Ta", "tata": "Ta-Ta", "geant": "Géant",
                 "multi ahorro": "Multiahorro", "multiahorro": "Multiahorro",
                 "macromercado mayorista": "Macromercado", "tiendas 360": "Tiendas 360", "tienda 360": "Tiendas 360"}

def cargar_mapeo(ruta):
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    reglas = {}
    for ing, r in datos.items():
        if ing.startswith("_"):
            continue
        r = dict(r)
        r["_re"] = re.compile(r["patron"])
        r["_no"] = re.compile(r["excluir"]) if r.get("excluir") else None
        reglas[ing] = r
    return reglas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anio", type=int, default=dt.date.today().year)
    ap.add_argument("--dias", type=int, default=14, help="Ventana de días más recientes que se usan (por defecto 14)")
    ap.add_argument("--productos")
    ap.add_argument("--establecimientos")
    ap.add_argument("--precios")
    ap.add_argument("--mapeo", default=os.path.join(AQUI, "mapeo_ingredientes.json"))
    ap.add_argument("--salida", default=os.path.join(AQUI, "prices.json"))
    ap.add_argument("--cola-mb", type=int, default=200, help="Cuántos MB del final del archivo de precios bajar (0 = todo)")
    ap.add_argument("--incluir-ofertas", action="store_true", help="Incluye precios de oferta (por defecto se excluyen)")
    ap.add_argument("--min-observaciones", type=int, default=3)
    ap.add_argument("--min-ingredientes-cadena", type=int, default=6, help="Ingredientes con precio que necesita una cadena para aparecer (por defecto 6; las de cercanía como Frog o Kinko tienen menos surtido)")
    ap.add_argument("--listar-productos", action="store_true")
    ap.add_argument("--diagnostico", action="store_true")
    a = ap.parse_args()

    # --- productos ---
    cab, filas = leer_csv(a.productos or URLS["productos"])
    i_id = buscar_col(cab, "id.producto", "id")
    i_prod = buscar_col(cab, "producto", excluir=("id", "metadato"))
    i_marca = buscar_col(cab, "marca")
    i_esp = buscar_col(cab, "especificacion")
    productos = {}
    for f in filas:
        if len(f) <= max(i_id, i_prod, i_marca, i_esp):
            continue
        productos[f[i_id].strip()] = (f[i_prod].strip(), f[i_marca].strip(), f[i_esp].strip())
    if a.listar_productos:
        for pid, (p, m, e) in sorted(productos.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
            print("%s;%s;%s;%s" % (pid, p, m, e))
        return

    reglas = cargar_mapeo(a.mapeo)
    asignado = {}  # id producto -> (ingrediente, regla)
    for pid, (p, m, e) in productos.items():
        nombre = sin_acentos(p + " " + m)  # producto + marca (ej.: "Pescado fresco" + "bifes de merluz")
        for ing, r in reglas.items():
            if r["_re"].search(nombre) and not (r["_no"] and r["_no"].search(nombre)):
                asignado[pid] = (ing, r)
                break

    # --- establecimientos ---
    cab, filas = leer_csv(a.establecimientos or URLS["establecimientos"])
    j_id = buscar_col(cab, "id.establecimientos", "id.establecimiento", "id")
    j_cad = buscar_col(cab, "cadena")
    cadena_de = {}
    for f in filas:
        if len(f) <= max(j_id, j_cad):
            continue
        c = f[j_cad].strip()
        if not c or c.upper() in ("NULL", "NA") or sin_acentos(c) in ("sin cadena", "sin_cadena"):
            c = "Sin cadena"
        cn = sin_acentos(c)
        for clave, bonito in ALIAS_CADENAS.items():
            if cn == clave:
                c = bonito
                break
        cadena_de[f[j_id].strip()] = c

    # --- precios (lectura en streaming) ---
    cab, filas = leer_csv_cola(a.precios or url_precios_reciente(a.anio), a.cola_mb)
    k_fecha = buscar_col(cab, "fecha", excluir=("anterior",))
    k_precio = buscar_col(cab, "precio", excluir=("anterior", "diario", "id"))
    k_est = buscar_col(cab, "establecimiento")
    k_prod = buscar_col(cab, "producto")
    try:
        k_oferta = buscar_col(cab, "oferta")
    except SystemExit:
        k_oferta = None
    try:
        k_publico = buscar_col(cab, "publico")
    except SystemExit:
        k_publico = None

    cubos = defaultdict(lambda: defaultdict(list))  # (cadena, ing) -> fecha -> [precio unitario]
    estab_ing = defaultdict(set)
    maxd = ""
    n = leidas = usadas = 0
    desc = defaultdict(int)  # motivos de descarte, para el diagnóstico
    muestras = {}
    for f in filas:
        n += 1
        if n <= 3:
            muestras.setdefault('filas', []).append(f[:12])
        if len(f) <= max(k_fecha, k_precio, k_est, k_prod):
            continue
        pid = f[k_prod].strip()
        asig = asignado.get(pid)
        if not asig:
            desc['producto sin mapear (o id distinto)'] += 1
            if len(muestras.setdefault('ids', [])) < 5:
                muestras['ids'].append(pid)
            continue
        leidas += 1
        if k_oferta is not None and not a.incluir_ofertas and f[k_oferta].strip().lower() in ("1", "true", "verdadero", "si", "sí"):
            desc['oferta'] += 1
            continue
        if k_publico is not None and leidas <= 200:
            muestras.setdefault('publico', set()).add(f[k_publico].strip())
        precio = numero(f[k_precio])
        if not precio or precio <= 0:
            desc['precio ilegible'] += 1
            if len(muestras.setdefault('precios', [])) < 5:
                muestras['precios'].append(f[k_precio])
            continue
        fecha = f[k_fecha].strip()[:10].replace("/", "-")
        if len(fecha) != 10:
            desc['fecha ilegible'] += 1
            if len(muestras.setdefault('fechas', [])) < 5:
                muestras['fechas'].append(f[k_fecha])
            continue
        ing, regla = asig
        p, m, e = productos[pid]
        pu = precio_unitario(precio, regla, e, p)
        if pu is None:
            desc['sin unidad/cantidad calculable'] += 1
            continue
        est = f[k_est].strip()
        cadena = cadena_de.get(est, "Sin cadena")
        cubos[(cadena, ing)][fecha].append(pu)
        estab_ing[(cadena, ing)].add(est)
        usadas += 1
        if fecha > maxd:
            maxd = fecha
            corte = (dt.date.fromisoformat(maxd) - dt.timedelta(days=a.dias - 1)).isoformat()
            for clave in list(cubos):
                fechas = cubos[clave]
                for d in [d for d in fechas if d < corte]:
                    del fechas[d]
    if not maxd:
        print("DIAGNÓSTICO: productos del catálogo: %d | asignados a ingredientes: %d | filas de precios: %d | de productos mapeados: %d" % (len(productos), len(asignado), n, leidas), file=sys.stderr)
        print("  descartes: %s" % dict(desc), file=sys.stderr)
        print("  muestras: %s" % {k: (sorted(v) if isinstance(v, set) else v) for k, v in muestras.items()}, file=sys.stderr)
        print("  ids de productos del catálogo (ejemplo): %s" % list(productos)[:5], file=sys.stderr)
        raise SystemExit("No se encontraron precios de los productos mapeados. Revisá mapeo_ingredientes.json")
    desde = (dt.date.fromisoformat(maxd) - dt.timedelta(days=a.dias - 1)).isoformat()
    if (dt.date.today() - dt.date.fromisoformat(maxd)).days > 45:
        print("ATENCIÓN: el dato más reciente es del %s, hace más de 45 días. Puede que el archivo elegido no sea el último." % maxd, file=sys.stderr)

    # --- agregación ---
    por_ing = defaultdict(list)
    for (cadena, ing), fechas in cubos.items():
        for d, vals in fechas.items():
            if d >= desde:
                por_ing[ing].extend(vals)
    mediana_ing = {ing: statistics.median(v) for ing, v in por_ing.items() if len(v) >= a.min_observaciones}

    cadenas = {}
    for (cadena, ing), fechas in cubos.items():
        if ing not in mediana_ing:
            continue
        m = mediana_ing[ing]
        vals = [v for d, vs in fechas.items() if d >= desde for v in vs if 0.2 * m <= v <= 5 * m]
        if len(vals) < a.min_observaciones:
            continue
        c = cadenas.setdefault(cadena, {"precios": {}, "est": set()})
        c["precios"][ing] = round(statistics.median(vals), 1)
        c["est"] |= estab_ing[(cadena, ing)]

    promedio = {}
    for ing, vals in por_ing.items():
        m = mediana_ing.get(ing)
        if m is None:
            continue
        ok = [v for v in vals if 0.2 * m <= v <= 5 * m]
        if len(ok) >= a.min_observaciones:
            promedio[ing] = round(statistics.median(ok), 1)

    def ident(nombre):
        return re.sub(r"[^a-z0-9]+", "-", sin_acentos(nombre)).strip("-")

    lista = []
    for nombre, c in cadenas.items():
        if len(c["precios"]) < a.min_ingredientes_cadena:  # una cadena con muy pocos ingredientes no sirve para comparar
            continue
        lista.append({
            "id": ident(nombre),
            "nombre": "Súper y autoservicios sin cadena" if nombre == "Sin cadena" else nombre,
            "establecimientos": len(c["est"]),
            "precios": dict(sorted(c["precios"].items())),
        })
    lista.sort(key=lambda c: -c["establecimientos"])

    # Presentación registrada en el SIPC de los productos que respaldan cada precio (ej.: "Lechuga Crespa, 1 unidad")
    referencias = {}
    for pid, (ing, _r) in asignado.items():
        if ing not in promedio:
            continue
        p_, _m, e_ = productos[pid]
        txt = (p_ + ", " + e_.strip().rstrip(".")).strip(", ")
        lst = referencias.setdefault(ing, [])
        if txt not in lst:
            lst.append(txt)
    referencias = {k: sorted(v)[:3] for k, v in sorted(referencias.items())}

    salida = {
        "generado": dt.datetime.now().isoformat(timespec="seconds"),
        "fuente": "SIPC - Ministerio de Economía y Finanzas (datos abiertos del Gobierno de Uruguay)",
        "url_fuente": "https://catalogodatos.gub.uy/dataset/c2edcd30-8a99-45da-b208-b76056de430e",
        "periodo": {"desde": desde, "hasta": maxd},
        "unidad": "pesos uruguayos por kg (o por litro), con impuestos incluidos, mediana del período, sin ofertas",
        "promedio": dict(sorted(promedio.items())),
        "cadenas": lista,
        "referencias": referencias,
        "sin_precio": sorted(set(reglas) - set(promedio)),
    }
    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)

    print("Filas leídas: %d, de productos mapeados: %d, usadas: %d" % (n, leidas, usadas))
    print("Período: %s a %s | ingredientes con precio: %d de %d | cadenas: %d" % (desde, maxd, len(promedio), len(reglas), len(lista)))
    if salida["sin_precio"]:
        print("Sin precio del SIPC (la app usa un valor de ejemplo): " + ", ".join(salida["sin_precio"]))
    if a.diagnostico:
        print("\nProductos asignados a cada ingrediente:")
        por = defaultdict(list)
        for pid, (ing, r) in asignado.items():
            p, m, e = productos[pid]
            por[ing].append("%s %s %s" % (p, m, e))
        for ing in sorted(por):
            print("- %s (%s): %s%s" % (ing, promedio.get(ing, "sin precio"), "; ".join(por[ing][:6]), " ..." if len(por[ing]) > 6 else ""))
    print("Escrito: " + a.salida)


if __name__ == "__main__":
    main()
