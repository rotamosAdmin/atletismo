import copy
import hashlib
import json
import re
import smtplib
import subprocess
from email import message_from_bytes

import pytest

from fam import __main__ as cli
from fam import avisos, correo
from fam.aviso_pdf import generar_pdf, latin1
from fam.avisos import (
    AvisosNoValidos, Suscripcion, cargar_avisos, contenido_aviso, cuerpo_html, cuerpo_texto, leer_registro,
    escribir_registro, hora_destacada, nota_hora_prueba, resumen, seleccionar, texto_hora_datos, texto_mi,
    texto_posicion,
)
from fam.club import Club
from fam.lector import extraer_jornada
from fam.salida import datos_publicos, escribir_jornada, problemas_privacidad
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


@pytest.mark.parametrize("direcciones,visibles,ocultas", [
    ({"emails": ["a@x.es"]}, ["a@x.es"], []),
    ({"emails": ["a@x.es"], "cco": []}, ["a@x.es"], []),
    ({"cco": ["b@x.es", " c@x.es "]}, [], ["b@x.es", "c@x.es"]),
    ({"emails": [], "cco": ["b@x.es"]}, [], ["b@x.es"]),
    ({"emails": ["a@x.es"], "cco": ["b@x.es", "c@x.es"]}, ["a@x.es"], ["b@x.es", "c@x.es"]),
    ({"emails": ["a@x.es", " B@X.es "], "cco": ["b@x.ES"]}, ["a@x.es"], ["b@x.ES"]),
    ({"emails": ["Berta <b@x.es>", "a@x.es"], "cco": ["B@x.es"]}, ["a@x.es"], ["B@x.es"]),
    ({"emails": ["b@x.es"], "cco": ["b@x.es"]}, [], ["b@x.es"]),
])
def test_avisos_con_copia_oculta(tmp_path, direcciones, visibles, ocultas):
    ruta = tmp_path / "avisos.json"
    ruta.write_text(json.dumps([{"nombres": ["A"], **direcciones}]), encoding="utf-8")
    [s] = cargar_avisos(ruta)
    assert (s.emails, s.cco) == (visibles, ocultas)


@pytest.mark.parametrize("direcciones,fragmento", [
    ({}, "alguna dirección en 'emails' o en 'cco'"),
    ({"emails": [], "cco": []}, "alguna dirección"),
    ({"cco": "b@x.es"}, "'cco'"),
    ({"cco": None, "emails": ["a@x.es"]}, "'cco'"),
    ({"cco": [""], "emails": ["a@x.es"]}, "'cco'"),
    ({"cco": [3]}, "'cco'"),
    ({"emails": "a@x.es", "cco": ["b@x.es"]}, "'emails'"),
    ({"emails": ["  "], "cco": ["b@x.es"]}, "'emails'"),
])
def test_avisos_con_direcciones_no_validas(tmp_path, direcciones, fragmento):
    ruta = tmp_path / "avisos.json"
    ruta.write_text(json.dumps([{"nombres": ["A"], **direcciones}]), encoding="utf-8")
    with pytest.raises(AvisosNoValidos, match=fragmento):
        cargar_avisos(ruta)


def test_avisos_ejemplo_es_valido():
    from conftest import FIXTURES
    [s] = cargar_avisos(FIXTURES.parent.parent / "avisos.ejemplo.json")
    assert s.emails == ["entrenadora@ejemplo.es"]
    assert s.cco == ["familia1@ejemplo.es", "familia2@ejemplo.es"]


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


def test_pruebas_con_la_misma_hora_de_grupo_por_hora_de_prueba(j14036):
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


def _prueba(base, descripcion, hora, hora_grupo, fecha=None):
    p = copy.deepcopy(base)
    p.update(descripcion=descripcion, hora=hora)
    for g in p["grupos"]:
        g["hora"] = hora_grupo
        if fecha is not None:
            g["fecha"] = fecha
    return p


def _orden(jornada, suscripcion=None):
    return [e["descripcion"] for e in contenido_aviso(jornada, suscripcion or SPRINT)["pruebas"]]


def test_hora_destacada_es_la_del_grupo_y_si_no_la_de_la_prueba():
    assert hora_destacada({"hora": "16:05", "hora_grupo": "16:25"}) == "16:25"
    assert hora_destacada({"hora": "10:00", "hora_grupo": "10:00"}) == "10:00"
    assert hora_destacada({"hora": "10:00", "hora_grupo": ""}) == "10:00"
    assert hora_destacada({"hora": "", "hora_grupo": ""}) == ""


def test_serie_tardia_de_una_prueba_temprana_va_detras(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = [_prueba(base, "60 m serie 4", "16:00", "16:40"), _prueba(base, "Peso", "16:20", "16:20")]
    assert _orden(j14036) == ["Peso", "60 m serie 4"]


def test_pruebas_ordenadas_por_la_fecha_del_grupo(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = [_prueba(base, "Domingo", "10:00", "10:00", "29/11/2026"),
                         _prueba(base, "Sábado", "17:00", "17:00", "28/11/2026")]
    assert _orden(j14036) == ["Sábado", "Domingo"]
    # sin fecha en el grupo vale la de la prueba
    for g in j14036["pruebas"][1]["grupos"]:
        g["fecha"] = ""
    j14036["pruebas"][1]["fecha"] = "30/11/2026"
    assert _orden(j14036) == ["Domingo", "Sábado"]


def test_entrada_sin_hora_va_al_final_y_sin_fecha_al_principio(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = [_prueba(base, "Sin hora", "", ""), _prueba(base, "Tarde", "18:00", "18:00")]
    assert _orden(j14036) == ["Tarde", "Sin hora"]
    j14036["pruebas"] = [_prueba(base, "Con fecha", "09:00", "09:00", "22/11/2026"),
                         _prueba(base, "Fecha mal", "18:00", "18:00", "no es fecha")]
    j14036["pruebas"][1]["fecha"] = ""
    j14036["fecha"] = ""
    assert _orden(j14036) == ["Fecha mal", "Con fecha"]


def test_orden_sin_claves_nuevas_en_las_entradas(j14036):
    claves = {"hora", "descripcion", "grupo", "hora_grupo", "atletas"}
    assert all(set(e) == claves for e in contenido_aviso(j14036, SPRINT)["pruebas"])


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
    assert nota_hora_prueba({"hora": "16:05", "hora_grupo": "16:25"}) == "Inicio prueba general: 16:05"
    assert nota_hora_prueba({"hora": "16:05", "hora_grupo": "16:05"}) == ""


# --- hora de los datos --------------------------------------------------------------------------

@pytest.mark.parametrize("extraido_en,esperado", [
    ("2026-11-26T15:45:00+00:00", "Datos del 26 nov, 16:45"),   # invierno: UTC+1
    ("2026-07-04T07:05:00+00:00", "Datos del 4 jul, 09:05"),    # verano: UTC+2
    ("2026-09-12T10:00:00+00:00", "Datos del 12 sept, 12:00"),
    ("2026-12-31T23:30:00+00:00", "Datos del 1 ene, 00:30"),    # en Madrid ya es el día siguiente
    ("2026-06-30T22:00:00+00:00", "Datos del 1 jul, 00:00"),
    ("", ""), (None, ""), ("ayer", ""),
])
def test_texto_de_la_hora_de_los_datos(extraido_en, esperado):
    assert texto_hora_datos(extraido_en) == esperado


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
    assert b"Inicio prueba general: 10:05" in generar_pdf(contenido_aviso(j14036, SPRINT))
    j14036["pruebas"][0]["grupos"][0]["hora"] = "10:05"
    assert b"Inicio prueba general" not in generar_pdf(contenido_aviso(j14036, SPRINT))


def test_pdf_sin_resultados_ni_licencias(j14035):
    pdf = generar_pdf(contenido_aviso(j14035, MORALZARZAL))
    for a in _atletas(j14035):
        assert a["licencia"].encode("latin-1") not in pdf
    assert b"DNS" not in pdf
    assert b"Nomamer Naroba Guponufe" not in pdf  # atleta de otro club en la misma prueba
    assert b"Lorun Sotuzigo Pogaze" in pdf


def test_pdf_destaca_la_hora_del_grupo(j14036):
    j14036["pruebas"][0]["hora"] = "16:05"
    j14036["pruebas"][0]["grupos"][0]["hora"] = "16:25"
    pdf = _unido(generar_pdf(contenido_aviso(j14036, SPRINT)))
    assert b"(16:25  Longitud Sub 10 Masculino)" in pdf
    assert b"16:05  Longitud" not in pdf
    assert b"Inicio prueba general: 16:05" in pdf


def _separadores(texto):
    """Líneas sueltas dibujadas (las tablas usan rectángulos): solo los separadores entre pruebas."""
    return len(re.findall(rb"[\d.]+ [\d.]+ m [\d.]+ [\d.]+ l S", texto))


def test_pdf_separa_las_pruebas_con_una_linea(j14036):
    base = j14036["pruebas"][0]
    sprint = [a for a in base["grupos"][0]["atletas"] if a["club"] == "A.D. Sprint"]
    base["grupos"][0]["atletas"] = sprint[:1]  # pruebas cortas: caben varias en una página
    j14036["pruebas"] = [_prueba(base, f"Prueba {i}", f"10:{i:02d}", f"10:{i:02d}") for i in range(4)]
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    assert int(re.search(rb"/Count (\d+)", pdf).group(1)) == 1
    assert _separadores(pdf) == 3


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


def _por_columna(pdf, dorsales):
    """[(página, columna, títulos, filas de atletas, separadores)] de las columnas con alguna prueba.

    Los títulos son las palabras «Prueba»/«Longitud» que abren cada prueba (con su ``top``), las filas las
    celdas con un dorsal de ``dorsales`` y los separadores las líneas sueltas (las tablas son rectángulos).
    """
    import io
    import pdfplumber
    salida = []
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        for n, pagina in enumerate(doc.pages, 1):
            mitad = pagina.width / 2
            palabras = pagina.extract_words()
            for col, dentro in ((0, lambda x: x < mitad), (1, lambda x: x >= mitad)):
                titulos = sorted(w["top"] for w in palabras if w["text"] in ("Prueba", "Longitud") and dentro(w["x0"]))
                filas = sum(1 for w in palabras if w["text"] in dorsales and dentro(w["x0"]))
                lineas = sum(1 for l in pagina.lines if dentro(l["x0"]))
                if titulos:
                    salida.append((n, col, titulos, filas, lineas))
    return salida


def _dorsales_sprint(j):
    return {a["dorsal"] for a in _atletas(j) if a["club"] == "A.D. Sprint"}


@pytest.mark.parametrize("hora_grupo", [None, "11:30"])
def test_ninguna_prueba_se_parte_entre_columnas_ni_paginas(j14036, hora_grupo):
    dorsales = _dorsales_sprint(j14036)
    atletas_por_prueba = len([a for a in _atletas(j14036) if a["club"] == "A.D. Sprint"])
    pdf = _pdf_de_n_pruebas(j14036, 18, hora_grupo)
    assert hora_grupo is None or pdf.count(b"Inicio prueba general") == 18
    columnas = _por_columna(pdf, dorsales)
    assert sum(len(t) for _, _, t, _, _ in columnas) == 18
    for _, _, titulos, filas, lineas in columnas:
        assert filas == len(titulos) * atletas_por_prueba  # cada prueba con todos sus atletas en su columna
        assert lineas == len(titulos) - 1  # la primera prueba de cada columna no lleva línea


def test_pdf_apaisado(j14036):
    import io
    import pdfplumber
    with pdfplumber.open(io.BytesIO(generar_pdf(contenido_aviso(j14036, SPRINT)))) as doc:
        assert all(pg.width > pg.height for pg in doc.pages)
        assert round(doc.pages[0].width / 72 * 25.4) == 297


def test_las_pruebas_llenan_la_izquierda_luego_la_derecha_y_luego_otra_pagina(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = [_prueba(base, f"Prueba {i:02d}", f"10:{i:02d}", f"10:{i:02d}") for i in range(30)]
    pdf = generar_pdf(contenido_aviso(j14036, SPRINT))
    columnas = _por_columna(pdf, _dorsales_sprint(j14036))
    assert [(n, c) for n, c, *_ in columnas][:3] == [(1, 0), (1, 1), (2, 0)]
    # la columna derecha empieza a la misma altura que la izquierda de su página
    assert abs(columnas[1][2][0] - columnas[0][2][0]) < 1
    # el orden de lectura (columna a columna) es el del aviso
    import io
    import pdfplumber
    leidas = []
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        for pagina in doc.pages:
            mitad = pagina.width / 2
            for dentro in (lambda x: x < mitad, lambda x: x >= mitad):
                palabras = [w for w in pagina.extract_words() if dentro(w["x0"])]
                leidas += [palabras[i + 1]["text"] for i, w in enumerate(palabras)
                           if w["text"] == "Prueba" and i + 1 < len(palabras)]
    assert leidas == [f"{i:02d}" for i in range(30)]


def test_textos_largos_no_invaden_la_otra_columna(j14036):
    import io
    import pdfplumber
    base = j14036["pruebas"][0]
    largo = "Descripcion-muy-larga " * 10
    j14036["pruebas"] = [_prueba(base, largo, "10:00", "10:00")]
    j14036["pruebas"][0]["grupos"][0]["nombre"] = "Grupo-larguisimo " * 10
    with pdfplumber.open(io.BytesIO(generar_pdf(contenido_aviso(j14036, SPRINT)))) as doc:
        pagina = doc.pages[0]
        # por debajo del título de la jornada y por encima del pie, que va centrado
        palabras = [w for w in pagina.extract_words() if 60 < w["top"] < pagina.height - 45]
        assert any(w["text"].startswith("Descripcion") for w in palabras)
        assert all(w["x1"] <= pagina.width / 2 for w in palabras)  # todo en la columna izquierda


def test_un_nombre_largo_cabe_entero_con_letra_mas_pequena(j14036):
    nombre = "Lozogabupe Vesodu De Pinado Batozás Del Geló"
    j14036["pruebas"][0]["grupos"][0]["atletas"][0].update(nombre=nombre, club="A.D. Sprint")
    assert latin1(nombre).encode("latin-1") in generar_pdf(contenido_aviso(j14036, SPRINT))


def test_grupo_y_nota_en_una_linea(j14036):
    j14036["pruebas"][0]["hora"] = "16:05"
    j14036["pruebas"][0]["grupos"][0]["hora"] = "16:25"
    pdf = _unido(generar_pdf(contenido_aviso(j14036, SPRINT)))
    assert b"(Grupo A - 16:25 - Inicio prueba general: 16:05)" in pdf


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


def _huella_de_antes(contenido):
    """La huella con el orden de antes de este cambio (hora de la prueba y luego la del grupo)."""
    pruebas = sorted(contenido["pruebas"], key=lambda e: (avisos._minutos(e["hora"]),
                                                          avisos._minutos(e["hora_grupo"]), e["descripcion"]))
    sin_hora = {k: v for k, v in {**contenido, "pruebas": pruebas}.items() if k != "datos"}
    return hashlib.sha256(json.dumps(sin_hora, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


@pytest.mark.parametrize("jornada,suscripcion", [("j14036", SPRINT), ("j14036", VALDEMORO)])
def test_resumen_igual_al_de_antes_si_el_orden_no_cambia(request, jornada, suscripcion):
    c = contenido_aviso(request.getfixturevalue(jornada), suscripcion)
    assert c["pruebas"]
    assert resumen(c) == _huella_de_antes(c)


def test_resumen_cambia_si_cambia_el_orden(j14036):
    base = j14036["pruebas"][0]
    # serie tardía de una prueba temprana: antes iba primero y ahora va detrás
    j14036["pruebas"] = [_prueba(base, "Peso", "16:20", "16:20"), _prueba(base, "Altura", "16:00", "16:40")]
    c = contenido_aviso(j14036, SPRINT)
    assert [e["descripcion"] for e in c["pruebas"]] == ["Peso", "Altura"]
    assert resumen(c) != _huella_de_antes(c)


def test_resumen_cambia_en_una_jornada_real_con_un_grupo_tardio(j14035):
    # Longitud empieza a las 10:30 pero el grupo de Moralzarzal a las 12:15: pasa detrás de los 500 m
    c = contenido_aviso(j14035, MORALZARZAL)
    assert [e["descripcion"] for e in c["pruebas"]][-1] == "Longitud Sub 10 Femenino"
    assert resumen(c) != _huella_de_antes(c)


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
        assert "Inicio prueba general: 10:05" in salida
    assert f"{sprint[0]['dorsal']} {sprint[0]['nombre']} {sprint[0]['categoria']} Calle 5 MI 8.86" in cuerpo


def test_cuerpo_destaca_la_hora_del_grupo(j14036):
    j14036["pruebas"][0]["hora"] = "16:05"
    j14036["pruebas"][0]["grupos"][0]["hora"] = "16:25"
    c = contenido_aviso(j14036, SPRINT)
    texto, html_ = cuerpo_texto(c), cuerpo_html(c)
    assert "16:25  Longitud Sub 10 Masculino - Grupo A (16:25) - Inicio prueba general: 16:05" in texto
    assert "16:05  Longitud" not in texto
    assert "<b>16:25</b> &nbsp;<b>Longitud Sub 10 Masculino</b>" in html_
    assert "Inicio prueba general: 16:05" in " ".join(_texto_de_html(html_).split())


def test_texto_html_y_pdf_llevan_las_pruebas_en_el_mismo_orden(j14036):
    base = j14036["pruebas"][0]
    j14036["pruebas"] = [_prueba(base, "Serie tardia", "16:00", "16:40"), _prueba(base, "Peso", "16:20", "16:20"),
                         _prueba(base, "Disco", "09:00", "09:00", "23/11/2026")]
    c = contenido_aviso(j14036, SPRINT)
    esperado = ["16:20  Peso", "16:40  Serie tardia", "09:00  Disco"]
    texto = cuerpo_texto(c)
    visible = " ".join(_texto_de_html(cuerpo_html(c)).split())
    pdf = _unido(generar_pdf(c))
    for salida, buscar in ((texto, esperado), (visible, [x.replace("  ", " ") for x in esperado]),
                           (pdf, [x.encode("latin-1") for x in esperado])):
        posiciones = [salida.index(x) for x in buscar]
        assert posiciones == sorted(posiciones)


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
        assert hora_destacada(e) in visible and e["descripcion"] in visible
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


class SmtpTransmite(smtplib.SMTP):
    """``send_message`` es el de la biblioteca estándar; solo se sustituye la conexión (``sendmail``)."""
    envios = []

    def __init__(self, servidor, puerto, timeout=None):
        super().__init__()  # sin servidor no abre ninguna conexión

    def __exit__(self, *a):
        pass

    def starttls(self):
        pass

    def login(self, usuario, contrasena):
        pass

    def ehlo_or_helo_if_needed(self):
        pass

    def sendmail(self, remitente, destinos, mensaje, mail_options=(), rcpt_options=()):
        SmtpTransmite.envios.append((remitente, list(destinos), mensaje))
        return {}


@pytest.mark.parametrize("visibles,ocultas,para", [
    (["visible@ejemplo.es"], ["oculta1@ejemplo.es", "oculta2@ejemplo.es"], "visible@ejemplo.es"),
    ([], ["oculta1@ejemplo.es", "oculta2@ejemplo.es"], CONFIG["remitente"]),
    (["visible@ejemplo.es", "otra@ejemplo.es"], [], "visible@ejemplo.es, otra@ejemplo.es"),
])
def test_copia_oculta_en_el_sobre_y_no_en_el_mensaje(raiz, j14036, visibles, ocultas, para):
    (raiz / "avisos.json").write_text(json.dumps(
        [{"nombres": SPRINT.nombres, "emails": visibles, "cco": ocultas}]), encoding="utf-8")
    SmtpTransmite.envios = []
    res, _, _ = _avisar(j14036, raiz, lambda c, m: correo.enviar(c, m, fabrica_smtp=SmtpTransmite))
    assert res["enviados"] == ["A.D. Sprint"]
    [(remitente, sobre, transmitido)] = SmtpTransmite.envios  # un único correo
    assert remitente == "u@ejemplo.es"
    del_remitente = [] if visibles else ["u@ejemplo.es"]
    assert sorted(sobre) == sorted(visibles + del_remitente + ocultas)
    recibido = message_from_bytes(transmitido)
    assert recibido["To"] == para
    assert recibido["Bcc"] is None and b"bcc:" not in transmitido.lower()
    # ni en las cabeceras ni en ninguna parte decodificada (texto, HTML y PDF)
    todo = transmitido + b"".join(p.get_payload(decode=True) for p in recibido.walk() if not p.is_multipart())
    for oculta in ocultas:
        assert oculta.encode() not in todo


def test_config_correo(tmp_path):
    with pytest.raises(correo.CorreoNoConfigurado, match="falta correo.json"):
        correo.cargar_config(tmp_path / "correo.json")
    (tmp_path / "correo.json").write_text('{"servidor": "x"}', encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado, match="puerto"):
        correo.cargar_config(tmp_path / "correo.json")


def test_correo_ejemplo_es_valido():
    from conftest import FIXTURES
    cfg = correo.cargar_config(FIXTURES.parent.parent / "correo.ejemplo.json")
    assert set(cfg) == set(correo.CAMPOS) | {"soporte", "pruebas"}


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


# --- hora de los datos en el aviso --------------------------------------------------------------

ANTES, DESPUES = "2026-11-26T15:45:00+00:00", "2026-11-26T17:00:00+00:00"
TEXTO_ANTES, TEXTO_DESPUES = "Datos del 26 nov, 16:45", "Datos del 26 nov, 18:00"


def test_el_pdf_el_texto_y_el_html_muestran_la_misma_hora(j14036):
    j14036["extraido_en"] = ANTES
    c = contenido_aviso(j14036, SPRINT)
    assert c["datos"] == TEXTO_ANTES
    assert TEXTO_ANTES in cuerpo_texto(c).splitlines()
    assert TEXTO_ANTES in _texto_de_html(cuerpo_html(c))
    assert TEXTO_ANTES.encode("latin-1") in generar_pdf(c)


def test_la_hora_solo_va_en_la_primera_pagina_del_pdf(j14036):
    j14036["extraido_en"] = ANTES
    pdf = _pdf_de_n_pruebas(j14036, 18)
    paginas = _paginas(pdf)
    assert TEXTO_ANTES.encode() in paginas[0] and pdf.count(TEXTO_ANTES.encode()) == 1


def test_sin_hora_valida_no_se_muestra_ninguna_linea(j14036):
    j14036["extraido_en"] = ""
    c = contenido_aviso(j14036, SPRINT)
    assert "datos" not in c
    for salida in (cuerpo_texto(c), cuerpo_html(c)):
        assert "Datos del" not in salida
    assert b"Datos del" not in generar_pdf(c)


def test_la_huella_no_cuenta_la_hora_de_los_datos(j14036):
    c = contenido_aviso(j14036, SPRINT)
    sin_hora = {k: v for k, v in c.items() if k != "datos"}
    assert "datos" in c and "datos" not in sin_hora
    # la huella de un contenido sin hora es la de antes de que el aviso la llevara
    anterior = hashlib.sha256(json.dumps(sin_hora, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    assert resumen(sin_hora) == anterior == resumen(c) == resumen({**c, "datos": TEXTO_DESPUES})


def test_solo_cambia_la_hora_no_se_reenvia(raiz, j14036):
    j14036["extraido_en"] = ANTES
    _avisar(j14036, raiz, Enviador())
    j14036["extraido_en"] = DESPUES
    enviar = Enviador()
    res, _, _ = _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == [] and res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"]


def test_registro_anterior_a_la_hora_no_reenvia(raiz, j14036):
    j14036["extraido_en"] = ""  # el contenido de antes no llevaba la hora
    _avisar(j14036, raiz, Enviador())
    j14036["extraido_en"] = DESPUES
    enviar = Enviador()
    _avisar(j14036, raiz, enviar)
    assert enviar.mensajes == []


def test_el_reenvio_por_otro_cambio_lleva_la_hora_nueva(raiz, j14036):
    web = raiz / "web"
    j14036["extraido_en"] = ANTES
    escribir_jornada(j14036, web)
    _avisar(j14036, raiz, Enviador())
    cambiada = copy.deepcopy(j14036)
    cambiada["extraido_en"] = DESPUES
    for g in cambiada["pruebas"][0]["grupos"]:
        g["hora"] = "10:40"
    escribir_jornada(cambiada, web)
    enviar = Enviador()
    _avisar(cambiada, raiz, enviar)
    assert enviar.mensajes
    for m in enviar.mensajes:
        assert TEXTO_DESPUES in m.get_body(("plain",)).get_content()


def test_el_aviso_lleva_la_hora_conservada_y_otro_club_la_de_su_extraccion(tmp_path, j14036):
    solo_sprint = Club(["A.D. Sprint"], "club")
    primera = copy.deepcopy(j14036)
    primera["extraido_en"] = ANTES
    escribir_jornada(primera, tmp_path, solo_sprint)
    j14036["extraido_en"] = DESPUES
    escribir_jornada(j14036, tmp_path, solo_sprint)  # sin cambios: la web conserva la hora
    assert contenido_aviso(j14036, SPRINT)["datos"] == TEXTO_ANTES
    assert contenido_aviso(j14036, VALDEMORO)["datos"] == TEXTO_DESPUES  # sus atletas no se publican
    # una suscripción con un nombre que no se publica: parte de sus datos no están en la web
    ambos = Suscripcion(["A.D. Sprint", "A.A. Valdemoro"], ["a@x.es"])
    assert contenido_aviso(j14036, ambos)["datos"] == TEXTO_DESPUES


def test_con_alcance_todos_cualquier_club_lleva_la_hora_publicada(tmp_path, j14036):
    primera = copy.deepcopy(j14036)
    primera["extraido_en"] = ANTES
    escribir_jornada(primera, tmp_path)
    j14036["extraido_en"] = DESPUES
    escribir_jornada(j14036, tmp_path)
    for club in (SPRINT, VALDEMORO):
        assert contenido_aviso(j14036, club)["datos"] == TEXTO_ANTES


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
    assert not any("copia oculta" in linea for linea in mostrado)


@pytest.mark.parametrize("simular", [False, True])
@pytest.mark.parametrize("visibles,esperado", [
    (["v@ejemplo.es"], "-> v@ejemplo.es, o1@ejemplo.es (copia oculta), o2@ejemplo.es (copia oculta)"),
    ([], "-> o1@ejemplo.es (copia oculta), o2@ejemplo.es (copia oculta)"),
])
def test_la_salida_marca_las_direcciones_ocultas(raiz, j14036, simular, visibles, esperado):
    (raiz / "avisos.json").write_text(json.dumps([{"nombres": SPRINT.nombres, "emails": visibles,
                                                   "cco": ["o1@ejemplo.es", "o2@ejemplo.es"]}]), encoding="utf-8")
    _, mostrado, _ = _avisar(j14036, raiz, Enviador(), simular=simular)
    assert esperado in mostrado[0] and ("simulación" in mostrado[0]) == simular
    assert "u@ejemplo.es" not in "\n".join(mostrado)  # el remitente no se imprime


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


# --- horarios de calentamiento, cámara y pista en el aviso ---------------------------------------------------

import io  # noqa: E402

import pdfplumber  # noqa: E402

from fam.avisos import (  # noqa: E402
    AVISOS_ERROR_HORARIOS, MARCA_SIN_HORARIOS, aviso_error_horarios, horas_horario, marca_horarios,
    texto_error_horarios, texto_horarios,
)

NO_ACCESIBLE = AVISOS_ERROR_HORARIOS["pdf_no_accesible"]
DOCUMENTO = AVISOS_ERROR_HORARIOS["documento_no_reconocido"]
PDF_NO_RECONOCIDO = AVISOS_ERROR_HORARIOS["pdf_no_reconocido"]

TIRA_A = "Calentamiento 10:00 - Cámara 10:25 - Pista 10:27 - Inicio 10:30"


def con_horarios(jornada, estado="ok", sin=()):
    """Copia con el horario de cada grupo (30 min de calentamiento antes del inicio), salvo los de ``sin``."""
    j = copy.deepcopy(jornada)
    j["horarios"] = {"estado": estado}
    if estado != "ok":
        return j
    for p in j["pruebas"]:
        for g in p["grupos"]:
            if g["nombre"] in sin:
                continue
            h, m = (int(x) for x in g["hora"].split(":"))
            t = lambda d: f"{(h * 60 + m + d) // 60:02d}:{(h * 60 + m + d) % 60:02d}"
            g["horario"] = {"calentamiento": t(-30), "camara": t(-5), "pista": t(-3)}
    return j


def texto_pdf(pdf):
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        return "\n".join(p.extract_text() or "" for p in doc.pages)


def en_una_linea(texto):
    """El texto de un PDF sin saltos de línea: el aviso general ocupa varias."""
    return " ".join(texto.split())


def las_tres_versiones(contenido):
    msg_texto = cuerpo_texto(contenido)
    return msg_texto, cuerpo_html(contenido), texto_pdf(generar_pdf(contenido))


# 6.1 contenido

def test_contenido_con_horario_solo_en_los_grupos_que_lo_tienen(j14036):
    j = con_horarios(j14036, sin=("Grupo B",))
    c = contenido_aviso(j, VALDEMORO)  # Valdemoro compite en el Grupo B de event14
    assert c["horarios"] == "ok" and "horario" not in c["pruebas"][0]
    c = contenido_aviso(j, SPRINT)
    assert c["pruebas"][0]["horario"] == {"calentamiento": "10:00", "camara": "10:25", "pista": "10:27"}


def test_contenido_sin_leer_los_horarios_no_dice_nada_de_ellos(j14036):
    assert j14036["horarios"] == {"estado": "sin_leer"}
    c = contenido_aviso(j14036, SPRINT)
    assert "horarios" not in c and all("horario" not in e for e in c["pruebas"])


def test_contenido_con_horarios_no_cuela_otros_datos(j14036):
    texto = json.dumps(contenido_aviso(con_horarios(j14036), SPRINT), ensure_ascii=False)
    for prohibido in ("licencia", "nacimiento", "resultado", "puesto", "M-9000045-A-T-s", "Valdemoro"):
        assert prohibido not in texto


def test_textos_de_horarios():
    e = {"hora": "16:00", "hora_grupo": "16:04", "horario": {"calentamiento": "15:24", "camara": "15:54", "pista": "15:59"}}
    assert texto_horarios(e) == "Calentamiento 15:24 - Cámara 15:54 - Pista 15:59 - Inicio 16:04"
    assert [(x[0], x[2]) for x in horas_horario(e)] == [("Calentamiento", False), ("Cámara", False),
                                                         ("Pista", False), ("Inicio", True)]
    assert texto_horarios({"hora": "16:00", "hora_grupo": "16:04"}) == ""
    assert marca_horarios({"horarios": "ok"}, {}) == MARCA_SIN_HORARIOS
    assert marca_horarios({"horarios": "ok"}, e) == ""
    assert marca_horarios({"horarios": "error"}, {}) == "" and marca_horarios({}, {}) == ""
    assert aviso_error_horarios({"horarios": "error", "aviso_horarios": "x"}) == "x"
    assert aviso_error_horarios({"horarios": "ok"}) == "" and aviso_error_horarios({}) == ""
    assert AVISOS_ERROR_HORARIOS == {
        "pdf_no_accesible": "Error verificando horarios de cámara de llamada (PDF no accesible), "
                            "recomendada verificación manual posterior",
        "documento_no_reconocido": "Error verificando horarios de cámara de llamada (formato de documento no "
                                   "reconocido), recomendada verificación manual posterior",
        "pdf_no_reconocido": "Error verificando horarios de cámara de llamada (formato del PDF no reconocido), "
                             "recomendada verificación manual posterior",
    }
    assert texto_error_horarios(None) == texto_error_horarios("otro") == NO_ACCESIBLE


# 6.1 y 6.2 las tres versiones llevan lo mismo

def test_horarios_en_texto_html_y_pdf(j14036):
    c = contenido_aviso(con_horarios(j14036), SPRINT)
    texto, html_, pdf = las_tres_versiones(c)
    assert f"       {TIRA_A}\n" in texto
    for etiqueta, hora in (("Calentamiento", "10:00"), ("Cámara", "10:25"), ("Pista", "10:27"), ("Inicio", "10:30")):
        assert f">{etiqueta}</div>" in html_ and f">{hora}</div>" in html_
    assert TIRA_A in pdf
    assert MARCA_SIN_HORARIOS not in texto + html_ + pdf and NO_ACCESIBLE not in texto + html_ + pdf


def test_html_de_horarios_solo_con_estilos_en_linea_y_sin_imagenes(j14036):
    html_ = cuerpo_html(contenido_aviso(con_horarios(j14036), SPRINT))
    assert "<img" not in html_ and "<style" not in html_ and "<script" not in html_ and "<link" not in html_


def test_grupo_sin_horarios_lleva_la_marca_en_las_tres_versiones(j14036):
    # Valdemoro compite en el Grupo B, que se deja sin horarios; el resto de grupos sí los tiene
    c = contenido_aviso(con_horarios(j14036, sin=("Grupo B",)), VALDEMORO)
    texto, html_, pdf = las_tres_versiones(c)
    assert f"       (!) {MARCA_SIN_HORARIOS}\n" in texto
    assert MARCA_SIN_HORARIOS in html_ and f"(!) {MARCA_SIN_HORARIOS}" in pdf
    assert "Calentamiento" not in texto + pdf  # ese club no tiene ningún otro grupo


def test_el_aviso_mantiene_los_horarios_de_otros_grupos_si_uno_no_se_identifica(j14036):
    j = con_horarios(j14036, sin=("Grupo B",))
    # un atleta de Sprint también en el Grupo B: sus dos grupos, uno con horarios y otro con la marca
    atleta = copy.deepcopy(next(a for a in _atletas(j) if a["club"] == "A.D. Sprint"))
    atleta.update(nombre="Atleta Doble", dorsal="1501")
    j["pruebas"][0]["grupos"][1]["atletas"].append(atleta)
    texto, _, pdf = las_tres_versiones(contenido_aviso(j, SPRINT))
    assert TIRA_A in texto and TIRA_A in pdf
    assert MARCA_SIN_HORARIOS in texto and MARCA_SIN_HORARIOS in pdf


def test_pdf_ilegible_pone_el_aviso_general_y_ninguna_marca_por_grupo(j14036):
    c = contenido_aviso(con_horarios(j14036, estado="error"), SPRINT)
    texto, html_, pdf = las_tres_versiones(c)
    assert texto.count(NO_ACCESIBLE) == 1 and f"(!) {NO_ACCESIBLE}" in texto
    assert NO_ACCESIBLE in html_ and f"(!) {NO_ACCESIBLE}" in en_una_linea(pdf)
    assert MARCA_SIN_HORARIOS not in texto + html_ + pdf and "Calentamiento" not in texto + pdf
    assert "Belufenivu" not in texto  # el resto del aviso sigue siendo solo del club
    assert "Tadopevan Supisagises Fenozevava" in texto  # y lleva los atletas, calle u orden y MI de siempre


def test_aviso_general_va_antes_que_las_pruebas(j14036):
    texto, _, _ = las_tres_versiones(contenido_aviso(con_horarios(j14036, estado="error"), SPRINT))
    assert texto.index(NO_ACCESIBLE) < texto.index("Longitud Sub 10 Masculino")


def test_html_escapa_las_horas_y_las_marcas(j14036):
    c = contenido_aviso(con_horarios(j14036), SPRINT)
    c["pruebas"][0]["horario"]["calentamiento"] = "<b>10:00</b>"
    assert "&lt;b&gt;10:00&lt;/b&gt;" in cuerpo_html(c) and "<b>10:00</b>" not in cuerpo_html(c)


# 6.2 el PDF no parte una prueba entre dos páginas

def test_pdf_con_horarios_no_parte_una_prueba_entre_paginas(j14036):
    c = contenido_aviso(con_horarios(j14036), SPRINT)
    base = c["pruebas"][0]
    c["pruebas"] = [copy.deepcopy(base) for _ in range(30)]
    for i, e in enumerate(c["pruebas"]):
        if i % 3 == 0:
            e.pop("horario")  # alterna con la marca de «no disponibles»
    c["horarios"] = "ok"
    with pdfplumber.open(io.BytesIO(generar_pdf(c))) as doc:
        assert len(doc.pages) >= 3
        pruebas = 0
        for pagina in doc.pages:
            txt = pagina.extract_text() or ""
            # cada prueba que empieza en la página tiene también su tabla de atletas
            assert txt.count("Longitud Sub 10 Masculino") == txt.count("Dorsal Atleta"), txt
            pruebas += txt.count("Longitud Sub 10 Masculino")
        assert pruebas == 30


# 6.3 reenvío según la huella

def _enviados(res):
    return res["enviados"]


def test_horarios_corregidos_reenvian_el_aviso_completo(raiz, j14036):
    _avisar(con_horarios(j14036, sin=("Grupo A",)), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint"] and res["omitidos"] == ["A.A. Valdemoro"]
    assert TIRA_A in enviar.mensajes[0].get_body(("plain",)).get_content()
    # y relanzar sin cambios ya no vuelve a enviar
    res, _, _ = _avisar(con_horarios(j14036), raiz, Enviador())
    assert res["enviados"] == []


def test_primer_aviso_con_el_pdf_ilegible_lleva_el_aviso_de_error(raiz, j14036):
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036, estado="error"), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    for m in enviar.mensajes:
        assert NO_ACCESIBLE in m.get_body(("plain",)).get_content()
        assert NO_ACCESIBLE in m.get_body(("html",)).get_content()
        pdf = next(m.iter_attachments()).get_content()
        assert NO_ACCESIBLE in en_una_linea(texto_pdf(pdf))


def test_fallo_posterior_del_pdf_reenvia_con_el_aviso_de_error(raiz, j14036):
    _avisar(con_horarios(j14036), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036, estado="error"), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"] and res["omitidos"] == []
    assert NO_ACCESIBLE in enviar.mensajes[0].get_body(("plain",)).get_content()


def test_el_mismo_error_repetido_no_reenvia(raiz, j14036):
    _avisar(con_horarios(j14036, estado="error"), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036, estado="error"), raiz, enviar)
    assert enviar.mensajes == [] and res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"]


def test_recuperacion_tras_un_error_reenvia_completo(raiz, j14036):
    _avisar(con_horarios(j14036, estado="error"), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    cuerpo = enviar.mensajes[0].get_body(("plain",)).get_content()
    assert TIRA_A in cuerpo and NO_ACCESIBLE not in cuerpo


def test_registro_anterior_a_los_horarios_reenvia_con_horarios(raiz, j14036):
    # registro escrito por una versión anterior: huella del contenido sin ninguna clave de horarios
    registro = {f"{j14036['id']}|{s.clave}": resumen(contenido_aviso(j14036, s)) for s in (SPRINT, VALDEMORO)}
    escribir_registro(raiz / ".avisos" / "enviados.json", registro)
    res, _, _ = _avisar(con_horarios(j14036), raiz, Enviador())
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]  # una sola vez, porque el contenido ha cambiado
    res, _, _ = _avisar(con_horarios(j14036), raiz, Enviador())
    assert res["enviados"] == []


@pytest.mark.parametrize("datos", ["2026-11-26T15:45:00+00:00", ""])
@pytest.mark.parametrize("tipo", ["descarga", "formato", "plantilla"])
def test_el_mensaje_de_error_se_lee_entero_dentro_de_los_margenes(j14036, datos, tipo):
    j14036["extraido_en"] = datos
    mensaje = texto_error_horarios({"descarga": "pdf_no_accesible", "formato": "documento_no_reconocido",
                                    "plantilla": "pdf_no_reconocido"}[tipo])
    pdf = generar_pdf(contenido_aviso(con_error(j14036, tipo=tipo), SPRINT))
    margen = 15 * 72 / 25.4  # en puntos
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        pagina = doc.pages[0]
        palabras = pagina.extract_words()
        assert all(p["x0"] >= margen and p["x1"] <= pagina.width - margen for p in palabras)
        texto = " ".join(pagina.extract_text().split())
        assert f"(!) {mensaje}" in texto
        # el recuadro también queda dentro de los márgenes y las pruebas empiezan por debajo
        assert all(r["x0"] >= margen - 0.1 and r["x1"] <= pagina.width - margen + 0.1 for r in pagina.rects)
        fin = max(p["bottom"] for p in palabras if p["text"] == "posterior")
        assert fin < next(p["top"] for p in palabras if p["text"] == "Longitud")


# reenvío al cambiar el texto del aviso

TEXTO_ANTERIOR = "Error conectando con la Federación, recomendada verificación manual"


def _registrar(raiz, jornada, quitar):
    """Registro como lo dejó la versión anterior: la huella del contenido sin las claves ``quitar``."""
    registro = {}
    for s in (SPRINT, VALDEMORO):
        c = contenido_aviso(jornada, s)
        registro[f"{jornada['id']}|{s.clave}"] = resumen({k: v for k, v in c.items() if k not in quitar})
    escribir_registro(raiz / ".avisos" / "enviados.json", registro)


@pytest.mark.parametrize("estado,quitar", [
    ("error", ("aviso_horarios",)),                      # llevaba el texto anterior (no estaba en el contenido)
    ("no_publicado", ("aviso_horarios", "horarios")),    # sin enlace no llevaba ningún mensaje
])
def test_un_aviso_enviado_con_el_texto_anterior_o_sin_mensaje_se_reenvia(raiz, j14036, estado, quitar):
    j = con_horarios(j14036, estado=estado)
    _registrar(raiz, j, quitar)
    enviar = Enviador()
    res, _, _ = _avisar(j, raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    for m in enviar.mensajes:
        for cuerpo in (m.get_body(("plain",)).get_content(), m.get_body(("html",)).get_content()):
            assert NO_ACCESIBLE in cuerpo and TEXTO_ANTERIOR not in cuerpo
    res, _, _ = _avisar(j, raiz, Enviador())
    assert res["enviados"] == []  # una sola vez


def test_del_enlace_roto_a_sin_enlace_no_se_reenvia(raiz, j14036):
    _avisar(con_horarios(j14036, estado="error"), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036, estado="no_publicado"), raiz, enviar)
    assert enviar.mensajes == [] and res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"]


def test_un_aviso_con_horarios_enviado_antes_del_cambio_de_texto_no_se_reenvia(raiz, j14036):
    j = con_horarios(j14036)
    assert "aviso_horarios" not in contenido_aviso(j, SPRINT)  # su huella es la de antes
    _registrar(raiz, j, ("aviso_horarios",))
    enviar = Enviador()
    res, _, _ = _avisar(j, raiz, enviar)
    assert enviar.mensajes == [] and res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"]


# --- horarios con solo algunas horas ---------------------------------------------------------------------------

def con_camara(jornada, camara="10:30", inicio="11:00", fecha="28/11/2026"):
    """Copia como la deja una convocatoria de acceso e inicio: fecha, cámara, e inicio como hora."""
    j = copy.deepcopy(jornada)
    j["horarios"] = {"estado": "ok"}
    j["fecha"] = fecha
    for p in j["pruebas"]:
        p["hora"] = inicio
        for g in p["grupos"]:
            g["hora"] = inicio
            g["horario"] = {} if camara is None else {"camara": camara}
    return j


def test_camara_e_inicio_en_texto_html_y_pdf_con_la_hora_corregida(j14036):
    c = contenido_aviso(con_camara(j14036), SPRINT)
    assert c["fecha"] == "28/11/2026"
    assert c["pruebas"][0]["horario"] == {"camara": "10:30"} and c["pruebas"][0]["hora_grupo"] == "11:00"
    texto, html_, pdf = las_tres_versiones(c)
    assert "       Cámara 10:30 - Inicio 11:00\n" in texto and "Grupo A (11:00)" in texto
    assert "Cámara 10:30 - Inicio 11:00" in pdf and "Grupo A - 11:00" in pdf
    for etiqueta, hora in (("Cámara", "10:30"), ("Inicio", "11:00")):
        assert f">{etiqueta}</div>" in html_ and f">{hora}</div>" in html_
    todo = texto + html_ + pdf
    assert "Calentamiento" not in todo and "Pista 1" not in todo and "Acceso" not in todo
    assert MARCA_SIN_HORARIOS not in todo and "empieza a las" not in todo
    assert "28/11/2026" in texto and "28/11/2026" in html_ and "28/11/2026" in pdf


def test_falta_una_hora_se_muestran_las_demas(j14036):
    j = con_horarios(j14036)
    for p in j["pruebas"]:
        for g in p["grupos"]:
            del g["horario"]["calentamiento"]
    c = contenido_aviso(j, SPRINT)
    texto, html_, pdf = las_tres_versiones(c)
    tira = "Cámara 10:25 - Pista 10:27 - Inicio 10:30"
    assert f"       {tira}\n" in texto and tira in pdf
    assert all(f">{e}</div>" in html_ for e in ("Cámara", "Pista", "Inicio"))
    assert "Calentamiento" not in texto + html_ + pdf and MARCA_SIN_HORARIOS not in texto + html_ + pdf


def test_solo_inicio_muestra_el_inicio_y_no_la_marca(j14036):
    c = contenido_aviso(con_camara(j14036, camara=None), SPRINT)
    assert c["pruebas"][0]["horario"] == {}
    texto, html_, pdf = las_tres_versiones(c)
    assert "       Inicio 11:00\n" in texto and "Inicio 11:00" in pdf and ">Inicio</div>" in html_
    assert MARCA_SIN_HORARIOS not in texto + html_ + pdf and "Cámara" not in texto + html_ + pdf
    assert datos_publicos(con_camara(j14036, camara=None))["pruebas"][0]["grupos"][0]["horario"] == {}


@pytest.mark.parametrize("cambio", [{"fecha": "02/12/2026"}, {"camara": "10:15"}, {"inicio": "11:15"},
                                    {"camara": None}])
def test_un_cambio_de_fecha_o_de_horas_reenvia(raiz, j14036, cambio):
    _avisar(con_camara(j14036), raiz, Enviador())
    res, _, _ = _avisar(con_camara(j14036), raiz, Enviador())
    assert res["enviados"] == []
    res, _, _ = _avisar(con_camara(j14036, **cambio), raiz, Enviador())
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]


def test_la_huella_de_una_jornada_de_cuatro_horas_no_cambia(j14036):
    j = copy.deepcopy(j14036)
    j["horarios"] = {"estado": "ok"}
    j["pruebas"][0]["grupos"][0]["horario"] = {"calentamiento": "10:00", "camara": "10:25", "pista": "10:27"}
    # huella calculada con el código anterior a las tablas de acceso e inicio: si cambia, se reenviarían avisos
    assert resumen(contenido_aviso(j, SPRINT)) == "ddb09f386647a656ad74dcf95fe80141a5d2c9fa43c317e0279d7c035badde9a"


def test_los_datos_publicos_llevan_solo_las_horas_que_hay(j14036):
    publicos = datos_publicos(con_camara(j14036))
    assert publicos["pruebas"][0]["grupos"][0]["horario"] == {"camara": "10:30"}


# --- 6.4 aviso al servicio técnico cuando no se pueden leer los horarios -------------------------------------

SOPORTE = ["soporte@ejemplo.es", "guardia@ejemplo.es"]
URL_PDF = "https://www.atletismomadrid.com/images/stories/ficheros/eventos/reglamentos/gallur_v3.pdf"


def con_error(jornada, tipo="descarga", url=URL_PDF, mensaje="OSError: 404 Client Error: Not Found"):
    j = con_horarios(jornada, estado="error")
    j["horarios"] = {"estado": "error", "url": url, "tipo": tipo, "mensaje": mensaje}
    return j


@pytest.fixture
def raiz_soporte(raiz):
    (raiz / "correo.json").write_text(json.dumps({**CONFIG, "soporte": SOPORTE}), encoding="utf-8")
    return raiz


def _soporte(jornada, raiz, enviar, **kw):
    salida, avisos_ = Salida(), Salida()
    res = avisos.avisar_soporte(jornada, raiz, enviar=enviar, mostrar=salida, avisar=avisos_, **kw)
    return res, salida.mostrado, avisos_.mostrado


def test_sin_error_no_se_avisa_al_servicio_tecnico(raiz_soporte, j14036):
    enviar = Enviador()
    assert _soporte(con_horarios(j14036), raiz_soporte, enviar)[0] is None
    assert _soporte(j14036, raiz_soporte, enviar)[0] is None  # sin PDF publicado tampoco es un error
    assert enviar.mensajes == []


def test_pdf_ilegible_avisa_al_servicio_tecnico(raiz_soporte, j14036):
    enviar = Enviador()
    res, mostrado, _ = _soporte(con_error(j14036), raiz_soporte, enviar)
    assert res == "enviado" and len(enviar.mensajes) == 1
    m = enviar.mensajes[0]
    assert m["To"] == ", ".join(SOPORTE)
    assert "14036" in m["Subject"] and "horarios" in m["Subject"]
    cuerpo = m.get_content()
    for dato in (j14036["id"], j14036["nombre"], URL_14036, URL_PDF, "descarga", "404 Client Error",
                 "integración con la Federación"):
        assert dato in cuerpo, dato
    assert any("enviado" in x and "2 direcciones" in x for x in mostrado)
    assert not any("soporte@ejemplo.es" in x for x in mostrado)  # las direcciones son de correo.json
    assert leer_registro(raiz_soporte / ".avisos" / "enviados.json")[f"{j14036['id']}|soporte"]


def test_el_aviso_tecnico_no_lleva_datos_de_atletas_ni_de_clubes(raiz_soporte, j14036):
    enviar = Enviador()
    _soporte(con_error(j14036), raiz_soporte, enviar)
    m = enviar.mensajes[0]
    texto = bytes(m).decode("utf-8", "replace")
    assert not m.is_multipart() and list(m.iter_attachments()) == []
    for a in _atletas(j14036):
        assert a["nombre"] not in texto and a["club"] not in texto and a["licencia"] not in texto
    assert "sprint@ejemplo.es" not in texto and "valdemoro@ejemplo.es" not in texto  # ni correos de clubes


def test_mismo_error_no_se_repite_y_otro_error_si(raiz_soporte, j14036):
    _soporte(con_error(j14036), raiz_soporte, Enviador())
    enviar = Enviador()
    res, mostrado, _ = _soporte(con_error(j14036, mensaje="OSError: 404 a otra hora"), raiz_soporte, enviar)
    assert res == "omitido" and enviar.mensajes == [] and any("sin cambios" in x for x in mostrado)
    res, _, _ = _soporte(con_error(j14036, tipo="plantilla", mensaje="la tabla no tiene columnas"),
                         raiz_soporte, enviar)
    assert res == "enviado" and len(enviar.mensajes) == 1
    res, _, _ = _soporte(con_error(j14036, url=URL_PDF.replace("v3", "v4")), raiz_soporte, enviar)
    assert res == "enviado" and len(enviar.mensajes) == 2


def test_otra_jornada_con_el_mismo_error_si_avisa(raiz_soporte, j14036, j14035):
    _soporte(con_error(j14036), raiz_soporte, Enviador())
    enviar = Enviador()
    assert _soporte(con_error(j14035), raiz_soporte, enviar)[0] == "enviado"


def test_se_avisa_aunque_no_haya_clubes_ni_la_jornada_este_en_lista_de_salida(tmp_path, j14036):
    (tmp_path / "correo.json").write_text(json.dumps({**CONFIG, "soporte": SOPORTE}), encoding="utf-8")
    j = con_error(j14036)
    j["pruebas"][0]["estado"] = "Finalizado"
    enviar = Enviador()
    assert _soporte(j, tmp_path, enviar)[0] == "enviado"  # sin avisos.json y con la jornada en curso


def test_sin_soporte_configurado_informa_y_no_registra(raiz, j14036):
    enviar = Enviador()
    res, _, avisos_ = _soporte(con_error(j14036), raiz, enviar)  # correo.json sin «soporte»
    assert res == "fallido" and enviar.mensajes == []
    assert any("soporte" in a and "correo.json" in a for a in avisos_)
    assert not (raiz / ".avisos").exists()


def test_sin_correo_json_informa_y_no_falla(tmp_path, j14036):
    res, _, avisos_ = _soporte(con_error(j14036), tmp_path, Enviador())
    assert res == "fallido" and any("no se avisa al servicio técnico" in a for a in avisos_)


@pytest.mark.parametrize("soporte", ["soporte@ejemplo.es", [], [""], [3], {"a": 1}])
def test_soporte_mal_formado(tmp_path, soporte):
    (tmp_path / "correo.json").write_text(json.dumps({**CONFIG, "soporte": soporte}), encoding="utf-8")
    if soporte == []:
        assert correo.destinos_soporte(correo.cargar_config(tmp_path / "correo.json")) == []
        return
    with pytest.raises(correo.CorreoNoConfigurado, match="soporte"):
        correo.cargar_config(tmp_path / "correo.json")


def test_correo_json_sin_soporte_sigue_siendo_valido(tmp_path):
    (tmp_path / "correo.json").write_text(json.dumps(CONFIG), encoding="utf-8")
    config = correo.cargar_config(tmp_path / "correo.json")
    assert correo.destinos_soporte(config) == []


def test_envio_fallido_informa_no_registra_y_se_reintenta(raiz_soporte, j14036):
    res, _, avisos_ = _soporte(con_error(j14036), raiz_soporte, Enviador(fallar_en=("soporte@",)))
    assert res == "fallido" and any("ConnectionError" in a for a in avisos_)
    assert not (raiz_soporte / ".avisos").exists()
    enviar = Enviador()
    assert _soporte(con_error(j14036), raiz_soporte, enviar)[0] == "enviado" and len(enviar.mensajes) == 1


def test_simulacion_y_sin_avisos_no_envian_ni_registran(raiz_soporte, j14036):
    enviar = Enviador()
    res, mostrado, _ = _soporte(con_error(j14036), raiz_soporte, enviar, simular=True)
    assert res == "simulado" and enviar.mensajes == []
    assert "simulación" in mostrado[0] and "2 direcciones" in mostrado[0] and "soporte@ejemplo.es" not in mostrado[0]
    res, mostrado, _ = _soporte(con_error(j14036), raiz_soporte, enviar, simular=True, motivo_sin_envio="sin avisos")
    assert "sin avisos" in mostrado[0] and enviar.mensajes == []
    assert not (raiz_soporte / ".avisos").exists()


# integración en python -m fam

@pytest.fixture
def cli_error(raiz_soporte, j14036, monkeypatch):
    (raiz_soporte / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"]}', encoding="utf-8")
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: con_error(j14036))
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")
    enviar = Enviador()
    monkeypatch.setattr(correo, "enviar", enviar)
    monkeypatch.setattr(cli, "publicar", lambda r, m, f=None: 0)
    return raiz_soporte, enviar


def _para_soporte(enviar):
    return [m for m in enviar.mensajes if m["To"] == ", ".join(SOPORTE)]


def test_publicar_con_pdf_ilegible_avisa_a_los_clubes_y_al_servicio_tecnico(cli_error, capsys):
    raiz, enviar = cli_error
    assert _lanzar(raiz, "--publicar") == 0
    assert len(enviar.mensajes) == 3 and len(_para_soporte(enviar)) == 1
    assert enviar.mensajes[-1]["To"] == ", ".join(SOPORTE)  # después de los avisos a los clubes
    for m in enviar.mensajes[:2]:
        assert NO_ACCESIBLE in m.get_body(("plain",)).get_content()
    out = capsys.readouterr().out
    assert "Aviso técnico: enviado (2 direcciones)" in out and "soporte@ejemplo.es" not in out


def test_relanzar_con_el_mismo_error_no_repite_el_aviso_tecnico(cli_error):
    raiz, enviar = cli_error
    _lanzar(raiz, "--publicar")
    _lanzar(raiz, "--publicar")
    assert len(enviar.mensajes) == 3


@pytest.mark.parametrize("opcion,motivo", [("--simular-avisos", "simulación"), ("--sin-avisos", "sin avisos")])
def test_simulacion_y_sin_avisos_no_envian_el_aviso_tecnico(cli_error, capsys, opcion, motivo):
    raiz, enviar = cli_error
    assert _lanzar(raiz, "--publicar", opcion) == 0
    assert _para_soporte(enviar) == [] and enviar.mensajes == []
    out = capsys.readouterr().out
    assert f"Aviso técnico ({motivo}): se avisaría al servicio técnico (2 direcciones)" in out
    assert "soporte@ejemplo.es" not in out
    assert not (raiz / ".avisos").exists()


def test_sin_pdf_ilegible_no_hay_aviso_tecnico(cli_env, capsys):
    raiz, enviar = cli_env
    assert _lanzar(raiz, "--publicar") == 0
    assert "Aviso técnico" not in capsys.readouterr().out
    assert all("horarios" not in m["Subject"] for m in enviar.mensajes)


def test_jornada_sin_enlace_avisa_a_los_clubes_pero_no_al_servicio_tecnico(cli_error, j14036, monkeypatch, capsys):
    raiz, enviar = cli_error
    j14036["horarios"] = {"estado": "no_publicado"}
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: j14036)
    assert _lanzar(raiz, "--publicar") == 0
    assert "Aviso técnico" not in capsys.readouterr().out
    assert enviar.mensajes and _para_soporte(enviar) == []
    for m in enviar.mensajes:
        assert NO_ACCESIBLE in m.get_body(("plain",)).get_content()


def test_el_fallo_del_aviso_tecnico_no_cambia_el_codigo_de_salida(cli_error, monkeypatch, capsys):
    raiz, _ = cli_error
    monkeypatch.setattr(correo, "enviar", Enviador(fallar_en=("soporte@",)))
    assert _lanzar(raiz, "--publicar") == 0
    out = capsys.readouterr().out
    assert "no se ha podido avisar al servicio técnico: ConnectionError" in out


# --- el texto del error de horarios según el caso ------------------------------------------------------------

CASOS = [("enlace", NO_ACCESIBLE), ("descarga", NO_ACCESIBLE), ("formato", DOCUMENTO),
         ("pdf", PDF_NO_RECONOCIDO), ("plantilla", PDF_NO_RECONOCIDO)]


@pytest.mark.parametrize("tipo,texto", CASOS)
def test_primer_aviso_con_el_texto_de_su_caso(raiz, j14036, tipo, texto):
    enviar = Enviador()
    res, _, _ = _avisar(con_error(j14036, tipo=tipo), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    otros = [t for t in AVISOS_ERROR_HORARIOS.values() if t != texto]
    for m in enviar.mensajes:
        pdf = en_una_linea(texto_pdf(next(m.iter_attachments()).get_content()))
        for cuerpo in (m.get_body(("plain",)).get_content(), m.get_body(("html",)).get_content(), pdf):
            assert texto in cuerpo and not any(o in cuerpo for o in otros)


def test_sin_enlace_lleva_el_texto_de_pdf_no_accesible(j14036):
    j = con_horarios(j14036, estado="no_publicado")
    assert contenido_aviso(j, SPRINT)["aviso_horarios"] == NO_ACCESIBLE


def test_cambia_el_caso_del_error_y_se_reenvia(raiz, j14036):
    _avisar(con_error(j14036, tipo="descarga"), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_error(j14036, tipo="plantilla"), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    cuerpo = enviar.mensajes[0].get_body(("plain",)).get_content()
    assert PDF_NO_RECONOCIDO in cuerpo and NO_ACCESIBLE not in cuerpo


@pytest.mark.parametrize("antes", ["enlace", "descarga"])
def test_del_enlace_o_descarga_rotos_a_sin_enlace_no_se_reenvia(raiz, j14036, antes):
    _avisar(con_error(j14036, tipo=antes), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036, estado="no_publicado"), raiz, enviar)
    assert enviar.mensajes == [] and res["omitidos"] == ["A.D. Sprint", "A.A. Valdemoro"]


def test_error_de_formato_avisado_como_no_accesible_se_reenvia(raiz, j14036):
    j = con_error(j14036, tipo="plantilla")
    # registro de la versión anterior: el mismo error, avisado con «(PDF no accesible)»
    registro = {f"{j['id']}|{s.clave}": resumen({**contenido_aviso(j, s), "aviso_horarios": NO_ACCESIBLE})
                for s in (SPRINT, VALDEMORO)}
    escribir_registro(raiz / ".avisos" / "enviados.json", registro)
    enviar = Enviador()
    res, _, _ = _avisar(j, raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    assert PDF_NO_RECONOCIDO in enviar.mensajes[0].get_body(("plain",)).get_content()
    res, _, _ = _avisar(j, raiz, Enviador())
    assert res["enviados"] == []  # una sola vez


def test_el_pdf_se_recupera_tras_un_error_de_formato(raiz, j14036):
    _avisar(con_error(j14036, tipo="plantilla"), raiz, Enviador())
    enviar = Enviador()
    res, _, _ = _avisar(con_horarios(j14036), raiz, enviar)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    cuerpo = enviar.mensajes[0].get_body(("plain",)).get_content()
    assert TIRA_A in cuerpo and not any(t in cuerpo for t in AVISOS_ERROR_HORARIOS.values())


@pytest.mark.parametrize("tipo,texto", CASOS)
def test_el_correo_tecnico_cita_el_texto_de_su_caso(raiz_soporte, j14036, tipo, texto):
    enviar = Enviador()
    _soporte(con_error(j14036, tipo=tipo), raiz_soporte, enviar)
    cuerpo = enviar.mensajes[0].get_content()
    assert f"Los clubes han recibido su aviso con «{texto}»." in cuerpo
    assert f"Tipo de error: {tipo}" in cuerpo
