"""Lector de las páginas de resultados en directo de la FAM (plantilla v2)."""

import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Comment

from .horarios import PdfIlegible, PlantillaDesconocida, asignar, leer_fecha, leer_pdf
from .texto import reparar

PATRON_URL = re.compile(
    r"^https?://(?:www\.)?atletismomadrid\.com/(?:[\w.\-]+/)*resultadosDirecto/(\d+)/index\.html$"
)
VERSION_PLANTILLA = "2"
USER_AGENT = "Mozilla/5.0 (compatible; atletismo-planning/1.0)"
PAUSA_SEGUNDOS = 1.0
TAMANO_MAXIMO_PDF = 10 * 1024 * 1024   # bytes
SITIO_FAM = "atletismomadrid.com"

# Texto de cabecera -> campo del atleta
COLUMNAS = {
    "calle": "calle",
    "orden": "orden",
    "dorsal": "dorsal",
    "atleta": "nombre",
    "categoria": "categoria",
    "categoría": "categoria",
    "club": "club",
    "mi": "mi",
    "resultado": "resultado",
    "puesto": "puesto",
}

_FECHA_HORA = re.compile(r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{1,2}:\d{2})")


class UrlNoValida(ValueError):
    pass


class NoEsUnPdf(ValueError):
    """Lo descargado no empieza como un PDF (por ejemplo, una página web)."""


class EstructuraDesconocida(ValueError):
    pass


def validar_url(url):
    """Devuelve el id de la jornada o lanza UrlNoValida."""
    m = PATRON_URL.match((url or "").strip())
    if not m:
        raise UrlNoValida(
            f"La URL no es válida: {url!r}. Debe ser el índice de una jornada de resultados "
            "en directo de la FAM, p. ej. https://www.atletismomadrid.com/images/stories/"
            "ficheros/eventos/resultadosDirecto/14036/index.html"
        )
    return m.group(1)


class Descargador:
    """Peticiones secuenciales con pausa entre ellas y User-Agent genérico."""

    def __init__(self, pausa=PAUSA_SEGUNDOS):
        self.pausa = pausa
        self._ultima = 0.0
        self._sesion = requests.Session()
        self._sesion.headers["User-Agent"] = USER_AGENT

    def _esperar(self):
        espera = self._ultima + self.pausa - time.monotonic()
        if espera > 0:
            time.sleep(espera)

    def __call__(self, url):
        self._esperar()
        try:
            r = self._sesion.get(url, timeout=30)
            r.raise_for_status()
            return r.content.decode("utf-8", errors="replace")
        finally:
            self._ultima = time.monotonic()

    def bytes(self, url):
        """Descarga un fichero binario (el PDF de horarios) con la misma pausa y un tamaño máximo."""
        self._esperar()
        try:
            with self._sesion.get(url, timeout=30, stream=True) as r:
                r.raise_for_status()
                partes, total = [], 0
                for trozo in r.iter_content(64 * 1024):
                    total += len(trozo)
                    if total > TAMANO_MAXIMO_PDF:
                        raise ValueError(f"el fichero supera {TAMANO_MAXIMO_PDF // (1024 * 1024)} MB")
                    partes.append(trozo)
                return b"".join(partes)
        finally:
            self._ultima = time.monotonic()


def version_plantilla(html):
    soup = html if isinstance(html, BeautifulSoup) else BeautifulSoup(html, "html.parser")
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        m = re.search(r"fam-template-version:\s*(\S+)", c)
        if m:
            return m.group(1)
    return None


def _texto(nodo):
    return " ".join(nodo.get_text(" ", strip=True).split()) if nodo else ""


def _principal_y_small(celda):
    """Separa el texto principal de una celda del contenido de su <small>."""
    small = celda.find("small")
    secundario = _texto(small) if small else ""
    if small:
        small.extract()
    return _texto(celda), secundario


def leer_indice(html, reparaciones=None):
    """Lee la cabecera de la jornada y el listado de pruebas del índice."""
    soup = BeautifulSoup(html, "html.parser")
    nombre = reparar(_texto(soup.find(id="compTitle")), reparaciones)
    lugar = reparar(_texto(soup.find(id="compPlace")), reparaciones)
    tabla = soup.find(id="eventsTable")
    if tabla is None:
        raise EstructuraDesconocida("El índice no contiene la tabla de pruebas (#eventsTable)")

    pruebas = []
    for fila in tabla.find_all("tr"):
        celdas = fila.find_all("td")
        if len(celdas) < 3:
            continue
        enlace = fila.find("a", href=True)
        hora, fecha = _principal_y_small(celdas[0])
        href = enlace["href"] if enlace else ""
        pruebas.append(
            {
                "evento": re.sub(r"\.html?$", "", href.rsplit("/", 1)[-1]),
                "enlace": href,
                "hora": hora,
                "fecha": fecha,
                "descripcion": reparar(_texto(celdas[1]), reparaciones),
                "estado": _texto(celdas[2]),
            }
        )

    enlace_horarios = soup.find(id="scheduleA")
    horarios_href = (enlace_horarios.get("href") or "").strip() if enlace_horarios else ""

    # Fecha de la jornada: la más frecuente entre sus pruebas (a igualdad, la más temprana),
    # para que una prueba con la fecha mal puesta en la FAM no cambie la de la jornada.
    fechas = [p["fecha"] for p in pruebas if p["fecha"]]
    fecha = min(set(fechas), key=lambda f: (-fechas.count(f), _clave_fecha(f))) if fechas else ""
    return {
        "nombre": nombre,
        "lugar": lugar,
        "fecha": fecha,
        "version_plantilla": version_plantilla(soup),
        "horarios_href": horarios_href,
        "pruebas": pruebas,
    }


def url_horarios(url_indice, href):
    """URL absoluta del PDF de horarios, o None si el índice no lo enlaza.

    Solo se acepta un enlace http(s) del propio sitio de la FAM; otro destino lanza ``ValueError``.
    """
    href = (href or "").strip()
    if not href:
        return None
    destino = urljoin(url_indice, href)
    partes = urlparse(destino)
    host = (partes.hostname or "").lower()
    if partes.scheme not in ("http", "https") or not (host == SITIO_FAM or host.endswith("." + SITIO_FAM)):
        raise ValueError(f"el enlace de horarios no es del sitio de la FAM: {destino}")
    return destino


def _clave_fecha(fecha):
    try:
        return datetime.strptime(fecha, "%d/%m/%Y")
    except (ValueError, TypeError):
        return datetime.max


def _columnas(fila_cabecera):
    """Mapa índice de columna -> campo, según el texto de la cabecera."""
    mapa = {}
    for i, th in enumerate(fila_cabecera.find_all(["th", "td"])):
        if th.get("data-col-type") == "expandable":
            mapa[i] = "intento"
            continue
        clave = _texto(th).lower()
        if clave in COLUMNAS:
            mapa[i] = COLUMNAS[clave]
    return mapa


def _cabecera_grupo(fila):
    """Si la fila es la cabecera de un grupo/serie, devuelve (nombre, fecha, hora)."""
    if "headerEventsTable" in (fila.get("class") or []):
        return None
    for th in fila.find_all("th"):
        small = th.find("small")
        if not small:
            continue
        m = _FECHA_HORA.search(_texto(small))
        if m:
            nombre, _ = _principal_y_small(th)
            return nombre, m.group(1), m.group(2)
    return None


def leer_prueba(html, reparaciones=None):
    """Lee los grupos/series de una prueba con sus atletas."""
    soup = BeautifulSoup(html, "html.parser")
    contenido = soup.find(id="contentDiv") or soup
    grupos = []
    grupo = None
    columnas = None

    for fila in contenido.find_all("tr"):
        cab = _cabecera_grupo(fila)
        if cab:
            grupo = {"nombre": cab[0], "fecha": cab[1], "hora": cab[2], "atletas": []}
            grupos.append(grupo)
            columnas = None
            continue
        if "headerEventsTable" in (fila.get("class") or []):
            columnas = _columnas(fila)
            if "nombre" not in columnas.values():
                raise EstructuraDesconocida("La cabecera no tiene columna 'Atleta'")
            continue
        celdas = fila.find_all("td")
        if not celdas or columnas is None:
            continue
        if grupo is None:
            grupo = {"nombre": "", "fecha": "", "hora": "", "atletas": []}
            grupos.append(grupo)
        grupo["atletas"].append(_leer_atleta(celdas, columnas, reparaciones))

    if not grupos:
        raise EstructuraDesconocida("No se ha encontrado ningún grupo con atletas")
    if not any(g["atletas"] for g in grupos):
        raise EstructuraDesconocida("La prueba aún no tiene atletas publicados")
    return grupos


def _leer_atleta(celdas, columnas, reparaciones):
    atleta = {
        "orden": "", "calle": "", "dorsal": "", "nombre": "", "licencia": "",
        "categoria": "", "nacimiento": "", "club": "", "mi": "", "resultado": "",
        "puesto": "", "intentos": [],
    }
    for i, celda in enumerate(celdas):
        campo = columnas.get(i)
        if campo is None:
            continue
        if campo == "intento":
            valor = _texto(celda)
            if valor:
                atleta["intentos"].append(valor)
        elif campo == "nombre":
            nombre, licencia = _principal_y_small(celda)
            atleta["nombre"] = reparar(nombre, reparaciones)
            atleta["licencia"] = licencia
        elif campo == "categoria":
            atleta["categoria"], atleta["nacimiento"] = _principal_y_small(celda)
        elif campo == "club":
            atleta["club"] = reparar(_texto(celda), reparaciones)
        else:
            atleta[campo] = _texto(celda)
    return atleta


def _comprobar_pdf(datos):
    """Lanza ``NoEsUnPdf`` si los datos no llevan la cabecera ``%PDF-`` en sus primeros 1024 bytes."""
    inicio = datos[:1024]
    if b"%PDF-" in inicio:
        return
    texto = inicio.lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if not texto:
        parece = "está vacía"
    elif b"<html" in texto or b"<!doctype html" in texto or b"<body" in texto:
        parece = "parece una página HTML"
    else:
        parece = f"empieza por {inicio[:16]!r}"
    raise NoEsUnPdf(f"la respuesta no es un PDF: {parece}")


def _leer_horarios(indice, url, pruebas, obtener_bytes, club, avisar):
    """Lee la convocatoria: escribe ``grupo["horario"]`` en las pruebas y devuelve (estado, fecha).

    Estados: ``no_publicado`` (el índice no enlaza ningún PDF), ``error`` (no se ha podido descargar
    o leer; ``tipo`` es ``enlace``, ``descarga``, ``formato`` si lo descargado no es un PDF, ``pdf`` si
    es un PDF que no se abre o ``plantilla`` si no tiene una tabla de horarios reconocible), ``ok`` (con el informe de grupos identificados) y ``sin_leer`` (hay enlace, pero el
    descargador no sabe bajar PDF; no se publica). La fecha es la de la convocatoria, o
    None; se obtiene aunque la tabla de horarios no se entienda. Un fallo del PDF nunca interrumpe la
    extracción; la falta de la librería de PDF sí (es un problema local, no de la Federación).
    """
    try:
        destino = url_horarios(url, indice.get("horarios_href"))
    except ValueError as e:
        avisar(f"AVISO: no se han podido leer los horarios (enlace): {e}")
        href = indice.get("horarios_href", "")
        return {"estado": "error", "url": href, "tipo": "enlace", "mensaje": str(e)}, None
    if destino is None:
        return {"estado": "no_publicado"}, None
    if obtener_bytes is None:
        return {"estado": "sin_leer"}, None

    tipo, fecha = "descarga", None
    try:
        datos = obtener_bytes(destino)
        tipo = "formato"
        _comprobar_pdf(datos)
        tipo = "pdf"
        fecha = leer_fecha(datos)
        filas = leer_pdf(datos)
    except ImportError:
        raise
    except PlantillaDesconocida as e:
        tipo, mensaje = "plantilla", str(e)
    except (NoEsUnPdf, PdfIlegible) as e:
        mensaje = str(e)
    except Exception as e:  # descarga fallida, 404, tiempo agotado o un PDF que la librería no entiende
        mensaje = f"{type(e).__name__}: {e}"
    else:
        informe = asignar({"pruebas": pruebas}, filas, club)
        return {"estado": "ok", "url": destino, "informe": informe}, fecha
    avisar(f"AVISO: no se han podido leer los horarios ({tipo}): {mensaje}")
    return {"estado": "error", "url": destino, "tipo": tipo, "mensaje": mensaje}, fecha


def _aplicar_fecha(jornada, fecha_pdf, fecha_conocida, avisar):
    """Pone en la jornada, sus pruebas y sus grupos la fecha de la convocatoria, si se conoce.

    ``fecha_conocida`` (la leída de ella en una extracción anterior) solo se usa si ahora no se ha
    podido leer. Sin ninguna de las dos quedan las fechas de las páginas de la FAM.
    """
    fecha = fecha_pdf or fecha_conocida
    if not fecha:
        return
    de_la_fam = jornada["fecha"]
    if not fecha_pdf:
        avisar(f"AVISO: no se ha podido leer la fecha de la convocatoria; se conserva la leída de ella "
               f"anteriormente ({fecha}). Las páginas de la FAM indican {de_la_fam or '(ninguna)'}.")
    elif fecha != de_la_fam:
        avisar(f"AVISO: la convocatoria indica el {fecha} y las páginas de la FAM el "
               f"{de_la_fam or '(ninguna)'}; se usa la de la convocatoria.")
    jornada["fecha"] = fecha
    jornada["fecha_convocatoria"] = True
    for prueba in jornada["pruebas"]:
        prueba["fecha"] = fecha
        for grupo in prueba["grupos"]:
            grupo["fecha"] = fecha


def extraer_jornada(url, obtener=None, avisar=print, obtener_bytes=None, club=None, fecha_conocida=None):
    """Extrae la jornada completa. ``obtener(url) -> html`` permite inyectar la descarga.

    ``obtener_bytes(url) -> bytes`` descarga el PDF de horarios; por defecto es el método ``bytes`` del
    descargador (si no tiene, no se leen horarios). ``club`` solo sirve para destacar en el informe los
    grupos sin horarios del club propio. ``fecha_conocida`` es la fecha que una extracción anterior de
    esta jornada tomó de la convocatoria; se conserva si ahora no se puede leer.
    """
    id_jornada = validar_url(url)
    obtener = obtener or Descargador()
    if obtener_bytes is None:
        obtener_bytes = getattr(obtener, "bytes", None)
    reparaciones = []

    indice = leer_indice(obtener(url), reparaciones)
    if indice["version_plantilla"] != VERSION_PLANTILLA:
        avisar(
            f"AVISO: la plantilla de la FAM es la versión {indice['version_plantilla']!r} "
            f"(se esperaba {VERSION_PLANTILLA!r}); se intenta leer igualmente."
        )

    pruebas, omitidas = [], []
    for p in indice["pruebas"]:
        try:
            if not p["enlace"]:
                raise EstructuraDesconocida("La prueba no tiene enlace")
            html = obtener(urljoin(url, p["enlace"]))
            version = version_plantilla(html)
            if version is not None and version != VERSION_PLANTILLA:
                avisar(f"AVISO: {p['evento']} usa la plantilla versión {version!r}.")
            grupos = leer_prueba(html, reparaciones)
        except Exception as e:  # una prueba fallida no detiene las demás
            motivo = f"{type(e).__name__}: {e}"
            omitidas.append({"evento": p["evento"], "descripcion": p["descripcion"], "motivo": motivo})
            avisar(f"AVISO: prueba omitida {p['evento']} ({p['descripcion']}): {motivo}")
            continue
        pruebas.append(
            {
                "evento": p["evento"],
                "descripcion": p["descripcion"],
                "fecha": p["fecha"],
                "hora": p["hora"],
                "estado": p["estado"],
                "grupos": grupos,
            }
        )

    horarios, fecha_pdf = _leer_horarios(indice, url, pruebas, obtener_bytes, club, avisar)

    for r in reparaciones:
        avisar(f"Reparado: {r['original']!r} -> {r['reparado']!r}")

    jornada = {
        "id": id_jornada,
        "url": url,
        "nombre": indice["nombre"],
        "lugar": indice["lugar"],
        "fecha": indice["fecha"],
        "extraido_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pruebas": pruebas,
        "omitidas": omitidas,
        "reparaciones": reparaciones,
        "horarios": horarios,
    }
    _aplicar_fecha(jornada, fecha_pdf, fecha_conocida, avisar)
    return jornada
