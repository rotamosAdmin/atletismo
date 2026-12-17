"""Fecha y horarios de los grupos: lectura del PDF «Reglamento y horario» (la convocatoria) de la FAM.

Una tabla puede traer calentamiento, cámara, pista e inicio, o solo algunas de esas horas (siempre
con «Inicio»). La que solo tiene «Acceso» e «Inicio» es distinta: «Acceso» es la cámara de llamadas y
su inicio prevalece sobre el de la FAM.

Cada tabla se reconoce por su cabecera: «Prueba» con «Serie» o «Grupo» en la misma línea. Las demás
etiquetas pueden ocupar una o varias líneas dentro de su celda; «Inicio» se exige como columna.

La tabla del PDF es una rejilla dibujada con líneas. Las columnas de hora y de serie llevan una línea
por celda combinada (un mismo juego de horas puede servir a varias pruebas) y la columna de prueba,
una por prueba; por eso se lee por geometría y no por el texto.

- ``leer_fecha(bytes)`` devuelve el día de la convocatoria (línea «DÍA:» de la primera página).
- ``leer_pdf(bytes)`` devuelve una fila por (prueba, serie o grupo) con las horas leídas.
- ``asignar(jornada, filas)`` las cruza con los grupos de la FAM y solo acepta las horas que se pueden
  garantizar; de lo que falta o se rechaza se explica por qué.
"""

import io
import re
import unicodedata
from datetime import datetime

from .texto import normalizar

HORA = re.compile(r"^\d{1,2}:\d{2}$")
LINEA_DIA = re.compile(r"^\s*D[IÍ]A\s*:(.*)$", re.IGNORECASE | re.MULTILINE)
FECHA = re.compile(r"(?<!\d)\d{1,2}/\d{1,2}/\d{4}(?!\d)")
CAMPOS_PREVIOS = ("calentamiento", "camara", "pista")   # las horas anteriores al inicio
CAMPOS_ACCESO = ("acceso", "inicio")                    # tabla de solo «Acceso» e «Inicio»
TOLERANCIA = 0.8      # pt: las líneas de dos columnas a la misma altura pueden diferir en décimas
MARGEN_X = 3.0        # pt: holgura al decidir a qué columna pertenece una línea o una palabra
ANCHO_MAXIMO_COLUMNA = 250.0
ALTURA_FILA = 18.0    # pt: altura habitual de una fila, si no hay otra con la que medirla


class PdfIlegible(ValueError):
    """El fichero no se puede abrir como PDF."""


class PlantillaDesconocida(ValueError):
    """El PDF no tiene una tabla de horarios con las columnas «Inicio», «Prueba» y la de grupo o serie."""


# --- lectura del PDF ----------------------------------------------------------------------------------

def leer_fecha(datos):
    """Día de la convocatoria («DÍA: dd/mm/aaaa» en la primera página), o None.

    Solo se devuelve si la línea del día trae exactamente una fecha y es válida. No depende de que la
    tabla de horarios se entienda; con un fichero que no es un PDF devuelve None.
    """
    import pdfplumber

    try:
        with pdfplumber.open(io.BytesIO(datos)) as pdf:
            texto = unicodedata.normalize("NFC", pdf.pages[0].extract_text() or "")
    except Exception:  # corrupto, cifrado, sin páginas o que no es un PDF
        return None
    fechas = {f for resto in LINEA_DIA.findall(texto) for f in FECHA.findall(resto)}
    if len(fechas) != 1:
        return None
    try:
        return datetime.strptime(fechas.pop(), "%d/%m/%Y").strftime("%d/%m/%Y")
    except ValueError:
        return None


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
    """Palabras «Prueba» que encabezan una tabla: tienen «Serie» o «Grupo» en la misma línea, a su derecha.

    «Inicio» no sirve de ancla porque su etiqueta puede ocupar dos líneas («Inicio / prueba») y quedar
    más arriba; se exige después, como columna de la tabla. Una línea con alguna hora es una fila de
    datos (una prueba «Prueba …» en un «Grupo Z»), nunca una cabecera.
    """
    grupos = [w for w in palabras if w["text"] in ("Serie", "Grupo")]
    horas = [w for w in palabras if HORA.match(w["text"])]
    return sorted((w for w in palabras if w["text"] == "Prueba"
                   and any(abs(g["top"] - w["top"]) < 3 and g["x0"] > w["x1"] for g in grupos)
                   and not any(abs(h["top"] - w["top"]) < 3 for h in horas)),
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


def _campos(columnas):
    """Columnas de hora que se leen de una tabla (o fila) con esas columnas; siempre acaban en «inicio».

    «Acceso» solo se lee cuando no hay calentamiento, cámara ni pista; en las demás tablas se ignora.
    """
    previos = tuple(c for c in CAMPOS_PREVIOS if c in columnas)
    if not previos and "acceso" in columnas:
        return CAMPOS_ACCESO
    return (*previos, "inicio")


def _filas_del_tramo(palabras, segmentos, columnas, y_ini, y_fin, pagina, continuacion=False):
    campos = _campos(columnas)
    filas = []
    for y0, y1 in _celdas(segmentos, columnas["serie"], y_ini, y_fin, continuacion):
        grupo = " ".join(w["text"] for w in _texto(palabras, columnas["serie"], y0, y1))
        horas = {c: [_hora(w["text"]) for w in _texto(palabras, columnas[c], y0, y1)
                     if HORA.match(w["text"])] for c in campos}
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
    """Lee las filas de horarios del PDF: ``{prueba, grupo, pagina}`` y las columnas de hora de su tabla.

    Las columnas son ``acceso, inicio`` o ``inicio`` con las que haya de ``calentamiento, camara,
    pista``. Cada hora es una lista (normalmente de un valor) para poder detectar celdas vacías o
    ambiguas. Lanza ``PdfIlegible`` si no es un PDF y ``PlantillaDesconocida`` si no tiene la tabla
    esperada.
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
                faltan = [r for r in ("inicio", "prueba", "serie") if r not in columnas]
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


def _nombres_de_la_prueba(descripcion):
    """Nombres con los que el PDF puede llamar a una prueba de la FAM.

    En las combinadas la FAM antepone la prueba combinada («Pentatlón Sub 18 Femenino · 60m vallas
    (0,762) Sub 18 Femenino») y el PDF solo trae la prueba suelta: se prueba primero el nombre entero.
    """
    nombres = [normalizar(descripcion)]
    if "·" in descripcion:
        nombres.append(normalizar(descripcion.rsplit("·", 1)[1]))
    return nombres


def _clave_en_el_pdf(descripcion, nombre, por_clave):
    """La clave de ``por_clave`` que corresponde al grupo de la FAM, o la suya propia si no hay ninguna.

    Un grupo de la FAM sin nombre (los concursos de las combinadas) es la única fila de su prueba en el
    PDF, sea cual sea el nombre que le dé («Grupo A»); con varias, no se elige.
    """
    grupo = normalizar(nombre)
    for prueba in _nombres_de_la_prueba(descripcion):
        if (prueba, grupo) in por_clave:
            return prueba, grupo
        if not grupo:
            unicas = [c for c in por_clave if c[0] == prueba]
            if len(unicas) == 1:
                return unicas[0]
    return _clave(descripcion, nombre)


def _evaluar(candidatas, hora_fam):
    """Qué se puede aceptar de las filas del PDF de un grupo: ``(horas, faltan, motivo)``.

    ``horas`` son las celdas con un único valor y ``faltan``, las demás columnas de la tabla con su
    explicación: nunca se elige entre varios valores. ``motivo`` no es None si no se puede aceptar
    ninguna hora del grupo. ``hora_fam`` solo se compara con el inicio fuera de las tablas de acceso e
    inicio, donde manda la convocatoria.
    """
    if not candidatas:
        return {}, {}, "sin fila en el PDF"
    if len({tuple((c, tuple(f[c])) for c in _campos(f)) for f in candidatas}) > 1:
        return {}, {}, "varias filas distintas en el PDF"
    fila = candidatas[0]
    campos = _campos(fila)
    horas, faltan = {}, {}
    for campo in campos:
        valores = fila[campo]
        if len(valores) == 1:
            horas[campo] = valores[0]
        elif valores:
            faltan[campo] = f"celda de {campo} con varios valores ({', '.join(valores)})"
        else:
            faltan[campo] = f"el PDF no trae la hora de {campo}"
    if not horas:
        return {}, faltan, "; ".join(faltan.values())
    con_fam = bool(HORA.match(hora_fam or ""))
    inicio = horas.get("inicio")
    if campos != CAMPOS_ACCESO and inicio and not (con_fam and _minutos(inicio) == _minutos(hora_fam)):
        return {}, faltan, f"el inicio del PDF ({inicio}) no coincide con el de la FAM ({hora_fam})"
    # El orden se comprueba con el inicio que se va a mostrar: el del PDF o, si no lo hay, el de la FAM.
    mostradas = [horas[c] for c in campos[:-1] if c in horas]
    if inicio or con_fam:
        mostradas.append(inicio or hora_fam)
    if [_minutos(h) for h in mostradas] != sorted(_minutos(h) for h in mostradas):
        return {}, faltan, f"horas fuera de orden en el PDF ({', '.join(mostradas)})"
    return horas, faltan, None


def _inicio_de_la_prueba(descripcion, por_clave):
    """Primer inicio válido de las filas de acceso e inicio de una prueba (de cualquier club), o None."""
    inicios = []
    nombres = _nombres_de_la_prueba(descripcion)
    for (prueba, _), filas in por_clave.items():
        if prueba in nombres and _campos(filas[0]) == CAMPOS_ACCESO:
            horas, _, motivo = _evaluar(filas, None)
            if motivo is None and "inicio" in horas:
                inicios.append(horas["inicio"])
    return min(inicios, key=_minutos, default=None)


def asignar(jornada, filas, club=None):
    """Escribe ``grupo["horario"]`` en los grupos con alguna hora del PDF que se pueda aceptar.

    El horario lleva las que haya de ``calentamiento, camara, pista``; puede estar vacío si la única
    hora es el inicio, así que «tiene horarios» es que la clave exista. Con una tabla de acceso e inicio,
    «acceso» es la cámara, la hora del grupo pasa a ser el inicio del PDF (si lo hay) y la de la prueba,
    el primero de sus inicios; con las demás, las horas de la FAM no se tocan.

    Devuelve el informe: ``total``, ``identificados``, ``sin_identificar`` (cada grupo con su motivo y
    si tiene atletas del club propio), ``incompletos`` (los identificados a los que ``faltan`` horas de
    las columnas de su tabla), ``columnas_ausentes`` (de calentamiento, cámara y pista, fuera de las
    tablas de acceso e inicio), ``sustituidas`` (grupos cuya hora de inicio ha cambiado, con la de
    ``antes`` y la de ``despues``) y ``filas_sin_grupo`` (filas del PDF sin grupo en la FAM).
    """
    por_clave = {}
    for f in filas:
        por_clave.setdefault(_clave(f["prueba"], f["grupo"]), []).append(f)

    total, identificados, usadas = 0, 0, set()
    sin_identificar, incompletos, sustituidas = [], [], []
    for prueba in jornada["pruebas"]:
        for grupo in prueba["grupos"]:
            total += 1
            grupo.pop("horario", None)
            clave = _clave_en_el_pdf(prueba["descripcion"], grupo["nombre"], por_clave)
            usadas.add(clave)
            horas, faltan, motivo = _evaluar(por_clave.get(clave, []), grupo["hora"] or prueba.get("hora", ""))
            datos = {"evento": prueba["evento"], "prueba": prueba["descripcion"], "grupo": grupo["nombre"]}
            propio = bool(club) and any(club.es_propio(a.get("club", "")) for a in grupo["atletas"])
            if motivo is not None:
                sin_identificar.append({**datos, "motivo": motivo, "propio": propio})
                continue
            identificados += 1
            if faltan:
                incompletos.append({**datos, "faltan": list(faltan), "motivo": "; ".join(faltan.values()),
                                    "propio": propio})
            de_acceso = _campos(por_clave[clave][0]) == CAMPOS_ACCESO
            if de_acceso and "acceso" in horas:
                horas["camara"] = horas["acceso"]
            grupo["horario"] = {c: horas[c] for c in CAMPOS_PREVIOS if c in horas}
            if de_acceso and "inicio" in horas:
                antes, despues = grupo["hora"], horas["inicio"]
                grupo["hora"] = despues
                if not (HORA.match(antes) and _minutos(antes) == _minutos(despues)):
                    sustituidas.append({**datos, "antes": antes, "despues": despues, "propio": propio})
        inicio = _inicio_de_la_prueba(prueba["descripcion"], por_clave)
        if inicio:
            prueba["hora"] = inicio

    ausentes = {c for f in filas if _campos(f) != CAMPOS_ACCESO for c in CAMPOS_PREVIOS if c not in f}
    filas_sin_grupo = []
    vistas = set()
    for clave, lista in por_clave.items():
        if clave not in usadas and clave not in vistas:
            vistas.add(clave)
            filas_sin_grupo.append({"prueba": lista[0]["prueba"], "grupo": lista[0]["grupo"]})
    return {"total": total, "identificados": identificados, "sin_identificar": sin_identificar,
            "incompletos": incompletos, "columnas_ausentes": [c for c in CAMPOS_PREVIOS if c in ausentes],
            "sustituidas": sustituidas, "filas_sin_grupo": filas_sin_grupo}
