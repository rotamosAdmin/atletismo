"""Horarios de calentamiento, cámara y pista: lectura del PDF «Reglamento y horario» de la FAM.

La tabla del PDF es una rejilla dibujada con líneas. Las columnas de hora y de serie llevan una línea
por celda combinada (un mismo juego de horas puede servir a varias pruebas) y la columna de prueba,
una por prueba; por eso se lee por geometría y no por el texto.

- ``leer_pdf(bytes)`` devuelve una fila por (prueba, serie o grupo) con las horas leídas.
- ``asignar(jornada, filas)`` las cruza con los grupos de la FAM y solo acepta las que se pueden
  garantizar; el resto de grupos se queda sin horarios y se explica por qué.
"""

import io
import re

from .texto import normalizar

HORA = re.compile(r"^\d{1,2}:\d{2}$")
CAMPOS_HORA = ("calentamiento", "camara", "pista", "inicio")
TOLERANCIA = 0.8      # pt: las líneas de dos columnas a la misma altura pueden diferir en décimas
MARGEN_X = 3.0        # pt: holgura al decidir a qué columna pertenece una línea o una palabra
ANCHO_MAXIMO_COLUMNA = 250.0
ALTURA_FILA = 18.0    # pt: altura habitual de una fila, si no hay otra con la que medirla


class PdfIlegible(ValueError):
    """El fichero no se puede abrir como PDF."""


class PlantillaDesconocida(ValueError):
    """El PDF no tiene la tabla de cuatro columnas de hora (calentamiento, cámara, pista, inicio)."""


# --- lectura del PDF ----------------------------------------------------------------------------------

def _rol(etiqueta):
    t = normalizar(etiqueta)
    if "calentamiento" in t:
        return "calentamiento"
    if "llamadas" in t:
        return "camara"
    if "pista" in t:
        return "pista"
    if t.startswith("inicio"):
        return "inicio"
    if "prueba" in t:
        return "prueba"
    if "serie" in t or "grupo" in t:
        return "serie"
    if t == "acceso":
        return "acceso"
    return None


def _agrupar(ys):
    """Ordena y funde las alturas que difieren menos que la tolerancia."""
    resultado = []
    for y in sorted(ys):
        if not resultado or y - resultado[-1] > TOLERANCIA:
            resultado.append(y)
    return resultado


def _segmentos(pagina):
    """Segmentos horizontales estrechos (los de la rejilla): lista de (x0, x1, y)."""
    return [(l["x0"], l["x1"], l["top"]) for l in pagina.lines
            if abs(l["top"] - l["bottom"]) < 1 and l["x1"] - l["x0"] < ANCHO_MAXIMO_COLUMNA]


def _en_columna(x0, x1, columna):
    return x0 >= columna[0] - MARGEN_X and x1 <= columna[1] + MARGEN_X


def _centro_en(palabra, columna):
    return columna[0] - MARGEN_X <= (palabra["x0"] + palabra["x1"]) / 2 <= columna[1] + MARGEN_X


def _cabeceras(palabras):
    """Palabras «Prueba» que encabezan una tabla: tienen «Inicio» en la misma línea."""
    inicios = [w for w in palabras if w["text"] == "Inicio"]
    return sorted((w for w in palabras if w["text"] == "Prueba"
                   and any(abs(i["top"] - w["top"]) < 3 for i in inicios)),
                  key=lambda w: w["top"])


def _columnas(palabras, segmentos, y_cabecera, y_fin):
    """Mapa rol -> (x0, x1) de una tabla, a partir de su cabecera y de las líneas bajo ella."""
    candidatos = {}
    for x0, x1, y in segmentos:
        if y_cabecera < y < y_fin:
            c = candidatos.setdefault((round(x0), round(x1)), [])
            c.append(y)
    columnas = {}
    for (x0, x1), ys in sorted(candidatos.items()):
        if min(ys) > y_cabecera + 45:      # no es la primera fila de la tabla
            continue
        etiqueta = " ".join(w["text"] for w in sorted(palabras, key=lambda w: (round(w["top"]), w["x0"]))
                            if y_cabecera - 27 <= w["top"] <= y_cabecera + 14 and _centro_en(w, (x0, x1)))
        rol = _rol(etiqueta)
        if rol and rol not in columnas:
            columnas[rol] = (x0, x1)
    return columnas


def _celdas(segmentos, columna, y_ini, y_fin, abierta=False):
    """Celdas (y0, y1) de una columna: pares consecutivos de sus líneas dentro del tramo.

    Con ``abierta`` (página de continuación) la primera fila no tiene línea superior, porque la tabla
    viene cortada de la página anterior: se añade una a la altura de una fila encima de la primera.
    """
    ys = _agrupar(y for x0, x1, y in segmentos if _en_columna(x0, x1, columna) and y_ini <= y <= y_fin)
    if abierta and ys:
        alturas = sorted(b - a for a, b in zip(ys, ys[1:]))
        ys.insert(0, ys[0] - (alturas[len(alturas) // 2] if alturas else ALTURA_FILA))
    return list(zip(ys, ys[1:]))


def _texto(palabras, columna, y0, y1):
    ws = [w for w in palabras
          if _centro_en(w, columna) and y0 - 1 <= (w["top"] + w["bottom"]) / 2 <= y1 + 1]
    ws.sort(key=lambda w: (round(w["top"] / 3), w["x0"]))
    return ws


def _hora(texto):
    h, m = texto.split(":")
    return f"{int(h):02d}:{m}"


def _filas_del_tramo(palabras, segmentos, columnas, y_ini, y_fin, pagina, continuacion=False):
    filas = []
    for y0, y1 in _celdas(segmentos, columnas["serie"], y_ini, y_fin, continuacion):
        grupo = " ".join(w["text"] for w in _texto(palabras, columnas["serie"], y0, y1))
        horas = {c: [_hora(w["text"]) for w in _texto(palabras, columnas[c], y0, y1)
                     if HORA.match(w["text"])] for c in CAMPOS_HORA}
        pruebas = []
        for p0, p1 in _celdas(segmentos, columnas["prueba"], y0 - 1, y1 + 1, continuacion):
            if p0 >= y0 - 1 and p1 <= y1 + 1:
                texto = " ".join(w["text"] for w in _texto(palabras, columnas["prueba"], p0, p1))
                if texto:
                    pruebas.append(texto)
        if not grupo and not pruebas and not any(horas.values()):
            continue
        for prueba in pruebas:
            filas.append({"prueba": prueba, "grupo": grupo, "pagina": pagina,
                          **{c: list(v) for c, v in horas.items()}})
    return filas


def leer_pdf(datos):
    """Lee las filas de horarios del PDF: ``{prueba, grupo, calentamiento, camara, pista, inicio}``.

    Cada hora es una lista (normalmente de un valor) para poder detectar celdas ambiguas. Lanza
    ``PdfIlegible`` si no es un PDF y ``PlantillaDesconocida`` si no tiene la tabla esperada.
    """
    import pdfplumber  # solo se necesita al leer un PDF; su ausencia es un error local, no del PDF

    try:
        pdf = pdfplumber.open(io.BytesIO(datos))
    except Exception as e:  # PDF corrupto, cifrado o que no es un PDF
        raise PdfIlegible(f"{type(e).__name__}: {e}") from e

    filas = []
    heredadas = None  # columnas de la última cabecera, para las páginas de continuación
    try:
        for numero, pagina in enumerate(pdf.pages, 1):
            palabras = pagina.extract_words()
            segmentos = _segmentos(pagina)
            cabeceras = _cabeceras(palabras)
            fin_pagina = pagina.height

            # Tramo anterior a la primera cabecera: continuación de la tabla de la página previa.
            tope = (cabeceras[0]["top"] - 27) if cabeceras else fin_pagina
            if heredadas and segmentos:
                filas += _filas_del_tramo(palabras, segmentos, heredadas, 0, tope, numero, True)

            for i, cab in enumerate(cabeceras):
                fin = (cabeceras[i + 1]["top"] - 27) if i + 1 < len(cabeceras) else fin_pagina
                columnas = _columnas(palabras, segmentos, cab["top"], fin)
                faltan = [r for r in (*CAMPOS_HORA, "prueba", "serie") if r not in columnas]
                if faltan:
                    raise PlantillaDesconocida(
                        f"la tabla de la página {numero} no tiene las columnas: {', '.join(faltan)}")
                heredadas = columnas
                filas += _filas_del_tramo(palabras, segmentos, columnas, cab["top"], fin, numero)
    finally:
        pdf.close()

    if not filas:
        raise PlantillaDesconocida("no se ha encontrado la tabla de horarios en el PDF")
    return filas


# --- asignación a los grupos de la FAM ----------------------------------------------------------------

def _minutos(hora):
    h, m = hora.split(":")
    return int(h) * 60 + int(m)


def _clave(prueba, grupo):
    return normalizar(prueba), normalizar(grupo)


def _motivo(fila, hora_grupo):
    """Motivo por el que una fila no se puede aceptar para un grupo, o None si es válida."""
    for campo in CAMPOS_HORA:
        valores = fila[campo]
        if len(valores) > 1:
            return f"celda de {campo} con varios valores ({', '.join(valores)})"
        if not valores:
            return f"el PDF no trae la hora de {campo}"
    if _minutos(fila["inicio"][0]) != _minutos(hora_grupo):
        return f"el inicio del PDF ({fila['inicio'][0]}) no coincide con el de la FAM ({hora_grupo})"
    orden = [_minutos(fila[c][0]) for c in CAMPOS_HORA]
    if orden != sorted(orden):
        return "horas fuera de orden en el PDF (" + ", ".join(f"{fila[c][0]}" for c in CAMPOS_HORA) + ")"
    return None


def asignar(jornada, filas, club=None):
    """Escribe ``grupo["horario"]`` en los grupos cuya fila del PDF se puede aceptar.

    Devuelve el informe: ``total``, ``identificados``, ``sin_identificar`` (cada grupo con su motivo y
    si tiene atletas del club propio) y ``filas_sin_grupo`` (filas del PDF sin grupo en la FAM).
    """
    por_clave = {}
    for f in filas:
        por_clave.setdefault(_clave(f["prueba"], f["grupo"]), []).append(f)

    total, identificados, sin_identificar, usadas = 0, 0, [], set()
    for prueba in jornada["pruebas"]:
        for grupo in prueba["grupos"]:
            total += 1
            grupo.pop("horario", None)
            clave = _clave(prueba["descripcion"], grupo["nombre"])
            candidatas = por_clave.get(clave, [])
            usadas.add(clave)
            motivo = None
            if not candidatas:
                motivo = "sin fila en el PDF"
            else:
                distintas = {tuple(tuple(c[k]) for k in CAMPOS_HORA) for c in candidatas}
                if len(distintas) > 1:
                    motivo = "varias filas distintas en el PDF"
                else:
                    motivo = _motivo(candidatas[0], grupo["hora"])
            if motivo is None:
                f = candidatas[0]
                grupo["horario"] = {c: f[c][0] for c in ("calentamiento", "camara", "pista")}
                identificados += 1
                continue
            propio = bool(club) and any(club.es_propio(a.get("club", "")) for a in grupo["atletas"])
            sin_identificar.append({"evento": prueba["evento"], "prueba": prueba["descripcion"],
                                    "grupo": grupo["nombre"], "motivo": motivo, "propio": propio})

    filas_sin_grupo = []
    vistas = set()
    for clave, lista in por_clave.items():
        if clave not in usadas and clave not in vistas:
            vistas.add(clave)
            filas_sin_grupo.append({"prueba": lista[0]["prueba"], "grupo": lista[0]["grupo"]})
    return {"total": total, "identificados": identificados,
            "sin_identificar": sin_identificar, "filas_sin_grupo": filas_sin_grupo}
