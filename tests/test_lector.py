import re

import pytest

from fam.lector import (
    EstructuraDesconocida, UrlNoValida, extraer_jornada, leer_indice, leer_prueba, validar_url,
)
from fam.texto import reparar
from conftest import BASE, URL_14035, URL_14036, ObtenerFixtures, leer_fixture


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
