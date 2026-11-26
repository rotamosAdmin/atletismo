import copy
import json
import re
import subprocess
from email import message_from_bytes

import pytest

from fam import __main__ as cli
from fam import avisos, correo
from fam.aviso_pdf import generar_pdf, latin1
from fam.avisos import (
    AvisosNoValidos, Suscripcion, cargar_avisos, contenido_aviso, cuerpo_html, cuerpo_texto, leer_registro,
    escribir_registro, nota_hora_prueba, resumen, seleccionar, texto_mi, texto_posicion,
)
from fam.lector import extraer_jornada
from fam.salida import problemas_privacidad
from conftest import URL_14035, URL_14036, ObtenerFixtures

SPRINT = Suscripcion(["A.D. Sprint"], ["sprint@ejemplo.es", "otro@ejemplo.es"])
VALDEMORO = Suscripcion(["A.A. Valdemoro"], ["valdemoro@ejemplo.es"])
MORALZARZAL = Suscripcion(["Atletismo Moralzarzal", "At. Moralzarzal"], ["entrenadora@ejemplo.es"])


def _extraer(url):
    return extraer_jornada(url, obtener=ObtenerFixtures(), avisar=lambda m: None)


@pytest.fixture
def j14036():
    return _extraer(URL_14036)


@pytest.fixture
def j14035():
    return _extraer(URL_14035)


def _atletas(jornada):
    return [a for p in jornada["pruebas"] for g in p["grupos"] for a in g["atletas"]]


def _renombrar_club(jornada, antes, despues, solo_primero=False):
    for a in _atletas(jornada):
        if a["club"] == antes:
            a["club"] = despues
            if solo_primero:
                return


# --- 2.1 avisos.json ----------------------------------------------------------------------------

def test_avisos_ausente_es_sin_avisos(tmp_path):
    assert cargar_avisos(tmp_path / "avisos.json") == []


def test_avisos_validos(tmp_path):
    ruta = tmp_path / "avisos.json"
    ruta.write_text(json.dumps([{"nombres": ["Atletismo Moralzarzal", "At. Moralzarzal"],
                                 "emails": ["a@x.es", "b@x.es"]}]), encoding="utf-8")
    [s] = cargar_avisos(ruta)
    assert s.nombres == ["Atletismo Moralzarzal", "At. Moralzarzal"]
    assert s.emails == ["a@x.es", "b@x.es"]


@pytest.mark.parametrize("texto,fragmento", [
    ("{no es json", "no es un JSON válido"),
    ('[{"nombres": ["A"]}]', "emails"),
    ('[{"emails": ["a@x.es"]}]', "nombres"),
    ('[{"nombres": [], "emails": ["a@x.es"]}]', "nombres"),
    ('{"nombres": ["A"], "emails": ["a@x.es"]}', "lista"),
])
def test_avisos_invalidos_dan_error_claro(tmp_path, texto, fragmento):
    ruta = tmp_path / "avisos.json"
    ruta.write_text(texto, encoding="utf-8")
    with pytest.raises(AvisosNoValidos, match=fragmento):
        cargar_avisos(ruta)


def test_avisos_ejemplo_es_valido():
    from conftest import FIXTURES
    [s] = cargar_avisos(FIXTURES.parent.parent / "avisos.ejemplo.json")
    assert s.emails == ["entrenadora@ejemplo.es"]


# --- 2.2 y 2.3 selección ------------------------------------------------------------------------

@pytest.mark.parametrize("variante", ["Atletismo Moralzarzal", "ATLETISMO MORALZARZAL", "At. Moralzarzal"])
def test_variantes_del_nombre_del_club(j14036, variante):
    _renombrar_club(j14036, "A.D. Sprint", variante, solo_primero=True)
    con, sin = seleccionar(j14036, [MORALZARZAL])
    assert con == [MORALZARZAL] and sin == []


def test_club_sin_atletas(j14036):
    con, sin = seleccionar(j14036, [MORALZARZAL, SPRINT])
    assert con == [SPRINT]
    assert [s for s, _ in sin] == [MORALZARZAL]


def test_sugiere_nombre_parecido(j14036):
    _renombrar_club(j14036, "A.D. Sprint", "A. Moralzarzal")
    solo_uno = Suscripcion(["Atletismo Moralzarzal"], ["a@x.es"])
    con, sin = seleccionar(j14036, [solo_uno])
    assert con == []
    assert sin == [(solo_uno, ["A. Moralzarzal"])]


# --- 2.4 privacidad -----------------------------------------------------------------------------

def test_privacidad_detecta_avisos_en_web(tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    assert problemas_privacidad(tmp_path) == []
    (tmp_path / "avisos.json").write_text("[]", encoding="utf-8")
    problemas = problemas_privacidad(tmp_path)
    assert len(problemas) == 1 and "avisos.json" in problemas[0]


def test_privacidad_detecta_correo_en_web(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "correo.json").write_text("{}", encoding="utf-8")
    assert any("correo.json" in p for p in problemas_privacidad(tmp_path))


# --- 3.1 y 3.2 contenido ------------------------------------------------------------------------

def test_contenido_de_un_club(j14036):
    c = contenido_aviso(j14036, SPRINT)
    assert (c["jornada"], c["fecha"], c["lugar"]) == ("Jornada de Menores 6 Gallur", "22/11/2026", "Madrid-Gallur")
    [prueba] = c["pruebas"]
    assert (prueba["hora"], prueba["descripcion"]) == ("10:30", "Longitud Sub 10 Masculino")
    assert (prueba["grupo"], prueba["hora_grupo"]) == ("Grupo A", "10:30")
    esperados = {a["nombre"] for a in _atletas(j14036) if a["club"] == "A.D. Sprint"}
    assert len(esperados) > 1
    assert {a["nombre"] for a in prueba["atletas"]} == esperados
    assert {"nombre": "Tonó Pogaze Geveno", "dorsal": "144", "categoria": "S10",
            "mi": "2.95", "calle": "", "orden": "9"} in prueba["atletas"]


def test_pruebas_ordenadas_por_hora_de_prueba_y_luego_de_grupo(j14036):
    base = j14036["pruebas"][0]
    tarde = copy.deepcopy(base)
    tarde.update(hora="10:15", descripcion="Altura Sub 14 Femenino")
    pronto = copy.deepcopy(base)
    pronto.update(hora="09:30", descripcion="Peso")
    mismo_hora_grupo_tarde = copy.deepcopy(base)
    mismo_hora_grupo_tarde.update(hora="10:15", descripcion="Pértiga")
    for g in mismo_hora_grupo_tarde["grupos"]:
        g["hora"] = "11:59"
    j14036["pruebas"] = [tarde, mismo_hora_grupo_tarde, pronto]
    c = contenido_aviso(j14036, SPRINT)
    assert [(e["hora"], e["descripcion"]) for e in c["pruebas"]] == [
        ("09:30", "Peso"), ("10:15", "Altura Sub 14 Femenino"), ("10:15", "Pértiga")]


def test_contenido_sin_resultados_licencias_ni_otros_clubes(j14035):
    c = contenido_aviso(j14035, MORALZARZAL)
    assert c["pruebas"], "Moralzarzal compite en 14035"
    for e in c["pruebas"]:
        for a in e["atletas"]:
            assert set(a) == {"nombre", "dorsal", "categoria", "mi", "calle", "orden"}
    texto = json.dumps(c, ensure_ascii=False)
    for a in _atletas(j14035):
        if a["club"] != "Atletismo Moralzarzal":
            assert a["nombre"] not in texto
        assert a["licencia"] not in texto
    assert "DNS" not in texto
    nombres = {a["nombre"] for e in c["pruebas"] for a in e["atletas"]}
    assert nombres == {a["nombre"] for a in _atletas(j14035) if a["club"] == "Atletismo Moralzarzal"}


def _serie_con_calles(j, calles):
    """Deja en la primera prueba una serie del club SPRINT con esas calles (y dorsales 101, 205...)."""
    grupo = j["pruebas"][0]["grupos"][0]
    modelo = next(a for a in grupo["atletas"] if a["club"] == "A.D. Sprint")
    grupo["atletas"] = []
    for i, calle in enumerate(calles):
        grupo["atletas"].append({**modelo, "nombre": f"Atleta {i}", "dorsal": str(101 + i * 104),
                                 "calle": calle, "orden": ""})


def test_atletas_ordenados_por_calle_y_no_por_dorsal(j14036):
    _serie_con_calles(j14036, ["6", "2"])  # dorsales 101 y 205
    [e] = contenido_aviso(j14036, SPRINT)["pruebas"]
    assert [(a["calle"], a["dorsal"]) for a in e["atletas"]] == [("2", "205"), ("6", "101")]


def test_atletas_sin_calle_ni_orden_van_al_final_por_dorsal(j14036):
    _serie_con_calles(j14036, ["0", "4", "", "1"])  # dorsales 101, 205, 309, 413
    [e] = contenido_aviso(j14036, SPRINT)["pruebas"]
    assert [a["dorsal"] for a in e["atletas"]] == ["413", "205", "101", "309"]


def test_atletas_de_un_grupo_sin_calle_ni_orden_siguen_por_dorsal(j14036):
    _serie_con_calles(j14036, ["", "", ""])
    [e] = contenido_aviso(j14036, SPRINT)["pruebas"]
    assert [a["dorsal"] for a in e["atletas"]] == ["101", "205", "309"]


def test_atletas_ordenados_por_orden_si_no_hay_calle(j14036):
    for a in j14036["pruebas"][0]["grupos"][0]["atletas"]:
        a["calle"] = ""
    [e] = contenido_aviso(j14036, SPRINT)["pruebas"]
    ordenes = [int(a["orden"]) for a in e["atletas"]]
    assert ordenes == sorted(ordenes) and len(ordenes) > 1


# --- 1.3 textos de cada dato --------------------------------------------------------------------

@pytest.mark.parametrize("calle,orden,esperado", [
    ("5", "", "Calle 5"), ("5", "3", "Calle 5"), ("0", "3", "Orden 3"), ("", "3", "Orden 3"),
    ("", "", ""), ("0", "", ""),
])
def test_texto_de_calle_u_orden(calle, orden, esperado):
    assert texto_posicion({"calle": calle, "orden": orden}) == esperado


def test_texto_de_mi():
    assert texto_mi({"mi": "8.86"}) == "MI 8.86"
    assert texto_mi({"mi": ""}) == "Sin MI"


def test_nota_de_hora_de_la_prueba_solo_si_difiere():
    assert nota_hora_prueba({"hora": "16:05", "hora_grupo": "16:25"}) == "la prueba empieza a las 16:05"
    assert nota_hora_prueba({"hora": "16:05", "hora_grupo": "16:05"}) == ""


# --- 3.3 PDF ------------------------------------------------------------------------------------

def test_pdf_valido_con_acentos_y_enye(j14036):
    for a in _atletas(j14036):
        if a["dorsal"] == "144":
            a["nombre"] = "José Carreño Peña"
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF")
    assert "José Carreño Peña".encode("latin-1") in pdf
    assert "Longitud Sub 10 Masculino".encode("latin-1") in pdf
    assert b"Cat." in pdf and b"Calle/Orden" in pdf


def test_pdf_con_caracter_fuera_de_latin1_no_falla(j14036):
    for a in _atletas(j14036):
        if a["dorsal"] == "144":
            a["nombre"] = "Łukasz Ωmega Zoë ā"
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert pdf.startswith(b"%PDF")
    assert "?ukasz ?mega Zoë a".encode("latin-1") in pdf


def test_latin1_sustituciones():
    assert latin1("Zoë Ñu ā Łu �") == "Zoë Ñu a ?u ?"


def test_pdf_lleva_mi_sin_mi_y_calle_u_orden(j14036):
    atletas = j14036["pruebas"][0]["grupos"][0]["atletas"]
    sprint = [a for a in atletas if a["club"] == "A.D. Sprint"]
    sprint[0].update(mi="8.86", calle="5", orden="")
    sprint[1].update(mi="", calle="0", orden="3")
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert b"MI 8.86" in pdf and b"Sin MI" in pdf
    assert b"Calle 5" in pdf and b"Orden 3" in pdf


def test_pdf_nombre_largo_no_desborda_su_celda(j14036):
    largo = "Nombre-Larguisimo " * 12
    j14036["pruebas"][0]["grupos"][0]["atletas"][0].update(nombre=largo, club="A.D. Sprint")
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert largo.strip().encode("latin-1") not in pdf
    assert b"Nombre-Larg" in pdf  # aparece, pero recortado


def test_pdf_indica_la_hora_de_la_prueba_si_el_grupo_empieza_despues(j14036):
    j14036["pruebas"][0]["hora"] = "10:05"
    j14036["pruebas"][0]["grupos"][0]["hora"] = "10:25"
    assert b"la prueba empieza a las 10:05" in generar_pdf(contenido_aviso(j14036, SPRINT))
    j14036["pruebas"][0]["grupos"][0]["hora"] = "10:05"
    assert b"la prueba empieza a las" not in generar_pdf(contenido_aviso(j14036, SPRINT))


def test_pdf_sin_resultados_ni_licencias(j14035):
    pdf = generar_pdf(contenido_aviso(j14035, MORALZARZAL))
    for a in _atletas(j14035):
        assert a["licencia"].encode("latin-1") not in pdf
    assert b"DNS" not in pdf
    assert b"Nomamer Naroba Guponufe" not in pdf  # atleta de otro club en la misma prueba
    assert b"Lorun Sotuzigo Pogaze" in pdf


def test_pdf_de_varias_paginas_no_corta_una_prueba(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = []
    for i in range(12):
        p = copy.deepcopy(base)
        p["hora"] = f"10:{i:02d}"
        j14036["pruebas"].append(p)
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    paginas = int(re.search(rb"/Count (\d+)", pdf).group(1))
    assert paginas > 1


PIE = "Página ".encode("latin-1")


def _pdf_de_n_pruebas(j, n, hora_grupo=None):
    base = j["pruebas"][0]
    j["pruebas"] = []
    for i in range(n):
        p = copy.deepcopy(base)
        p["hora"] = f"10:{i:02d}"
        if hora_grupo:
            for g in p["grupos"]:
                g["hora"] = hora_grupo
        j["pruebas"].append(p)
    return generar_pdf(contenido_aviso(j, SPRINT))


def _unido(pdf):
    """El PDF con el texto de cada celda en un solo (…) Tj: fpdf2 escribe aparte el total de «{nb}»."""
    return pdf.replace(b") Tj (", b"")


def _paginas(pdf):
    """Texto de cada página: el pie «Página X de N» cierra el contenido de su página."""
    return re.split(rb"\(" + re.escape(PIE) + rb"\d+ de \d+\)", _unido(pdf))[:-1]


def test_pdf_de_una_pagina_lleva_pie_1_de_1_y_ninguna_cabecera(j14036):
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert PIE + b"1 de 1" in _unido(pdf)
    assert pdf.count(b"Club: A.D. Sprint") == 1  # solo el título de la primera página


def test_pdf_de_varias_paginas_lleva_pie_en_todas_y_cabecera_desde_la_segunda(j14036):
    pdf = _pdf_de_n_pruebas(j14036, 18)
    paginas = int(re.search(rb"/Count (\d+)", pdf).group(1))
    assert paginas >= 3
    for i in range(1, paginas + 1):
        assert PIE + f"{i} de {paginas}".encode() in _unido(pdf)
    cabecera = b"Jornada de Menores 6 Gallur 22/11/2026 Club: A.D. Sprint"
    por_pagina = _paginas(pdf)
    assert len(por_pagina) == paginas
    assert cabecera not in por_pagina[0]
    assert all(cabecera in p for p in por_pagina[1:])


@pytest.mark.parametrize("hora_grupo", [None, "11:30"])
def test_ninguna_prueba_se_parte_entre_paginas(j14036, hora_grupo):
    atletas_por_prueba = len([a for a in _atletas(j14036) if a["club"] == "A.D. Sprint"])
    pdf = _pdf_de_n_pruebas(j14036, 18, hora_grupo)
    assert hora_grupo is None or pdf.count(b"la prueba empieza a las") == 18
    for pagina in _paginas(pdf):
        pruebas = pagina.count(b"Longitud Sub 10 Masculino")
        filas = pagina.count(b"(Sin MI)") + pagina.count(b"(MI ")
        assert pruebas >= 1 and filas == pruebas * atletas_por_prueba


# --- 4.1 resumen --------------------------------------------------------------------------------

def test_resumen_no_cambia_con_resultados(j14036):
    antes = resumen(contenido_aviso(j14036, SPRINT))
    for a in _atletas(j14036):
        a["resultado"] = "3.10"
        a["puesto"] = "1"
    for p in j14036["pruebas"]:
        p["estado"] = "Finalizado"
    assert resumen(contenido_aviso(j14036, SPRINT)) == antes


@pytest.mark.parametrize("campo,valor", [("mi", "9.99"), ("calle", "7"), ("orden", "99")])
def test_resumen_cambia_con_mi_calle_u_orden_de_un_atleta_del_club(j14036, campo, valor):
    antes = resumen(contenido_aviso(j14036, SPRINT))
    cambiada = copy.deepcopy(j14036)
    atleta = next(a for a in _atletas(cambiada) if a["club"] == "A.D. Sprint")
    atleta[campo] = valor
    assert resumen(contenido_aviso(cambiada, SPRINT)) != antes


def test_resumen_no_cambia_con_la_mi_de_un_atleta_de_otro_club(j14036):
    antes = resumen(contenido_aviso(j14036, SPRINT))
    otra = copy.deepcopy(j14036)
    next(a for a in _atletas(otra) if a["club"] == "A.A. Valdemoro")["mi"] = "9.99"
    assert resumen(contenido_aviso(otra, SPRINT)) == antes


def test_resumen_cambia_con_hora_o_atleta(j14036):
    antes = resumen(contenido_aviso(j14036, SPRINT))
    otra_hora = copy.deepcopy(j14036)
    otra_hora["pruebas"][0]["grupos"][0]["hora"] = "10:45"
    assert resumen(contenido_aviso(otra_hora, SPRINT)) != antes
    otra_prueba_hora = copy.deepcopy(j14036)
    otra_prueba_hora["pruebas"][0]["hora"] = "10:20"
    assert resumen(contenido_aviso(otra_prueba_hora, SPRINT)) != antes
    nuevo = copy.deepcopy(j14036)
    atleta = copy.deepcopy(next(a for a in _atletas(nuevo) if a["club"] == "A.D. Sprint"))
    atleta.update(nombre="Nuevo Atleta", dorsal="1999")
    nuevo["pruebas"][0]["grupos"][0]["atletas"].append(atleta)
    assert resumen(contenido_aviso(nuevo, SPRINT)) != antes


# --- 4.2 registro -------------------------------------------------------------------------------

def test_registro_se_crea_y_se_lee(tmp_path):
    ruta = tmp_path / ".avisos" / "enviados.json"
    assert leer_registro(ruta) == {}
    escribir_registro(ruta, {"14036|a d sprint": "abc"})
    assert leer_registro(ruta) == {"14036|a d sprint": "abc"}


@pytest.mark.parametrize("texto", ["", "   ", "{corrupto", "[1, 2]"])
def test_registro_vacio_o_corrupto_no_rompe(tmp_path, texto):
    ruta = tmp_path / "enviados.json"
    ruta.write_text(texto, encoding="utf-8")
    assert leer_registro(ruta) == {}


# --- 4.3 cuerpo ---------------------------------------------------------------------------------

def test_cuerpo_tiene_lo_mismo_que_el_pdf(j14036):
    c = contenido_aviso(j14036, SPRINT)
    cuerpo = cuerpo_texto(c)
    pdf = generar_pdf(c)
    assert cuerpo.startswith("Este es un aviso automático")
    assert "10:30  Longitud Sub 10 Masculino - Grupo A (10:30)" in cuerpo
    assert "Tonó Pogaze Geveno (dorsal 144, S10)" in cuerpo
    for e in c["pruebas"]:
        assert e["descripcion"] in cuerpo and e["descripcion"].encode("latin-1") in pdf
        for a in e["atletas"]:
            assert a["nombre"] in cuerpo and a["nombre"].encode("latin-1") in pdf
            assert f"dorsal {a['dorsal']}" in cuerpo


def test_cuerpo_con_mi_y_calle_u_orden_sin_resultados_ni_licencias(j14035):
    c = contenido_aviso(j14035, MORALZARZAL)
    cuerpo = cuerpo_texto(c)
    assert "DNS" not in cuerpo and "Nomamer Naroba" not in cuerpo
    for a in _atletas(j14035):
        assert a["licencia"] not in cuerpo
        assert a["nacimiento"] not in cuerpo
    for e in c["pruebas"]:
        for a in e["atletas"]:
            datos = " - ".join(x for x in (texto_posicion(a), texto_mi(a)) if x)
            assert f"{a['nombre']} (dorsal {a['dorsal']}, {a['categoria']}) - {datos}" in cuerpo


def test_cuerpo_muestra_mi_calle_orden_y_nota_de_hora(j14036):
    prueba = j14036["pruebas"][0]
    prueba["hora"] = "10:05"
    prueba["grupos"][0]["hora"] = "10:25"
    sprint = [a for a in prueba["grupos"][0]["atletas"] if a["club"] == "A.D. Sprint"]
    sprint[0].update(mi="8.86", calle="5", orden="")
    sprint[1].update(mi="", calle="0", orden="3")
    c = contenido_aviso(j14036, SPRINT)
    texto, cuerpo = cuerpo_texto(c), " ".join(_texto_de_html(cuerpo_html(c)).split())
    for salida in (texto, cuerpo):
        assert "MI 8.86" in salida and "Sin MI" in salida
        assert "Calle 5" in salida and "Orden 3" in salida
        assert "la prueba empieza a las 10:05" in salida
    assert f"{sprint[0]['dorsal']} {sprint[0]['nombre']} {sprint[0]['categoria']} Calle 5 MI 8.86" in cuerpo


# --- 4.7 cuerpo HTML ----------------------------------------------------------------------------

def _texto_de_html(html_):
    import html as h
    return h.unescape(re.sub(r"<[^>]+>", " ", html_))


def test_html_tiene_lo_mismo_que_el_texto(j14036):
    c = contenido_aviso(j14036, SPRINT)
    cuerpo = cuerpo_html(c)
    assert cuerpo.lstrip().startswith("<html>")
    assert "<h1" in cuerpo and "Jornada de Menores 6 Gallur</h1>" in cuerpo
    assert "<b>10:30</b>" in cuerpo and "<b>Longitud Sub 10 Masculino</b>" in cuerpo  # prueba resaltada
    visible = " ".join(_texto_de_html(cuerpo).split())
    for e in c["pruebas"]:
        assert e["hora"] in visible and e["descripcion"] in visible
        assert f"{e['grupo']} · {e['hora_grupo']}" in visible
        for a in e["atletas"]:
            assert f"{a['dorsal']} {a['nombre']} {a['categoria']}" in visible
    # no lleva nada que no lleve el texto: mismos nombres en las dos versiones
    nombres_html = {a["nombre"] for e in c["pruebas"] for a in e["atletas"] if a["nombre"] in visible}
    assert nombres_html == {a["nombre"] for e in c["pruebas"] for a in e["atletas"]}


def test_html_sin_mi_resultados_licencias_ni_otros_clubes(j14035):
    cuerpo = cuerpo_html(contenido_aviso(j14035, MORALZARZAL))
    assert "DNS" not in cuerpo and "Nomamer Naroba" not in cuerpo
    for a in _atletas(j14035):
        assert a["licencia"] not in cuerpo
    assert "Lorun Sotuzigo Pogaze" in cuerpo


def test_html_escapa_el_texto_de_la_fam(j14036):
    for a in _atletas(j14036):
        if a["dorsal"] == "144":
            a["nombre"] = "<script>alert(1)</script> & \"O'Brien\""
    j14036["nombre"] = "Jornada <b>6</b>"
    cuerpo = cuerpo_html(contenido_aviso(j14036, SPRINT))
    assert "<script" not in cuerpo and "<b>6</b>" not in cuerpo
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;O&#x27;Brien&quot;" in cuerpo
    assert "<img" not in cuerpo and "<a " not in cuerpo and "http" not in cuerpo


def test_mensaje_multipart_alternative_con_pdf(j14036):
    c = contenido_aviso(j14036, SPRINT)
    msg = correo.construir_mensaje(CONFIG, SPRINT.emails, avisos.asunto(c), cuerpo_texto(c), generar_pdf(c),
                                   "a.pdf", cuerpo_html(c))
    recibido = message_from_bytes(bytes(msg))
    assert recibido.get_content_type() == "multipart/mixed"
    alternativa, adjunto = recibido.get_payload()
    assert alternativa.get_content_type() == "multipart/alternative"
    assert [p.get_content_type() for p in alternativa.get_payload()] == ["text/plain", "text/html"]
    assert adjunto.get_content_type() == "application/pdf"
    assert alternativa.get_payload()[0].get_payload(decode=True).decode("utf-8") == cuerpo_texto(c)
    assert alternativa.get_payload()[1].get_payload(decode=True).decode("utf-8") == cuerpo_html(c)


def test_el_aviso_enviado_lleva_texto_y_html(raiz, j14036):
    enviar = Enviador()
    _avisar(j14036, raiz, enviar)
    for m in enviar.mensajes:
        tipos = [p.get_content_type() for p in m.walk() if not p.is_multipart()]
        assert tipos == ["text/plain", "text/html", "application/pdf"]


# --- 4.4 envío ----------------------------------------------------------------------------------

CONFIG = {"servidor": "smtp.ejemplo.es", "puerto": 587, "usuario": "u@ejemplo.es",
          "contrasena": "secreta", "remitente": "Avisos <u@ejemplo.es>"}


class SmtpFalso:
    """Servidor SMTP falso: registra la conversación en lugar de abrir una conexión."""
    sesiones = []

    def __init__(self, servidor, puerto, timeout=None):
        self.eventos = [("conectar", servidor, puerto)]
        self.mensajes = []
        SmtpFalso.sesiones.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.eventos.append(("cerrar",))

    def starttls(self):
        self.eventos.append(("starttls",))

    def login(self, usuario, contrasena):
        self.eventos.append(("login", usuario, contrasena))

    def send_message(self, mensaje):
        self.mensajes.append(mensaje)


def test_mensaje_y_envio(j14036):
    c = contenido_aviso(j14036, SPRINT)
    pdf = generar_pdf(c)
    msg = correo.construir_mensaje(CONFIG, SPRINT.emails, avisos.asunto(c), cuerpo_texto(c), pdf,
                                   avisos.nombre_pdf("14036", SPRINT))
    SmtpFalso.sesiones = []
    correo.enviar(CONFIG, msg, fabrica_smtp=SmtpFalso)
    [sesion] = SmtpFalso.sesiones
    assert [e[0] for e in sesion.eventos] == ["conectar", "starttls", "login", "cerrar"]
    assert sesion.eventos[2] == ("login", "u@ejemplo.es", "secreta")
    [enviado] = sesion.mensajes

    recibido = message_from_bytes(bytes(enviado))
    assert recibido["To"] == "sprint@ejemplo.es, otro@ejemplo.es"
    assert recibido["From"] == "Avisos <u@ejemplo.es>"
    assert recibido["Subject"] == "Aviso de jornada: Jornada de Menores 6 Gallur (22/11/2026)"
    partes = list(recibido.walk())
    assert [p.get_content_type() for p in partes if not p.is_multipart()] == ["text/plain", "application/pdf"]
    texto = partes[1].get_payload(decode=True).decode("utf-8")
    assert texto == cuerpo_texto(c)
    adjunto = partes[2]
    assert adjunto.get_filename() == "aviso-jornada-14036-A-D-Sprint.pdf"
    assert avisos.nombre_pdf("1", MORALZARZAL) == "aviso-jornada-1-Atletismo-Moralzarzal.pdf"
    assert avisos.nombre_pdf("1", Suscripcion(["Unión Peña, C.D."], ["a@x.es"])) == "aviso-jornada-1-Union-Pena-C-D.pdf"
    assert adjunto.get_payload(decode=True) == pdf


def test_envio_por_ssl_en_el_465(j14036):
    msg = correo.construir_mensaje(CONFIG, ["a@x.es"], "a", "b", b"%PDF", "a.pdf")
    SmtpFalso.sesiones = []
    correo.enviar({**CONFIG, "puerto": 465}, msg, fabrica_ssl=SmtpFalso)
    assert [e[0] for e in SmtpFalso.sesiones[0].eventos] == ["conectar", "login", "cerrar"]


def test_config_correo(tmp_path):
    with pytest.raises(correo.CorreoNoConfigurado, match="falta correo.json"):
        correo.cargar_config(tmp_path / "correo.json")
    (tmp_path / "correo.json").write_text('{"servidor": "x"}', encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado, match="puerto"):
        correo.cargar_config(tmp_path / "correo.json")


def test_correo_ejemplo_es_valido():
    from conftest import FIXTURES
    cfg = correo.cargar_config(FIXTURES.parent.parent / "correo.ejemplo.json")
    assert set(cfg) == set(correo.CAMPOS)


# --- 4.5 y 5.1 orquestación ---------------------------------------------------------------------

class Salida:
    def __init__(self):
        self.mostrado, self.avisos = [], []

    def __call__(self, msg):
        self.mostrado.append(msg)


@pytest.fixture
def raiz(tmp_path):
    """Carpeta de trabajo con avisos.json (Sprint y Valdemoro) y correo.json."""
    (tmp_path / "avisos.json").write_text(json.dumps([
        {"nombres": SPRINT.nombres, "emails": SPRINT.emails},
        {"nombres": VALDEMORO.nombres, "emails": VALDEMORO.emails},
    ]), encoding="utf-8")
    (tmp_path / "correo.json").write_text(json.dumps(CONFIG), encoding="utf-8")
    return tmp_path


class Enviador:
    def __init__(self, fallar_en=()):
        self.mensajes, self.fallar_en = [], fallar_en

    def __call__(self, config, mensaje):
        if any(f in mensaje["To"] for f in self.fallar_en):
            raise ConnectionError("servidor no disponible")
        self.mensajes.append(mensaje)


def _avisar(jornada, raiz, enviar, **kw):
    salida, avisos_ = Salida(), Salida()
    res = avisos.avisar_clubes(jornada, raiz, enviar=enviar, mostrar=salida, avisar=avisos_, **kw)
    return res, salida.mostrado, avisos_.mostrado


def test_primera_publicacion_envia_un_correo_por_club(raiz, j14036):
    enviar = Enviador()
    res, _, _ = _avisar(j14036, raiz, enviar)
    assert res == {"enviados": ["A.D. Sprint", "A.A. Valdemoro"], "omitidos": [], "fallidos": []}
    assert [m["To"] for m in enviar.mensajes] == ["sprint@ejemplo.es, otro@ejemplo.es", "valdemoro@ejemplo.es"]
    # ningún club ve datos ni direcciones del otro
    sprint, valdemoro = enviar.mensajes
    assert "valdemoro" not in bytes(sprint).decode("utf-8", "replace").lower()
    assert "Belufenivu Fegebusu Gupuno" in valdemoro.get_body(("plain",)).get_content()
    assert "Belufenivu Fegebusu Gupuno" not in sprint.get_body(("plain",)).get_content()
    assert len(leer_registro(raiz / ".avisos" / "enviados.json")) == 2


def test_relanzar_con_resultados_no_reenvia(raiz, j14036):
    _avisar(j14036, raiz, Enviador())
    con_resultados = copy.deepcopy(j14036)
    for a in _atletas(con_resultados):
        a["resultado"] = "3.10"
        a["puesto"] = "2"
    enviar = Enviador()
    res, _, _ = _avisar(con_resultados, raiz, enviar)
    assert enviar.mensajes == []
    assert res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"] and res["enviados"] == []


def test_cambio_de_hora_reenvia_solo_al_club_afectado(raiz, j14036):
    _avisar(j14036, raiz, Enviador())
    cambiada = copy.deepcopy(j14036)
    for g in cambiada["pruebas"][0]["grupos"]:
        if any(a["club"] == "A.D. Sprint" for a in g["atletas"]):
            g["hora"] = "10:40"
    enviar = Enviador()
    res, _, _ = _avisar(cambiada, raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint"] and res["omitidos"] == ["A.A. Valdemoro"]
    assert "10:40" in enviar.mensajes[0].get_body(("plain",)).get_content()


@pytest.mark.parametrize("campo,valor", [("calle", "5"), ("orden", "99"), ("mi", "9.99")])
def test_cambio_de_calle_orden_o_mi_reenvia_solo_al_club_afectado(raiz, j14036, campo, valor):
    _avisar(j14036, raiz, Enviador())
    cambiada = copy.deepcopy(j14036)
    atleta = next(a for a in _atletas(cambiada) if a["club"] == "A.A. Valdemoro")
    atleta[campo] = valor
    enviar = Enviador()
    res, _, _ = _avisar(cambiada, raiz, enviar)
    assert res["enviados"] == ["A.A. Valdemoro"] and res["omitidos"] == ["A.D. Sprint"]
    assert [m["To"] for m in enviar.mensajes] == ["valdemoro@ejemplo.es"]
    assert {"calle": "Calle 5", "orden": "Orden 99", "mi": "MI 9.99"}[campo] in         enviar.mensajes[0].get_body(("plain",)).get_content()


def test_atleta_nuevo_reenvia(raiz, j14036):
    _avisar(j14036, raiz, Enviador())
    nuevo = copy.deepcopy(j14036)
    atleta = copy.deepcopy(next(a for a in _atletas(nuevo) if a["club"] == "A.A. Valdemoro"))
    atleta.update(nombre="Atleta Nuevo", dorsal="1500")
    nuevo["pruebas"][0]["grupos"][1]["atletas"].append(atleta)
    enviar = Enviador()
    res, _, _ = _avisar(nuevo, raiz, enviar)
    assert res["enviados"] == ["A.A. Valdemoro"]
    assert "Atleta Nuevo" in enviar.mensajes[0].get_body(("plain",)).get_content()


def test_jornada_en_curso_no_envia(raiz, j14036):
    j14036["pruebas"].append({**copy.deepcopy(j14036["pruebas"][0]), "estado": "Finalizado"})
    enviar = Enviador()
    res, mostrado, _ = _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == [] and res == {"enviados": [], "omitidos": [], "fallidos": []}
    assert "En curso" in mostrado[0]
    assert not (raiz / ".avisos").exists()


def test_jornada_finalizada_no_envia(raiz, j14035):
    enviar = Enviador()
    suscritos = [{"nombres": MORALZARZAL.nombres, "emails": MORALZARZAL.emails}]
    (raiz / "avisos.json").write_text(json.dumps(suscritos), encoding="utf-8")
    _avisar(j14035, raiz, enviar)
    assert enviar.mensajes == []


def test_sin_avisos_json_no_hace_nada(tmp_path, j14036):
    enviar = Enviador()
    res, mostrado, avisados = _avisar(j14036, tmp_path, enviar)
    assert enviar.mensajes == [] and mostrado == [] and avisados == []


def test_avisos_json_invalido_se_informa_sin_romper(raiz, j14036):
    (raiz / "avisos.json").write_text("{roto", encoding="utf-8")
    enviar = Enviador()
    _, _, avisados = _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == [] and "no es un JSON válido" in avisados[0]


def test_club_sin_atletas_informa_parecidos(raiz, j14036):
    _renombrar_club(j14036, "A.D. Sprint", "A. Moralzarzal")
    (raiz / "avisos.json").write_text(json.dumps(
        [{"nombres": ["Atletismo Moralzarzal"], "emails": ["e@x.es"]}]), encoding="utf-8")
    enviar = Enviador()
    _, _, avisados = _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == []
    assert "no tiene atletas" in avisados[0] and "A. Moralzarzal" in avisados[0]


def test_fallo_con_un_club_no_impide_los_demas_ni_se_registra(raiz, j14036):
    enviar = Enviador(fallar_en=("sprint@",))
    res, _, avisados = _avisar(j14036, raiz, enviar)
    assert res["fallidos"] == ["A.D. Sprint"] and res["enviados"] == ["A.A. Valdemoro"]
    assert "A.D. Sprint" in avisados[0] and "servidor no disponible" in avisados[0]
    assert len(enviar.mensajes) == 1
    registro = leer_registro(raiz / ".avisos" / "enviados.json")
    assert list(registro) == ["14036|a a valdemoro"]
    # la siguiente publicación reintenta solo el fallido
    reintento = Enviador()
    res2, _, _ = _avisar(j14036, raiz, reintento)
    assert res2["enviados"] == ["A.D. Sprint"] and res2["omitidos"] == ["A.A. Valdemoro"]


def test_falta_correo_json_no_envia_ni_rompe(raiz, j14036):
    (raiz / "correo.json").unlink()
    enviar = Enviador()
    res, _, avisados = _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == []
    assert res["enviados"] == [] and res["fallidos"] == ["A.D. Sprint", "A.A. Valdemoro"]
    assert len([a for a in avisados if "falta correo.json" in a]) == 1
    assert not (raiz / ".avisos").exists()


def test_simulacion_no_envia_ni_registra(raiz, j14036):
    (raiz / "correo.json").unlink()  # simular no necesita credenciales
    enviar = Enviador()
    res, mostrado, _ = _avisar(j14036, raiz, enviar, simular=True)
    assert enviar.mensajes == []
    assert not (raiz / ".avisos").exists()
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    assert "sprint@ejemplo.es, otro@ejemplo.es" in mostrado[0] and "simulación" in mostrado[0]


# --- 5.2 integración en python -m fam ------------------------------------------------------------

@pytest.fixture
def cli_env(raiz, j14036, monkeypatch):
    """main() con la extracción, la descarga y los commits sustituidos; registra los envíos."""
    (raiz / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"]}', encoding="utf-8")
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: j14036)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")
    enviar = Enviador()
    monkeypatch.setattr(correo, "enviar", enviar)
    monkeypatch.setattr(cli, "publicar", lambda r, m, f=None: 0)
    return raiz, enviar


def _lanzar(raiz, *opciones):
    return cli.main([URL_14036, "--raiz", str(raiz), *opciones])


def test_publicar_envia_avisos(cli_env, capsys):
    raiz, enviar = cli_env
    assert _lanzar(raiz, "--publicar") == 0
    assert len(enviar.mensajes) == 2
    assert "2 enviados, 0 omitidos, 0 fallidos" in capsys.readouterr().out


def test_publicar_sin_cambios_tambien_avisa(raiz, j14036, monkeypatch):
    """publicar() real con "sin cambios" (return 0): el aviso se envía igualmente."""
    (raiz / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"]}', encoding="utf-8")
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: j14036)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "x.html")
    enviar = Enviador()
    monkeypatch.setattr(correo, "enviar", enviar)

    def git_sin_cambios(cmd, cwd=None, check=True, **kw):
        return subprocess.CompletedProcess(cmd, 0)  # "git diff --cached --quiet" -> 0: nada que commitear
    monkeypatch.setattr(cli.subprocess, "run", git_sin_cambios)
    assert _lanzar(raiz, "--publicar") == 0
    assert len(enviar.mensajes) == 2


def test_fallo_de_git_push_no_envia_nada(raiz, j14036, monkeypatch):
    (raiz / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"]}', encoding="utf-8")
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: j14036)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "x.html")
    enviar = Enviador()
    monkeypatch.setattr(correo, "enviar", enviar)

    def git(cmd, cwd=None, check=True, **kw):
        if cmd[1] == "diff":
            return subprocess.CompletedProcess(cmd, 1)  # hay cambios
        if cmd[1] == "push":
            raise subprocess.CalledProcessError(1, cmd)
        return subprocess.CompletedProcess(cmd, 0)
    monkeypatch.setattr(cli.subprocess, "run", git)
    assert _lanzar(raiz, "--publicar") == 1
    assert enviar.mensajes == []
    assert not (raiz / ".avisos").exists()


@pytest.mark.parametrize("opciones", [("--publicar", "--simular-avisos"), ("--simular-avisos",)])
def test_simulacion_no_envia_ni_escribe_registro(cli_env, capsys, opciones):
    raiz, enviar = cli_env
    assert _lanzar(raiz, *opciones) == 0
    assert enviar.mensajes == []
    assert not (raiz / ".avisos").exists()
    out = capsys.readouterr().out
    assert "simulación" in out and "sprint@ejemplo.es" in out


def test_sin_avisos_publica_sin_enviar(cli_env):
    raiz, enviar = cli_env
    assert _lanzar(raiz, "--publicar", "--sin-avisos") == 0
    assert enviar.mensajes == []


def test_alcance_club_no_cambia_los_avisos_a_otros_clubes(cli_env):
    """Con alcance «club» la web solo lleva al club propio, pero el aviso usa la jornada completa."""
    raiz, enviar = cli_env
    (raiz / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"], "alcance": "club"}', encoding="utf-8")
    assert _lanzar(raiz, "--publicar") == 0
    assert [m["To"] for m in enviar.mensajes] == ["sprint@ejemplo.es, otro@ejemplo.es", "valdemoro@ejemplo.es"]
    assert "Belufenivu Fegebusu Gupuno" in enviar.mensajes[1].get_body(("plain",)).get_content()
    assert not (raiz / "web" / "jornadas" / "14036.json").exists()  # el club propio no participa


def test_sin_publicar_no_se_avisa(cli_env):
    raiz, enviar = cli_env
    assert _lanzar(raiz) == 0
    assert enviar.mensajes == []


def test_un_fallo_de_correo_no_cambia_el_codigo_de_salida(cli_env, monkeypatch, capsys):
    raiz, _ = cli_env
    monkeypatch.setattr(correo, "enviar", Enviador(fallar_en=("sprint@", "valdemoro@")))
    assert _lanzar(raiz, "--publicar") == 0
    assert "0 enviados, 0 omitidos, 2 fallidos" in capsys.readouterr().out


def test_simular_y_sin_avisos_son_incompatibles(cli_env):
    raiz, _ = cli_env
    with pytest.raises(SystemExit):
        _lanzar(raiz, "--simular-avisos", "--sin-avisos")
