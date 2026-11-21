"""Lector de las páginas de resultados en directo de la FAM (plantilla v2)."""

import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Comment

from .texto import reparar

PATRON_URL = re.compile(
    r"^https?://(?:www\.)?atletismomadrid\.com/(?:[\w.\-]+/)*resultadosDirecto/(\d+)/index\.html$"
)
VERSION_PLANTILLA = "2"
USER_AGENT = "Mozilla/5.0 (compatible; atletismo-planning/1.0)"
PAUSA_SEGUNDOS = 1.0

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

    def __call__(self, url):
        espera = self._ultima + self.pausa - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        try:
            r = self._sesion.get(url, timeout=30)
            r.raise_for_status()
            return r.content.decode("utf-8", errors="replace")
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

    # Fecha de la jornada: la más frecuente entre sus pruebas (a igualdad, la más temprana),
    # para que una prueba con la fecha mal puesta en la FAM no cambie la de la jornada.
    fechas = [p["fecha"] for p in pruebas if p["fecha"]]
    fecha = min(set(fechas), key=lambda f: (-fechas.count(f), _clave_fecha(f))) if fechas else ""
    return {
        "nombre": nombre,
        "lugar": lugar,
        "fecha": fecha,
        "version_plantilla": version_plantilla(soup),
        "pruebas": pruebas,
    }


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


def extraer_jornada(url, obtener=None, avisar=print):
    """Extrae la jornada completa. ``obtener(url) -> html`` permite inyectar la descarga."""
    id_jornada = validar_url(url)
    obtener = obtener or Descargador()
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

    for r in reparaciones:
        avisar(f"Reparado: {r['original']!r} -> {r['reparado']!r}")

    return {
        "id": id_jornada,
        "url": url,
        "nombre": indice["nombre"],
        "lugar": indice["lugar"],
        "fecha": indice["fecha"],
        "extraido_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pruebas": pruebas,
        "omitidas": omitidas,
        "reparaciones": reparaciones,
    }
