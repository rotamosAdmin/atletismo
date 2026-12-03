import re

import pytest

from fam.club import Club
from fam.lector import (
    Descargador, EstructuraDesconocida, TAMANO_MAXIMO_PDF, UrlNoValida, extraer_jornada, leer_indice,
    leer_prueba, url_horarios, validar_url,
)
from fam.texto import reparar
import pdfs_sinteticos
from conftest import BASE, URL_14035, URL_14036, ObtenerFixtures, leer_fixture
from pdfs_sinteticos import bloque, fila, pdf_horarios


# 2.1 URL
def test_url_valida():
    assert validar_url(URL_14036) == "14036"


@pytest.mark.parametrize("url", [
    "",
    "https://www.google.com/resultadosDirecto/14036/index.html",
    f"{BASE}/14036/event14.html",
    f"{BASE}/abc/index.html",
    "https://www.atletismomadrid.com/",
])
def test_url_invalida_no_toca_datos(url):
    obtener = ObtenerFixtures()
    with pytest.raises(UrlNoValida):
        extraer_jornada(url, obtener=obtener, avisar=lambda m: None)
    assert obtener.pedidas == []


# 2.2 índice
def test_indice_14036():
    ind = leer_indice(leer_fixture("14036_index.html"))
    assert ind["nombre"] == "Jornada de Menores 6 Gallur"
    assert ind["lugar"] == "Madrid-Gallur"
    assert ind["fecha"] == "22/11/2026"
    assert ind["version_plantilla"] == "2"
    altura = next(p for p in ind["pruebas"] if p["descripcion"] == "Altura Sub 14 Femenino")
    assert altura == {
        "evento": "event11", "enlace": "event11.html", "hora": "10:15",
        "fecha": "22/11/2026", "descripcion": "Altura Sub 14 Femenino", "estado": "Lista de Salida",
    }


# 2.3 grupos y atletas
def test_grupos_y_atletas_event14():
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    assert [g["nombre"] for g in grupos] == [f"Grupo {l}" for l in "ABCDEF"]
    assert (grupos[0]["fecha"], grupos[0]["hora"]) == ("22/11/2026", "10:30")
    atleta = next(a for a in grupos[0]["atletas"] if a["dorsal"] == "144")
    assert atleta["nombre"] == "Tonó Pogaze Geveno"
    assert atleta["licencia"] == "M-9000045-A-T-s"
    assert atleta["orden"] == "9"
    assert atleta["categoria"] == "S10"
    assert atleta["nacimiento"] == "05/10/2017"
    assert atleta["club"] == "A.D. Sprint"
    assert atleta["mi"] == "2.95"
    assert atleta["resultado"] == "" and atleta["puesto"] == "" and atleta["intentos"] == []


def test_atleta_sin_mi():
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    sin_mi = next(a for g in grupos for a in g["atletas"] if a["dorsal"] == "930")
    assert sin_mi["mi"] == ""


# 2.4 resultados
def test_resultados_event13_14035():
    atletas = [a for g in leer_prueba(leer_fixture("14035_event13.html")) for a in g["atletas"]]
    concursante = next(a for a in atletas if a["nombre"] == "Vorope Poboti Reselel Di Gamira")
    assert (concursante["resultado"], concursante["puesto"], concursante["intentos"]) == ("3.43", "1", ["3.40", "3.43"])
    dns = next(a for a in atletas if a["nombre"] == "Lorun Sotuzigo Pogaze")
    assert (dns["resultado"], dns["puesto"]) == ("DNS", "")


def test_carrera_por_series():
    grupos = leer_prueba(leer_fixture("14035_event3.html"))
    assert [g["nombre"] for g in grupos] == ["Serie 1", "Serie 2", "Serie 3", "Serie 4"]
    assert (grupos[2]["fecha"], grupos[2]["hora"]) == ("21/11/2026", "10:57")
    carrerista = next(a for g in grupos for a in g["atletas"] if a["nombre"] == "Renus Murivodir Neverarul")
    assert (carrerista["mi"], carrerista["resultado"]) == ("2:00.56", "1:48.76")


# 2.5 caracteres rotos
def test_reparar_enye_entre_vocales():
    rep = []
    assert reparar("Marina Sanchez Carre��o", rep) == "Marina Sanchez Carreño"
    assert rep == [{"original": "Marina Sanchez Carre��o", "reparado": "Marina Sanchez Carreño"}]
    assert reparar("MU��OZ") == "MUÑOZ"


def test_no_reparar_caso_no_evidente():
    rep = []
    assert reparar("Mar��a", rep) == "Mar��a"
    assert rep == []


def test_reparacion_en_lectura_y_aviso():
    html = leer_fixture("14035_event13.html").replace("Lorun Sotuzigo Pogaze", "Lorun Carre��o Pogaze")
    html = html.replace("Atletismo Moralzarzal", "Atletismo Pe��a", 1)
    obtener = ObtenerFixtures({f"{BASE}/14035/event13.html": html})
    avisos = []
    j = extraer_jornada(URL_14035, obtener=obtener, avisar=avisos.append)
    nombres = {a["nombre"] for p in j["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    clubes = {a["club"] for p in j["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    assert "Lorun Carreño Pogaze" in nombres
    assert "Atletismo Peña" in clubes
    assert any("Carreño" in a for a in avisos)


# 2.6 tolerancia
def test_prueba_fallida_se_omite_y_sigue():
    roto = "<html><body><div id='contentDiv'><table><tr><th>Nada</th></tr></table></div></body></html>"
    obtener = ObtenerFixtures({f"{BASE}/14035/event3.html": roto})
    avisos = []
    j = extraer_jornada(URL_14035, obtener=obtener, avisar=avisos.append)
    assert "event3" in {o["evento"] for o in j["omitidas"]}
    # solo event13 está bien; el resto de eventos no tiene fixture y también se omite
    assert {p["evento"] for p in j["pruebas"]} == {"event13"}
    assert len(j["pruebas"]) + len(j["omitidas"]) == 16
    assert any("event3" in a for a in avisos)


def test_aviso_version_plantilla():
    html = leer_fixture("14035_index.html").replace("fam-template-version: 2", "fam-template-version: 3")
    avisos = []
    j = extraer_jornada(URL_14035, obtener=ObtenerFixtures({URL_14035: html}), avisar=avisos.append)
    assert any("versión '3'" in a for a in avisos)
    assert j["nombre"] == "Jornada de Menores 5 Gallur"  # se lee igualmente


def test_sin_aviso_version_correcta():
    avisos = []
    extraer_jornada(URL_14035, obtener=ObtenerFixtures(), avisar=avisos.append)
    assert not any("plantilla" in a for a in avisos)


def test_fecha_jornada_mas_frecuente():
    html = leer_fixture("14036_index.html").replace(
        '<a href="event11.html">10:15<br><small>22/11/2026</small>',
        '<a href="event11.html">10:15<br><small>17/11/2026</small>')
    ind = leer_indice(html)
    assert ind["fecha"] == "22/11/2026"
    assert ind["pruebas"][0]["fecha"] == "17/11/2026"


def test_prueba_sin_atletas_publicados():
    html = leer_fixture("14036_event14.html")
    sin_filas = re.sub(r"<tr><td>.*?</tr>", "", html, flags=re.S)
    with pytest.raises(EstructuraDesconocida, match="aún no tiene atletas"):
        leer_prueba(sin_filas)


def test_indice_sin_tabla():
    with pytest.raises(EstructuraDesconocida):
        leer_indice("<html><body>nada</body></html>")


# --- 3.1 enlace del PDF de horarios y descarga de bytes ---------------------------------------------------

def test_indice_con_enlace_de_horarios():
    ind = leer_indice(leer_fixture("14035_index.html"))
    assert ind["horarios_href"].endswith("modificado_jornadamenores_gallur_2026_11_21.pdf")


def test_indice_sin_enlace_de_horarios():
    html = re.sub(r'<div id="scheduleDiv">.*?</div>', "", leer_fixture("14036_index.html"), flags=re.S)
    assert leer_indice(html)["horarios_href"] == ""


@pytest.mark.parametrize("href,esperada", [
    ("", None),
    ("   ", None),
    ("https://atletismomadrid.com/images/stories/ficheros/eventos/reglamentos/a_v3.pdf",
     "https://atletismomadrid.com/images/stories/ficheros/eventos/reglamentos/a_v3.pdf"),
    ("../../reglamentos/a.pdf",
     "https://www.atletismomadrid.com/images/stories/ficheros/eventos/reglamentos/a.pdf"),
    ("https://www.atletismomadrid.com/x/jabalina_2026-%2028-11-2026_v2.pdf?234",
     "https://www.atletismomadrid.com/x/jabalina_2026-%2028-11-2026_v2.pdf?234"),
])
def test_url_de_horarios(href, esperada):
    assert url_horarios(URL_14036, href) == esperada


@pytest.mark.parametrize("href", [
    "https://ejemplo.com/horarios.pdf",
    "https://atletismomadrid.com.malo.example/horarios.pdf",
    "file:///C:/secreto.pdf",
    "ftp://www.atletismomadrid.com/horarios.pdf",
])
def test_url_de_horarios_de_otro_sitio_se_rechaza(href):
    with pytest.raises(ValueError):
        url_horarios(URL_14036, href)


class RespuestaFalsa:
    def __init__(self, trozos, estado=200):
        self.trozos, self.estado = trozos, estado

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        if self.estado != 200:
            raise OSError(f"{self.estado} Client Error")

    def iter_content(self, tamano):
        yield from self.trozos


class SesionFalsa:
    def __init__(self, respuesta):
        self.respuesta, self.pedidas = respuesta, []

    def get(self, url, **kw):
        self.pedidas.append((url, kw))
        return self.respuesta


def test_descargar_bytes():
    d = Descargador(pausa=0)
    d._sesion = SesionFalsa(RespuestaFalsa([b"%PDF-", b"1.7"]))
    assert d.bytes("https://www.atletismomadrid.com/a.pdf") == b"%PDF-1.7"
    assert d._sesion.pedidas[0][1]["stream"] is True


def test_descargar_bytes_con_error_http():
    d = Descargador(pausa=0)
    d._sesion = SesionFalsa(RespuestaFalsa([], estado=404))
    with pytest.raises(OSError):
        d.bytes("https://www.atletismomadrid.com/a.pdf")


def test_descargar_bytes_con_tamano_excesivo():
    d = Descargador(pausa=0)
    d._sesion = SesionFalsa(RespuestaFalsa([b"x" * (TAMANO_MAXIMO_PDF // 2 + 1)] * 2))
    with pytest.raises(ValueError, match="supera"):
        d.bytes("https://www.atletismomadrid.com/a.pdf")


# --- 3.2 horarios en la extracción -------------------------------------------------------------------------

def pdf_de_event14():
    """PDF sintético con una fila por cada grupo de «Longitud Sub 10 Masculino» (event14 de 14036)."""
    filas = []
    for g in leer_prueba(leer_fixture("14036_event14.html")):
        h, m = (int(x) for x in g["hora"].split(":"))

        def t(delta, h=h, m=m):
            total = h * 60 + m + delta
            return f"{total // 60:02d}:{total % 60:02d}"

        filas.append(fila(g["nombre"], {"calentamiento": [t(-30)], "camara": [t(-5)], "pista": [t(-3)],
                                        "inicio": [g["hora"]]}, ["Longitud Sub 10 Masculino"]))
    return pdf_horarios([[bloque("cuatro", filas)]])


def extraer_con(obtener_bytes, club=None, avisos=None, obtener=None):
    avisos = avisos if avisos is not None else []
    return extraer_jornada(URL_14036, obtener=obtener or ObtenerFixtures(), avisar=avisos.append,
                           obtener_bytes=obtener_bytes, club=club)


def test_extraer_con_horarios():
    pedidas = []

    def bytes_(url):
        pedidas.append(url)
        return pdf_de_event14()

    j = extraer_con(bytes_)
    assert pedidas == [j["horarios"]["url"]] and j["horarios"]["url"].endswith(".pdf")
    assert j["horarios"]["estado"] == "ok"
    assert (j["horarios"]["informe"]["total"], j["horarios"]["informe"]["identificados"]) == (6, 6)
    grupo_a = j["pruebas"][0]["grupos"][0]
    assert grupo_a["hora"] == "10:30"
    assert grupo_a["horario"] == {"calentamiento": "10:00", "camara": "10:25", "pista": "10:27"}


def test_extraer_destaca_los_grupos_sin_horarios_del_club_propio():
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    club_de_a = grupos[0]["atletas"][0]["club"]
    pdf = pdf_horarios([[bloque("cuatro", [
        fila(g["nombre"], {"calentamiento": ["09:00"], "camara": ["09:30"], "pista": ["09:35"],
                           "inicio": ["23:59"]}, ["Longitud Sub 10 Masculino"]) for g in grupos])]])
    j = extraer_con(lambda url: pdf, club=Club([club_de_a]))
    sin = j["horarios"]["informe"]["sin_identificar"]
    assert len(sin) == 6 and all("no coincide" in s["motivo"] for s in sin)
    assert any(s["propio"] for s in sin) and not all(s["propio"] for s in sin)


def test_pdf_con_error_de_descarga_no_impide_extraer():
    def fallo(url):
        raise OSError("404 Client Error: Not Found")

    avisos = []
    j = extraer_con(fallo, avisos=avisos)
    assert j["horarios"]["estado"] == "error" and j["horarios"]["tipo"] == "descarga"
    assert "404" in j["horarios"]["mensaje"]
    assert [g["nombre"] for g in j["pruebas"][0]["grupos"]] == [f"Grupo {l}" for l in "ABCDEF"]
    assert all("horario" not in g for p in j["pruebas"] for g in p["grupos"])
    assert any(a.startswith("AVISO:") and "horarios" in a and "404" in a for a in avisos)


def test_pdf_con_plantilla_desconocida(monkeypatch):
    columnas, cabeceras = pdfs_sinteticos.PLANTILLAS["dos"]
    monkeypatch.setitem(pdfs_sinteticos.PLANTILLAS, "dos",                 # sin columna de grupo o serie
                        (columnas, [c for c in cabeceras if c[2] != "Serie"]))
    pdf = pdf_horarios([[bloque("dos", [fila("Grupo A", {"acceso": ["09:40"], "inicio": ["10:00"]},
                                             ["Jabalina (500g) Sub 14 Masculino"])])]])
    j = extraer_con(lambda url: pdf)
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "plantilla")
    assert len(j["pruebas"]) == 1


def test_pdf_corrupto():
    j = extraer_con(lambda url: b"%PDF-1.7\nbasura sin estructura")
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "pdf")


PAGINA_PHP = (b"\xef\xbb\xbf<!DOCTYPE html>\n<html lang=\"es\"><head><title>Horarios</title></head>"
              b"<body><p>Consulte los horarios</p></body></html>")


@pytest.mark.parametrize("datos,parece", [
    (PAGINA_PHP, "parece una página HTML"),
    (b"\n\n<html><body>Error</body></html>", "parece una página HTML"),
    (b"", "está vacía"),
    (b"PK\x03\x04 un zip", "empieza por"),
])
def test_respuesta_que_no_es_un_pdf(datos, parece):
    avisos = []
    j = extraer_con(lambda url: datos, avisos=avisos)
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "formato")
    assert j["horarios"]["mensaje"].startswith("la respuesta no es un PDF") and parece in j["horarios"]["mensaje"]
    assert any("(formato)" in a and "no es un PDF" in a for a in avisos)
    assert len(j["pruebas"]) == 1 and all("horario" not in g for g in j["pruebas"][0]["grupos"])


def test_cabecera_pdf_dentro_de_los_primeros_1024_bytes_no_es_error_de_formato():
    j = extraer_con(lambda url: b" " * 500 + pdf_de_event14())
    assert j["horarios"].get("tipo") != "formato"


@pytest.mark.parametrize("estado", [403, 404])
def test_errores_http_siguen_siendo_de_descarga(estado):
    d = Descargador(pausa=0)
    d._sesion = SesionFalsa(RespuestaFalsa([PAGINA_PHP], estado=estado))
    j = extraer_con(d.bytes)
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "descarga")
    assert str(estado) in j["horarios"]["mensaje"]


def test_enlace_de_otro_sitio_no_se_descarga():
    html = leer_fixture("14036_index.html").replace(
        "https://www.atletismomadrid.com/images/stories/ficheros/eventos/reglamentos", "https://ejemplo.com/x")
    pedidas = []
    j = extraer_con(lambda url: pedidas.append(url) or b"", obtener=ObtenerFixtures({URL_14036: html}))
    assert pedidas == []
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "enlace")


def test_sin_enlace_la_jornada_se_publica_sin_error():
    html = re.sub(r'<div id="scheduleDiv">.*?</div>', "", leer_fixture("14036_index.html"), flags=re.S)
    pedidas, avisos = [], []
    j = extraer_con(lambda url: pedidas.append(url) or b"", avisos=avisos,
                    obtener=ObtenerFixtures({URL_14036: html}))
    assert j["horarios"] == {"estado": "no_publicado"} and pedidas == []
    assert not any("horarios" in a for a in avisos)


def test_descargador_inyectado_sin_bytes_no_lee_horarios():
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)
    assert j["horarios"] == {"estado": "sin_leer"}  # hay enlace: no es lo mismo que no publicado


def test_sin_enlace_es_no_publicado_aunque_no_se_puedan_bajar_pdf():
    html = re.sub(r'<div id="scheduleDiv">.*?</div>', "", leer_fixture("14036_index.html"), flags=re.S)
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures({URL_14036: html}), avisar=lambda m: None)
    assert j["horarios"] == {"estado": "no_publicado"}


# --- fecha de la convocatoria (14036: las páginas de la FAM indican el 22/11/2026) ----------------------------

def fechas_de(j):
    return ({j["fecha"]} | {p["fecha"] for p in j["pruebas"]}
            | {g["fecha"] for p in j["pruebas"] for g in p["grupos"]})


def pdf_con_dia(dia, plantilla="cuatro"):
    horas = {"calentamiento": ["09:00"], "camara": ["09:30"], "pista": ["09:35"], "inicio": ["10:30"]}
    return pdf_horarios([[bloque(plantilla, [fila("Grupo A", horas, ["Longitud Sub 10 Masculino"])])]],
                        portada=[f"DÍA: {dia}"])


def fallo_404(url):
    raise OSError("404 Client Error: Not Found")


def avisos_de_fecha(avisos):
    return [a for a in avisos if a.startswith("AVISO:") and "fecha de la convocatoria" in a
            or a.startswith("AVISO: la convocatoria indica")]


def test_la_fecha_de_la_convocatoria_prevalece_y_se_avisa():
    avisos = []
    j = extraer_con(lambda url: pdf_con_dia("28/11/2026"), avisos=avisos)
    assert fechas_de(j) == {"28/11/2026"} and j["fecha_convocatoria"] is True
    [aviso] = avisos_de_fecha(avisos)
    assert "28/11/2026" in aviso and "22/11/2026" in aviso


def test_la_fecha_de_la_convocatoria_coincide_y_no_se_avisa():
    avisos = []
    j = extraer_con(lambda url: pdf_con_dia("22/11/2026"), avisos=avisos)
    assert fechas_de(j) == {"22/11/2026"} and j["fecha_convocatoria"] is True
    assert avisos_de_fecha(avisos) == []


def test_la_fecha_se_toma_aunque_la_tabla_no_se_reconozca():
    pdf = pdf_horarios([[]], portada=["DIA: 28/11/2026"])
    j = extraer_con(lambda url: pdf)
    assert (j["horarios"]["estado"], j["horarios"]["tipo"]) == ("error", "plantilla")
    assert fechas_de(j) == {"28/11/2026"} and j["fecha_convocatoria"] is True


def test_descarga_fallida_conserva_la_fecha_anterior_y_lo_indica():
    avisos = []
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=avisos.append, obtener_bytes=fallo_404,
                        fecha_conocida="28/11/2026")
    assert fechas_de(j) == {"28/11/2026"} and j["fecha_convocatoria"] is True
    [aviso] = avisos_de_fecha(avisos)
    assert "anteriormente (28/11/2026)" in aviso and "22/11/2026" in aviso


def test_descarga_fallida_sin_fecha_anterior_usa_la_de_la_fam():
    avisos = []
    j = extraer_con(fallo_404, avisos=avisos)
    assert fechas_de(j) == {"22/11/2026"} and "fecha_convocatoria" not in j
    assert avisos_de_fecha(avisos) == []


def test_sin_enlace_al_pdf_conserva_la_fecha_anterior():
    html = re.sub(r'<div id="scheduleDiv">.*?</div>', "", leer_fixture("14036_index.html"), flags=re.S)
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures({URL_14036: html}), avisar=lambda m: None,
                        obtener_bytes=fallo_404, fecha_conocida="28/11/2026")
    assert j["horarios"] == {"estado": "no_publicado"} and fechas_de(j) == {"28/11/2026"}


def test_una_version_nueva_de_la_convocatoria_cambia_la_fecha():
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None,
                        obtener_bytes=lambda url: pdf_con_dia("29/11/2026"), fecha_conocida="28/11/2026")
    assert fechas_de(j) == {"29/11/2026"}


def test_la_falta_de_pdfplumber_no_se_toma_por_un_pdf_malo(monkeypatch):
    import builtins
    original = builtins.__import__

    def sin_pdfplumber(nombre, *a, **k):
        if nombre == "pdfplumber":
            raise ModuleNotFoundError("No module named 'pdfplumber'")
        return original(nombre, *a, **k)

    monkeypatch.setattr(builtins, "__import__", sin_pdfplumber)
    with pytest.raises(ModuleNotFoundError):
        extraer_con(lambda url: pdf_de_event14())
