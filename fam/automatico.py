"""Modo automático: decisiones puras (qué jornadas hay, cuáles leer, cuáles publicar y cuáles retener).

Todas reciben el reloj (``ahora``, con zona horaria) como parámetro: no consultan la hora del sistema.
La orquestación (leer, escribir, publicar y avisar) está en ``pasada.py``.
"""

import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from .lector import UrlNoValida, validar_url

MADRID = ZoneInfo("Europe/Madrid")
URL_PORTADA = "https://www.atletismomadrid.com/"
TITULO_SECCION = "Result. en Directo"


class PortadaNoReconocida(ValueError):
    pass


# --- 1.1 la lista de la portada ---------------------------------------------------------------------

_DIA_MES = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})\b")


def fecha_con_anio(dia, mes, hoy):
    """dd/mm/aaaa con el año que deja la fecha más cerca de ``hoy`` (la lista no lleva año); None si no existe."""
    candidatas = []
    for anio in (hoy.year - 1, hoy.year, hoy.year + 1):
        try:
            candidatas.append(date(anio, mes, dia))
        except ValueError:
            continue
    if not candidatas:
        return None
    return min(candidatas, key=lambda f: abs((f - hoy).days)).strftime("%d/%m/%Y")


# Otra página de la carpeta de un evento de resultados en directo (p. ej. «…/14069/index.php»): un evento con
# un formato distinto al habitual, que no se puede leer.
PATRON_ESPECIAL = re.compile(
    r"^https?://(?:www\.)?atletismomadrid\.com/(?:[\w.\-]+/)*resultadosDirecto/(\d+)/[^/?#]+$")


def _texto(texto):
    return " ".join((texto or "").split())


def _enlaces_de_la_seccion(html, hoy):
    """(li, enlace, url absoluta, fecha) de cada enlace de la sección «Result. en Directo»."""
    soup = BeautifulSoup(html, "html.parser")
    titulo = next((h for h in soup.find_all(["h1", "h2", "h3"])
                   if _texto(h.get_text(" ", strip=True)) == TITULO_SECCION), None)
    if titulo is None:
        raise PortadaNoReconocida(f"la portada no contiene la sección «{TITULO_SECCION}»")
    lista = titulo.find_next_sibling()
    if lista is None or lista.name in ("h1", "h2", "h3"):
        raise PortadaNoReconocida(f"la sección «{TITULO_SECCION}» no tiene lista")
    for li in lista.find_all("li"):
        m = _DIA_MES.match(li.get_text(" ", strip=True))
        fecha = fecha_con_anio(int(m.group(1)), int(m.group(2)), hoy) if m else None
        for a in li.find_all("a", href=True):
            yield li, a, urljoin(URL_PORTADA, a["href"].strip()), fecha


def leer_portada(html, hoy):
    """Jornadas de la sección «Result. en Directo»: [{"id", "url", "fecha"}] en el orden de la lista.

    Solo cuentan los enlaces a un índice de resultados en directo (los demás se ignoran). ``fecha`` es la
    de la lista con el año deducido, o None si no se entiende. Una sección sin jornadas devuelve una lista
    vacía; si la sección no existe, lanza ``PortadaNoReconocida``.
    """
    jornadas, vistos = [], set()
    for _, _, url, fecha in _enlaces_de_la_seccion(html, hoy):
        try:
            id_ = validar_url(url)
        except UrlNoValida:
            continue
        if id_ not in vistos:
            vistos.add(id_)
            jornadas.append({"id": id_, "url": url, "fecha": fecha})
    return jornadas


def leer_especiales(html, hoy):
    """Eventos con formato especial de la sección: [{"id", "url", "fecha", "nombre", "lugar"}].

    Son los enlaces a otra página de la carpeta de un evento (no a su ``index.html``), con el nombre del
    enlace y el lugar que le sigue en la lista. Un id que también tiene índice normal es una jornada.
    """
    normales = {j["id"] for j in leer_portada(html, hoy)}
    eventos, vistos = [], set(normales)
    for _, a, url, fecha in _enlaces_de_la_seccion(html, hoy):
        m = PATRON_ESPECIAL.match(url)
        if not m or m.group(1) in vistos:
            continue
        vistos.add(m.group(1))
        tras_enlace = "".join(s.get_text(" ") if hasattr(s, "get_text") else str(s) for s in a.next_siblings)
        eventos.append({"id": m.group(1), "url": url, "fecha": fecha,
                        "nombre": _texto(a.get_text(" ", strip=True)) or f"Evento {m.group(1)}",
                        "lugar": _texto(tras_enlace).lstrip("-– ").strip()})
    return eventos


# --- 1.2 seguimiento, horario y frecuencia --------------------------------------------------------------

DIAS_PASADA = (3, 4, 5, 6)          # jueves a domingo (lunes = 0)
HORA_PRIMERA, HORA_ULTIMA = 8, 22   # pasadas a las 08:00 ... 22:00; vale hasta las 22:59
INTERVALO_LEJANAS = timedelta(hours=5, minutes=30)  # «unas 3 veces al día»: pasadas de las 08, 14 y 20


def local(ahora):
    return ahora.astimezone(MADRID)


def hoy_en_madrid(ahora):
    return local(ahora).date()


def fecha(texto):
    try:
        return datetime.strptime(texto or "", "%d/%m/%Y").date()
    except ValueError:
        return None


def en_horario(ahora):
    """Si una pasada programada puede actuar: de jueves a domingo, de 08:00 a 22:59 en Madrid."""
    t = local(ahora)
    return t.weekday() in DIAS_PASADA and HORA_PRIMERA <= t.hour <= HORA_ULTIMA


def en_seguimiento(fecha_jornada, hoy):
    """Una jornada se sigue desde su fecha hasta el día siguiente. Sin fecha conocida, se sigue (hay que
    leerla para saberla)."""
    return fecha_jornada is None or fecha_jornada >= hoy - timedelta(days=1)


def toca_leer(fecha_jornada, finalizada, ultima_lectura, ahora, programado=True, retenida=False):
    """Si hay que leer la jornada en esta pasada.

    Sin ``programado`` se leen todas las que estén en seguimiento. En las programadas: las sin finalizar de
    ayer, hoy y mañana, las nunca leídas y las retenidas por una lectura dudosa, siempre; las demás, si su
    última lectura tiene ``INTERVALO_LEJANAS`` o más.
    """
    if not programado or ultima_lectura is None or retenida:
        return True
    hoy = hoy_en_madrid(ahora)
    if fecha_jornada is None:
        return True
    if not finalizada and abs((fecha_jornada - hoy).days) <= 1:
        return True
    return ahora - ultima_lectura >= INTERVALO_LEJANAS


# --- 1.3 horizonte de publicación ---------------------------------------------------------------------

DIAS_HORIZONTE = 7  # igual que la retención (salida.DIAS_RETENCION)


def horizonte(fechas, hoy, dias=DIAS_HORIZONTE):
    """(m, límite): ``m`` es la fecha más antigua en seguimiento entre ``fechas`` (las de las jornadas
    guardadas y las leídas con datos) y ``límite`` = m + ``dias``. No se publica una jornada con fecha
    ``>= límite``: su publicación retiraría la de ``m``. Sin ninguna, (None, None): no hay límite."""
    ayer = hoy - timedelta(days=1)
    seguidas = [f for f in fechas if f is not None and f >= ayer]
    if not seguidas:
        return None, None
    m = min(seguidas)
    return m, m + timedelta(days=dias)


def aplazadas(candidatas, guardadas, hoy, dias=DIAS_HORIZONTE):
    """Ids de ``candidatas`` ({id: fecha}, leídas con datos) que no se publican todavía.

    ``guardadas`` ({id: fecha}) son las de la web. Una candidata se aplaza si su fecha es ``dias`` o más
    posterior a la más antigua en seguimiento de las dos colecciones.
    """
    _, limite = horizonte([*candidatas.values(), *guardadas.values()], hoy, dias)
    if limite is None:
        return set()
    return {i for i, f in candidatas.items() if f is not None and f >= limite}


# --- 1.4 lecturas dudosas -----------------------------------------------------------------------------

MOTIVO_SIN_ATLETAS = "aún no tiene atletas publicados"
PASADAS_RETENCION = 3  # a la tercera pasada seguida se publica tal como llegue


def sin_listas_de_salida(jornada):
    """Si todas las pruebas de la jornada se han omitido solo porque aún no tienen atletas publicados."""
    omitidas = jornada.get("omitidas") or []
    return bool(omitidas) and all(MOTIVO_SIN_ATLETAS in o.get("motivo", "") for o in omitidas)


def motivos_dudosa(jornada, guardado, horarios_publicados):
    """Por qué la lectura empeora lo publicado (lista vacía si no lo empeora).

    ``guardado`` son los datos públicos guardados de la jornada (o None) y ``horarios_publicados`` lo que
    la web diría de los horarios con esta lectura («ok», «error» o None).
    (a) horarios en error o desaparecidos cuando lo guardado no estaba así (o, sin guardar, el PDF en error);
    (b) una prueba guardada que aparece entre las omitidas;
    (c) sin guardar, pruebas omitidas por algo distinto de que aún no tengan atletas.
    """
    motivos = []
    estado_pdf = (jornada.get("horarios") or {}).get("estado")
    if guardado is None:
        if estado_pdf == "error":
            motivos.append("no se ha podido leer el PDF de horarios")
        errores = [o for o in jornada["omitidas"] if MOTIVO_SIN_ATLETAS not in o.get("motivo", "")]
        if errores:
            motivos.append(f"pruebas con errores de lectura: {', '.join(o['evento'] for o in errores)}")
        return motivos
    if horarios_publicados == "error" and guardado.get("horarios") != "error":
        motivos.append("los horarios publicados ya no se pueden leer")
    publicadas = {p.get("evento") for p in guardado.get("pruebas") or []}
    perdidas = [o["evento"] for o in jornada["omitidas"] if o["evento"] in publicadas]
    if perdidas:
        motivos.append(f"pruebas publicadas que ahora no se pueden leer: {', '.join(perdidas)}")
    return motivos


def decidir_retencion(dudosa, previas, pasadas=PASADAS_RETENCION):
    """(retener, contador): se retiene una lectura dudosa salvo que sea la ``pasadas``-ésima seguida, que se
    trata como normal. El contador vuelve a 0 con una lectura normal o al publicar la dudosa."""
    if not dudosa:
        return False, 0
    n = previas + 1
    if n >= pasadas:
        return False, 0
    return True, n


# --- fallos que se comunican al servicio técnico ------------------------------------------------------------

PASADAS_FALLO = 3


def registrar_fallos(previos, ocurridos, resueltos, inmediatos=(), pasadas=PASADAS_FALLO):
    """(fallos, a_comunicar).

    ``previos``: {clave: {"n": pasadas seguidas, "comunicado": bool}}; ``ocurridos``: {clave: detalle} de
    esta pasada; ``resueltos``: claves que esta pasada ha visto funcionar. Un fallo se comunica una sola
    vez mientras persiste: al primer intento si su clave empieza por uno de ``inmediatos``, o a la
    ``pasadas``-ésima seguida. Al resolverse se olvida, y si vuelve se comunica otra vez.
    """
    fallos = {k: dict(v) for k, v in (previos or {}).items()
              if isinstance(v, dict) and k not in resueltos and k not in ocurridos}
    a_comunicar = []
    for clave, detalle in ocurridos.items():
        anterior = (previos or {}).get(clave)
        anterior = anterior if isinstance(anterior, dict) else {}
        n = int(anterior.get("n", 0)) + 1
        comunicado = bool(anterior.get("comunicado"))
        if not comunicado and (n >= pasadas or clave.startswith(tuple(inmediatos))):
            a_comunicar.append((clave, detalle))
            comunicado = True
        fallos[clave] = {"n": n, "comunicado": comunicado}
    return fallos, a_comunicar
