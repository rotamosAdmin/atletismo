import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from fam import descarga
from fam.avisos import Suscripcion, contenido_aviso
from fam.club import Club
from fam.lector import extraer_jornada
from fam.salida import (
    datos_publicos, escribir_jornada, jornadas_a_retirar, problemas_privacidad, retirar_jornadas,
)
from conftest import BASE, URL_14035, URL_14036, ObtenerFixtures, leer_fixture

WEB = Path(__file__).resolve().parent.parent / "web"


def _extraer(url, extra=None):
    return extraer_jornada(url, obtener=ObtenerFixtures(extra), avisar=lambda m: None)


def test_json_sin_licencias(tmp_path):
    j = _extraer(URL_14036)
    licencias = {a["licencia"] for p in j["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    assert "M-9000045-A-T-s" in licencias
    escribir_jornada(j, tmp_path)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    assert "licencia" not in texto
    for lic in licencias:
        assert lic not in texto
    assert json.loads(texto)["nombre"] == "Jornada de Menores 6 Gallur"


def test_reextraer_sustituye_e_indice_ordenado(tmp_path):
    escribir_jornada(_extraer(URL_14036), tmp_path)
    escribir_jornada(_extraer(URL_14035), tmp_path)
    # reextracción de 14036 con un resultado ya publicado
    html = leer_fixture("14036_event14.html").replace(
        "<td>2.95</td><td></td>", "<td>2.95</td><td>3.10</td>", 1)
    escribir_jornada(_extraer(URL_14036, {f"{BASE}/14036/event14.html": html}), tmp_path)

    indice = json.loads((tmp_path / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["id"] for e in indice] == ["14036", "14035"]
    datos = json.loads((tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8"))
    atleta = next(a for p in datos["pruebas"] for g in p["grupos"] for a in g["atletas"] if a["dorsal"] == "144")
    assert atleta["resultado"] == "3.10"


# --- alcance de los datos publicados -----------------------------------------------------------------

SPRINT = Club(["A.D. Sprint"], "club")
MORALZARZAL = Club(["Atletismo Moralzarzal"], "club")


def _atletas(jornada):
    return [a for p in jornada["pruebas"] for g in p["grupos"] for a in g["atletas"]]


def test_alcance_club_deja_solo_el_club_propio():
    j = _extraer(URL_14036)
    assert len({a["club"] for a in _atletas(j)}) > 1
    publicos = datos_publicos(j, SPRINT)
    assert {a["club"] for a in _atletas(publicos)} == {"A.D. Sprint"}
    assert len(_atletas(publicos)) == len([a for a in _atletas(j) if a["club"] == "A.D. Sprint"])


def test_alcance_todos_lo_deja_todo():
    j = _extraer(URL_14036)
    for club in (None, Club(["A.D. Sprint"], "todos"), Club(["A.D. Sprint"])):
        publicos = datos_publicos(j, club)
        assert len(_atletas(publicos)) == len(_atletas(j))
        assert {a["club"] for a in _atletas(publicos)} == {a["club"] for a in _atletas(j)}


def test_pruebas_y_grupos_sin_atletas_del_club_desaparecen():
    j = _extraer(URL_14036)
    [grupo_sprint] = [g["nombre"] for g in j["pruebas"][0]["grupos"]
                      if any(a["club"] == "A.D. Sprint" for a in g["atletas"])]
    publicos = datos_publicos(j, SPRINT)
    assert [g["nombre"] for g in publicos["pruebas"][0]["grupos"]] == [grupo_sprint]

    j35 = _extraer(URL_14035)
    publicos35 = datos_publicos(j35, MORALZARZAL)
    assert len(publicos35["pruebas"]) == 2
    series = {g["nombre"] for p in publicos35["pruebas"] if p["evento"] == "event3" for g in p["grupos"]}
    assert series == {"Serie 2", "Serie 3", "Serie 4"}  # la Serie 1 no tiene atletas del club

    # una prueba sin ningún atleta del club se elimina entera
    j["pruebas"].append(copy.deepcopy(j35["pruebas"][0]))
    assert len(datos_publicos(j, SPRINT)["pruebas"]) == 1


def test_no_se_modifica_la_jornada_completa():
    j = _extraer(URL_14036)
    antes = copy.deepcopy(j)
    datos_publicos(j, SPRINT)
    assert j == antes


def test_estado_se_calcula_sobre_la_jornada_completa():
    j = _extraer(URL_14036)
    base = j["pruebas"][0]
    del_club = copy.deepcopy(base)
    del_club["estado"] = "Finalizado"
    for g in del_club["grupos"]:
        g["atletas"] = [a for a in g["atletas"] if a["club"] == "A.D. Sprint"]
    de_otros = copy.deepcopy(base)
    for g in de_otros["grupos"]:
        g["atletas"] = [a for a in g["atletas"] if a["club"] != "A.D. Sprint"]
    j["pruebas"] = [del_club, de_otros]

    publicos = datos_publicos(j, SPRINT)
    assert len(publicos["pruebas"]) == 1 and publicos["pruebas"][0]["estado"] == "Finalizado"
    assert publicos["estado"] == "En curso"


def test_escribir_jornada_con_alcance_club_no_publica_otros_clubes(tmp_path):
    escribir_jornada(_extraer(URL_14036), tmp_path, SPRINT)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    assert "A.D. Sprint" in texto and "A.A. Valdemoro" not in texto and "Mostoles" not in texto


def test_escribir_jornada_sin_participacion_no_escribe_nada(tmp_path):
    assert escribir_jornada(_extraer(URL_14036), tmp_path, MORALZARZAL) is None
    assert list(tmp_path.iterdir()) == []


# --- hora de los datos publicados --------------------------------------------------------------------

ANTES, DESPUES = "2026-11-26T15:45:00+00:00", "2026-11-26T17:00:00+00:00"


def _web_con_app(tmp_path):
    for nombre in ("index.html", "style.css", "app.js"):
        shutil.copy(WEB / nombre, tmp_path / nombre)
    return tmp_path


def _publicar_a_las(hora, web, club=None, jornada=None):
    j = copy.deepcopy(jornada) if jornada else _extraer(URL_14036)
    j["extraido_en"] = hora
    publicos = escribir_jornada(j, web, club)
    descarga.generar(publicos, web)
    return j, publicos


def _ficheros(web):
    return {r: (web / r).read_bytes() for r in
            ("jornadas/14036.json", "jornadas/index.json", "descargas/14036.html")}


def _hora_guardada(web):
    return json.loads((web / "jornadas" / "14036.json").read_text(encoding="utf-8"))["extraido_en"]


def test_primera_publicacion_lleva_la_hora_de_la_extraccion(tmp_path):
    j, publicos = _publicar_a_las(ANTES, _web_con_app(tmp_path))
    assert publicos["extraido_en"] == ANTES == _hora_guardada(tmp_path)
    assert j["publicado"]["extraido_en"] == ANTES


@pytest.mark.parametrize("club", [None, SPRINT])
def test_sin_cambios_se_conserva_la_hora_y_los_ficheros_son_identicos(tmp_path, club):
    web = _web_con_app(tmp_path)
    _publicar_a_las(ANTES, web, club)
    antes = _ficheros(web)
    j, publicos = _publicar_a_las(DESPUES, web, club)
    assert _ficheros(web) == antes
    assert publicos["extraido_en"] == ANTES == j["publicado"]["extraido_en"]
    assert j["extraido_en"] == DESPUES  # la de la extracción no se pierde


def test_con_cambios_la_hora_es_la_nueva(tmp_path):
    web = _web_con_app(tmp_path)
    j, _ = _publicar_a_las(ANTES, web)
    j["pruebas"][0]["grupos"][0]["atletas"][0]["calle"] = "7"
    j2, publicos = _publicar_a_las(DESPUES, web, jornada=j)
    assert publicos["extraido_en"] == DESPUES == _hora_guardada(web) == j2["publicado"]["extraido_en"]
    indice = json.loads((web / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["extraido_en"] for e in indice] == [DESPUES]


def test_un_cambio_en_un_club_no_publicado_conserva_la_hora(tmp_path):
    web = _web_con_app(tmp_path)
    j, _ = _publicar_a_las(ANTES, web, SPRINT)
    next(a for a in _atletas(j) if a["club"] == "A.A. Valdemoro")["calle"] = "7"
    j2, publicos = _publicar_a_las(DESPUES, web, SPRINT, jornada=j)
    assert publicos["extraido_en"] == ANTES
    assert j2["publicado"]["clubes"] == {"A.D. Sprint"}


@pytest.mark.parametrize("guardado", ["{corrupto", "[1]", "{}"])
def test_json_guardado_no_valido_toma_la_hora_nueva(tmp_path, guardado):
    web = _web_con_app(tmp_path)
    (web / "jornadas").mkdir()
    (web / "jornadas" / "14036.json").write_text(guardado, encoding="utf-8")
    _, publicos = _publicar_a_las(DESPUES, web)
    assert publicos["extraido_en"] == DESPUES


# --- retención: solo la última semana ----------------------------------------------------------------

def _web_con_jornadas(tmp_path, jornadas):
    """Una web con jornadas {id: fecha} (JSON y fichero compartible) e índice."""
    (tmp_path / "jornadas").mkdir(parents=True)
    (tmp_path / "descargas").mkdir()
    indice = []
    for i, fecha in jornadas.items():
        (tmp_path / "jornadas" / f"{i}.json").write_text("{}", encoding="utf-8")
        (tmp_path / "descargas" / f"{i}.html").write_text("<html></html>", encoding="utf-8")
        indice.append({"id": i, "nombre": f"J{i}", "lugar": "", "fecha": fecha, "estado": "Finalizada",
                       "extraido_en": ""})
    (tmp_path / "jornadas" / "index.json").write_text(json.dumps(indice), encoding="utf-8")
    return tmp_path


def test_mismo_fin_de_semana_no_se_retira_nada(tmp_path):
    web = _web_con_jornadas(tmp_path, {"1": "21/11/2026", "2": "22/11/2026"})
    assert jornadas_a_retirar(web, "22/11/2026") == []


def test_semana_siguiente_retira_la_de_7_dias_y_conserva_la_de_6(tmp_path):
    web = _web_con_jornadas(tmp_path, {"1": "21/11/2026", "2": "22/11/2026"})
    assert jornadas_a_retirar(web, "28/11/2026") == ["1"]


def test_publicar_una_jornada_antigua_conserva_la_posterior(tmp_path):
    web = _web_con_jornadas(tmp_path, {"1": "21/11/2026", "3": "28/11/2026"})
    assert jornadas_a_retirar(web, "21/11/2026") == []


def test_retirar_borra_ficheros_e_indice(tmp_path):
    web = _web_con_jornadas(tmp_path, {"1": "21/11/2026", "2": "22/11/2026"})
    rutas = retirar_jornadas(web, ["1"])
    assert rutas == [f"{web.name}/jornadas/1.json", f"{web.name}/descargas/1.html"]
    assert not (web / "jornadas" / "1.json").exists() and not (web / "descargas" / "1.html").exists()
    assert (web / "jornadas" / "2.json").exists() and (web / "descargas" / "2.html").exists()
    indice = json.loads((web / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["id"] for e in indice] == ["2"]


def test_retirar_sin_nada_que_retirar_no_toca_nada(tmp_path):
    web = _web_con_jornadas(tmp_path, {"1": "21/11/2026"})
    antes = (web / "jornadas" / "index.json").read_bytes()
    assert retirar_jornadas(web, []) == []
    assert (web / "jornadas" / "index.json").read_bytes() == antes


def test_sin_indice_o_con_fechas_no_validas_no_se_retira_nada(tmp_path):
    assert jornadas_a_retirar(tmp_path, "28/11/2026") == []
    web = _web_con_jornadas(tmp_path / "web", {"1": "sin fecha", "2": "21/11/2026"})
    assert jornadas_a_retirar(web, "28/11/2026") == ["2"]  # la de fecha no válida se conserva
    assert jornadas_a_retirar(web, "fecha rara") == []


# --- horarios de calentamiento, cámara y pista --------------------------------------------------------

def _con_horarios(obtener_bytes):
    from test_lector import pdf_de_event14  # PDF sintético de event14 (Longitud Sub 10 Masculino)
    return extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None,
                           obtener_bytes=obtener_bytes or (lambda url: pdf_de_event14()))


def test_horarios_publicados_por_grupo_sin_informe_ni_inicio(tmp_path):
    j = _con_horarios(None)
    escribir_jornada(j, tmp_path)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    datos = json.loads(texto)
    assert datos["pruebas"][0]["grupos"][0]["horario"] == {
        "calentamiento": "10:00", "camara": "10:25", "pista": "10:27"}
    assert all(set(g["horario"]) == {"calentamiento", "camara", "pista"}
               for p in datos["pruebas"] for g in p["grupos"])
    assert datos["horarios"] == "ok" and '"informe"' not in texto and "sin fila en el PDF" not in texto
    assert problemas_privacidad(tmp_path) == []


def test_alcance_club_conserva_el_horario_de_sus_grupos():
    j = _con_horarios(None)
    publicos = datos_publicos(j, SPRINT)
    grupos = [g for p in publicos["pruebas"] for g in p["grupos"]]
    assert grupos and all("horario" in g for g in grupos)
    assert len(grupos) < len([g for p in j["pruebas"] for g in p["grupos"]])


def test_grupo_sin_identificar_no_lleva_horario():
    j = _con_horarios(None)
    del j["pruebas"][0]["grupos"][2]["horario"]
    grupos = datos_publicos(j)["pruebas"][0]["grupos"]
    assert "horario" not in grupos[2] and "horario" in grupos[0]


def test_pdf_ilegible_solo_publica_la_marca_de_error(tmp_path):
    def fallo(url):
        raise OSError("404 Client Error: secreto-del-error")

    j = _con_horarios(fallo)
    escribir_jornada(j, tmp_path)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    datos = json.loads(texto)
    assert datos["horarios"] == "error"
    assert '"horario"' not in texto
    assert "secreto-del-error" not in texto and "404" not in texto


@pytest.mark.parametrize("estado,publicado", [
    ("ok", "ok"), ("error", "error"), ("no_publicado", "error"), ("sin_leer", None),
])
def test_estado_de_los_horarios_publicado(tmp_path, estado, publicado):
    j = _extraer(URL_14036)
    j["horarios"] = {"estado": estado}
    escribir_jornada(j, tmp_path)
    datos = json.loads((tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8"))
    assert datos.get("horarios") == publicado
    assert contenido_aviso(j, Suscripcion(["A.D. Sprint"], ["a@x.es"])).get("horarios") == publicado


def test_jornada_sin_enlace_al_pdf_publica_la_marca_de_error():
    html = re.sub(r'<div id="scheduleDiv">.*?</div>', "", leer_fixture("14036_index.html"), flags=re.S)
    j = _extraer(URL_14036, {URL_14036: html})
    assert j["horarios"] == {"estado": "no_publicado"}
    assert datos_publicos(j)["horarios"] == "error"


@pytest.mark.parametrize("horarios,caso", [
    ({"estado": "no_publicado"}, "pdf_no_accesible"),
    ({"estado": "error", "tipo": "enlace", "mensaje": "secreto-enlace"}, "pdf_no_accesible"),
    ({"estado": "error", "tipo": "descarga", "mensaje": "secreto-403"}, "pdf_no_accesible"),
    ({"estado": "error", "tipo": "formato", "mensaje": "secreto-html"}, "documento_no_reconocido"),
    ({"estado": "error", "tipo": "pdf", "mensaje": "secreto-pdf"}, "pdf_no_reconocido"),
    ({"estado": "error", "tipo": "plantilla", "mensaje": "secreto-plantilla"}, "pdf_no_reconocido"),
])
def test_caso_del_error_de_horarios_publicado(tmp_path, horarios, caso):
    j = _extraer(URL_14036)
    j["horarios"] = {**horarios, "url": "https://www.atletismomadrid.com/x.pdf"}
    escribir_jornada(j, tmp_path)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    datos = json.loads(texto)
    assert (datos["horarios"], datos["horarios_error"]) == ("error", caso)
    assert "secreto" not in texto and '"tipo"' not in texto and '"mensaje"' not in texto
    assert horarios.get("tipo", "no_publicado") not in texto.replace(caso, "")


@pytest.mark.parametrize("estado", ["ok", "sin_leer"])
def test_sin_error_no_se_publica_el_caso(estado):
    j = _extraer(URL_14036)
    j["horarios"] = {"estado": estado}
    assert "horarios_error" not in datos_publicos(j)
