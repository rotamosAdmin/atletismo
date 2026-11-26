import json

import pytest

from conftest import FIXTURES
from fam.club import Club
from fam.horarios import PdfIlegible, PlantillaDesconocida, asignar, leer_pdf
from pdfs_sinteticos import bloque, fila, pdf_horarios


def pdf_real(nombre):
    return (FIXTURES / nombre).read_bytes()


def horas(c, ca, p, i):
    return {"calentamiento": [c], "camara": [ca], "pista": [p], "inicio": [i]}


def buscar(filas, prueba, grupo):
    return next(f for f in filas if f["prueba"] == prueba and f["grupo"] == grupo)


def jornada_de(nombre):
    """Grupos de la FAM (solo nombre y hora, sin atletas) guardados de una jornada real."""
    datos = json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))
    for p in datos["pruebas"]:
        for g in p["grupos"]:
            g["atletas"] = []
    return datos


def jornada(*grupos, desc="800m Femenino"):
    """Jornada mínima: una prueba con los grupos [(nombre, hora)]."""
    return {"pruebas": [{"evento": "event1", "descripcion": desc,
                         "grupos": [{"nombre": n, "hora": h, "atletas": []} for n, h in grupos]}]}


def fila_pdf(grupo, c, ca, p, i, prueba="800m Femenino"):
    return {"prueba": prueba, "grupo": grupo, "calentamiento": [c], "camara": [ca], "pista": [p],
            "inicio": [i]}


# --- 1.3 lectura de los PDFs reales -------------------------------------------------------------------

def test_14042_serie_de_una_carrera():
    filas = leer_pdf(pdf_real("horarios_14042.pdf"))
    assert len(filas) == 33
    f = buscar(filas, "800m Femenino", "Serie 2")
    assert (f["calentamiento"], f["camara"], f["pista"], f["inicio"]) == (
        ["15:24"], ["15:54"], ["15:59"], ["16:04"])


def test_14042_pruebas_que_comparten_celda_de_horas():
    filas = leer_pdf(pdf_real("horarios_14042.pdf"))
    grupo_b = ["Peso (3kg) Sub 18 Femenino", "Peso (3kg) Sub 16 Femenino",
               "Peso (4kg) Sub 16 Masculino", "Peso (5kg) Sub 18 Masculino"]
    for prueba in grupo_b:
        f = buscar(filas, prueba, "Grupo B")
        assert (f["calentamiento"], f["camara"], f["pista"], f["inicio"]) == (
            ["18:15"], ["18:20"], ["18:25"], ["18:55"]), prueba
    # el Grupo A conserva sus horas: el de las pruebas masculinas es otro que el de las femeninas
    assert buscar(filas, "Peso (3kg) Sub 18 Femenino", "Grupo A")["inicio"] == ["16:05"]
    assert buscar(filas, "Peso (5kg) Sub 18 Masculino", "Grupo A")["inicio"] == ["17:30"]
    assert buscar(filas, "Peso (2kg) Máster Femenino", "Grupo A")["calentamiento"] == ["15:25"]


def test_14042_mismo_grupo_en_pruebas_distintas():
    filas = leer_pdf(pdf_real("horarios_14042.pdf"))
    fem = buscar(filas, "Longitud Femenino", "Grupo A")
    masc = buscar(filas, "Longitud Masculino", "Grupo A")
    assert fem["inicio"] == ["16:00"] and masc["inicio"] == ["18:35"]


def test_14038_tabla_que_continua_en_otras_paginas():
    filas = leer_pdf(pdf_real("horarios_14038.pdf"))
    assert len(filas) == 115
    # primera fila de la página 3 y de la 4: no tienen línea superior porque vienen cortadas
    f = buscar(filas, "50m Sub 10 Masculino", "Serie 5")
    assert f["pagina"] == 3 and f["inicio"] == ["11:36"] and f["calentamiento"] == ["10:56"]
    f = buscar(filas, "60m Sub 14 Femenino", "Serie 9")
    assert f["pagina"] == 4 and f["inicio"] == ["12:35"]


def test_14038_celda_con_dos_valores():
    f = buscar(leer_pdf(pdf_real("horarios_14038.pdf")), "Longitud Sub 12 Femenino", "Grupo F")
    assert f["calentamiento"] == ["11:00", "10:00"]
    assert f["camara"] == ["10:05"]


def test_no_es_un_pdf():
    with pytest.raises(PdfIlegible):
        leer_pdf(b"esto no es un pdf")


def test_plantilla_de_dos_columnas():
    pdf = pdf_horarios([[bloque("dos", [fila("Grupo A", {"acceso": ["09:40"], "inicio": ["10:00"]},
                                             ["Jabalina (500g) Sub 14 Masculino"])])]])
    with pytest.raises(PlantillaDesconocida):
        leer_pdf(pdf)


def test_pdf_sin_tabla():
    with pytest.raises(PlantillaDesconocida):
        leer_pdf(pdf_horarios([[]]))


# --- 1.3 PDFs sintéticos ------------------------------------------------------------------------------

def test_sintetico_con_celda_combinada_y_celda_ambigua():
    pdf = pdf_horarios([[bloque("cuatro", [
        fila("Grupo A", horas("10:00", "10:05", "10:10", "10:30"), ["Longitud Sub 12 Femenino",
                                                                     "Longitud Sub 12 Masculino"]),
        fila("Grupo F", {"calentamiento": ["11:00", "10:00"], "camara": ["10:05"], "pista": ["10:10"],
                         "inicio": ["10:30"]}, ["Longitud Sub 12 Femenino"]),
    ])]])
    filas = leer_pdf(pdf)
    assert len(filas) == 3
    assert buscar(filas, "Longitud Sub 12 Masculino", "Grupo A")["inicio"] == ["10:30"]
    assert buscar(filas, "Longitud Sub 12 Femenino", "Grupo F")["calentamiento"] == ["11:00", "10:00"]


# --- 2.1 asignación y validación ----------------------------------------------------------------------

def test_asignar_acepta_y_escribe_solo_calentamiento_camara_y_pista():
    j = jornada(("Serie 2", "16:04"))
    informe = asignar(j, [fila_pdf("Serie 2", "15:24", "15:54", "15:59", "16:04")])
    assert j["pruebas"][0]["grupos"][0]["horario"] == {
        "calentamiento": "15:24", "camara": "15:54", "pista": "15:59"}
    assert (informe["total"], informe["identificados"], informe["sin_identificar"]) == (1, 1, [])


def test_asignar_normaliza_acentos_mayusculas_y_ceros():
    j = jornada(("Serie 1", "9:05"), desc="Peso (2kg) Máster Femenino")
    asignar(j, [fila_pdf("SERIE  1", "08:25", "08:30", "08:35", "09:05", prueba="peso (2kg) master femenino")])
    assert "horario" in j["pruebas"][0]["grupos"][0]


def test_asignar_mismo_grupo_en_pruebas_distintas():
    j = {"pruebas": [
        {"evento": "e1", "descripcion": "Longitud Femenino",
         "grupos": [{"nombre": "Grupo A", "hora": "16:00", "atletas": []}]},
        {"evento": "e2", "descripcion": "Longitud Masculino",
         "grupos": [{"nombre": "Grupo A", "hora": "18:35", "atletas": []}]}]}
    asignar(j, [fila_pdf("Grupo A", "15:20", "15:25", "15:30", "16:00", "Longitud Femenino"),
                fila_pdf("Grupo A", "17:55", "18:00", "18:05", "18:35", "Longitud Masculino")])
    assert j["pruebas"][0]["grupos"][0]["horario"]["calentamiento"] == "15:20"
    assert j["pruebas"][1]["grupos"][0]["horario"]["calentamiento"] == "17:55"


@pytest.mark.parametrize("fila_mala,motivo", [
    (fila_pdf("Serie 1", "09:10", "09:20", "09:25", "10:00"), "no coincide con el de la FAM (09:30)"),
    ({**fila_pdf("Serie 1", "10:00", "09:05", "09:10", "09:30"), "calentamiento": ["11:00", "10:00"]},
     "varios valores"),
    (fila_pdf("Serie 1", "11:00", "09:05", "09:10", "09:30"), "fuera de orden"),
    ({**fila_pdf("Serie 1", "09:00", "09:05", "09:10", "09:30"), "camara": []}, "no trae la hora de camara"),
])
def test_asignar_rechaza_filas_dudosas(fila_mala, motivo):
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [fila_mala])
    assert "horario" not in j["pruebas"][0]["grupos"][0]
    assert informe["identificados"] == 0
    assert motivo in informe["sin_identificar"][0]["motivo"]


def test_asignar_grupo_sin_fila_en_el_pdf_y_fila_sin_grupo():
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [fila_pdf("Serie 7", "09:00", "09:05", "09:10", "09:30")])
    assert informe["sin_identificar"][0]["motivo"] == "sin fila en el PDF"
    assert informe["filas_sin_grupo"] == [{"prueba": "800m Femenino", "grupo": "Serie 7"}]


def test_asignar_filas_repetidas_distintas_se_rechazan_e_iguales_se_aceptan():
    j = jornada(("Serie 1", "09:30"))
    iguales = fila_pdf("Serie 1", "09:00", "09:05", "09:10", "09:30")
    asignar(j, [iguales, dict(iguales)])
    assert "horario" in j["pruebas"][0]["grupos"][0]
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [iguales, fila_pdf("Serie 1", "09:01", "09:05", "09:10", "09:30")])
    assert "horario" not in j["pruebas"][0]["grupos"][0]
    assert informe["sin_identificar"][0]["motivo"] == "varias filas distintas en el PDF"


def test_asignar_repetido_borra_un_horario_anterior():
    j = jornada(("Serie 1", "09:30"))
    j["pruebas"][0]["grupos"][0]["horario"] = {"calentamiento": "00:00", "camara": "00:00", "pista": "00:00"}
    asignar(j, [])
    assert "horario" not in j["pruebas"][0]["grupos"][0]


# --- 2.4 informe --------------------------------------------------------------------------------------

def test_informe_14042_33_de_33():
    j = jornada_de("horarios_14042_grupos.json")
    informe = asignar(j, leer_pdf(pdf_real("horarios_14042.pdf")))
    assert (informe["total"], informe["identificados"]) == (33, 33)
    assert informe["sin_identificar"] == [] and informe["filas_sin_grupo"] == []


def test_informe_14038_solo_el_grupo_ambiguo_queda_fuera():
    j = jornada_de("horarios_14038_grupos.json")
    informe = asignar(j, leer_pdf(pdf_real("horarios_14038.pdf")))
    assert (informe["total"], informe["identificados"]) == (115, 113)
    assert {(s["prueba"], s["grupo"]) for s in informe["sin_identificar"]} == {
        ("Longitud Sub 12 Femenino", "Grupo F"), ("Longitud Sub 12 Masculino", "Grupo F")}
    assert all("varios valores (11:00, 10:00)" in s["motivo"] for s in informe["sin_identificar"])
    assert informe["filas_sin_grupo"] == []


def test_informe_marca_los_grupos_del_club_propio():
    j = jornada_de("horarios_14038_grupos.json")
    ambiguo = next(p for p in j["pruebas"] if p["descripcion"] == "Longitud Sub 12 Femenino")
    grupo_f = next(g for g in ambiguo["grupos"] if g["nombre"] == "Grupo F")
    grupo_f["atletas"] = [{"club": "Atletismo Moralzarzal"}]
    informe = asignar(j, leer_pdf(pdf_real("horarios_14038.pdf")), Club(["Atletismo Moralzarzal"]))
    propios = {(s["prueba"], s["grupo"]): s["propio"] for s in informe["sin_identificar"]}
    assert propios == {("Longitud Sub 12 Femenino", "Grupo F"): True,
                       ("Longitud Sub 12 Masculino", "Grupo F"): False}
