import json

import pytest
from fpdf import FPDF

import pdfs_sinteticos
from conftest import FIXTURES
from fam.club import Club
from fam.horarios import PdfIlegible, PlantillaDesconocida, asignar, leer_fecha, leer_pdf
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


# --- fecha de la convocatoria -------------------------------------------------------------------------

@pytest.mark.parametrize("nombre,fecha", [("horarios_14038.pdf", "29/11/2026"),
                                          ("horarios_14042.pdf", "28/11/2026")])
def test_fecha_de_los_pdf_reales(nombre, fecha):
    assert leer_fecha(pdf_real(nombre)) == fecha


@pytest.mark.parametrize("portada,fecha", [
    (["DÍA: 28/11/2026"], "28/11/2026"),
    (["DIA: 28/11/2026"], "28/11/2026"),
    (["LUGAR: Pista", "Día : 8/11/2026"], "08/11/2026"),
    (["DÍA: 28/11/2026", "DIA: 28/11/2026"], "28/11/2026"),           # la misma fecha repetida
    ([], None),                                                        # sin línea del día
    (["Inscripciones hasta el 23/11/2026"], None),                     # otra fecha, sin «DÍA:»
    (["DÍA: 28/11/2026 y 29/11/2026"], None),
    (["DÍA: 28/11/2026", "DÍA: 29/11/2026"], None),
    (["DÍA: 31/11/2026"], None),                                       # fecha que no existe
    (["DÍA: sábado 28 de noviembre"], None),
])
def test_fecha_de_la_linea_del_dia(portada, fecha):
    assert leer_fecha(pdf_horarios([[]], portada=portada)) == fecha


def test_fecha_solo_de_la_primera_pagina():
    pdf = FPDF(unit="pt", format="A4")
    pdf.set_font("Helvetica", size=8)
    pdf.add_page()
    pdf.add_page()
    pdf.text(40, 40, "DÍA: 28/11/2026")
    assert leer_fecha(bytes(pdf.output())) is None


def test_fecha_de_algo_que_no_es_un_pdf():
    assert leer_fecha(b"esto no es un pdf") is None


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


def test_14058_cabecera_en_dos_lineas():
    filas = leer_pdf(pdf_real("horarios_14058.pdf"))
    assert len(filas) == 44
    f = buscar(filas, "200m Sub 8 Femenino", "Serie 1")
    assert (f["calentamiento"], f["camara"], f["pista"], f["inicio"]) == (
        ["10:00"], ["10:20"], ["10:25"], ["10:30"])
    f = buscar(filas, "Altura Sub 12 Masculino", "Grupo C")
    assert (f["calentamiento"], f["camara"], f["pista"], f["inicio"]) == (
        ["11:50"], ["12:10"], ["12:15"], ["12:30"])
    # cada tabla de la página 2 con las columnas de su propia cabecera
    assert buscar(filas, "Longitud Sub 14 Masculino", "Grupo D")["inicio"] == ["12:00"]
    assert buscar(filas, "Peso (2kg) Sub 10 Femenino", "Grupo A")["calentamiento"] == ["09:55"]


def test_no_es_un_pdf():
    with pytest.raises(PdfIlegible):
        leer_pdf(b"esto no es un pdf")


def dos(acceso, inicio):
    return {"acceso": [acceso], "inicio": [inicio]}


def test_tabla_de_acceso_e_inicio():
    pdf = pdf_horarios([[bloque("dos", [
        fila("Grupo A", dos("9:40", "10:00"), ["Jabalina (500g) Sub 14 Masculino",
                                               "Jabalina (400g) Sub 14 Femenino"]),
        fila("Grupo B", {"acceso": ["11:00", "11:10"], "inicio": ["11:30"]},
             ["Jabalina (500g) Sub 14 Masculino"]),
    ])]])
    filas = leer_pdf(pdf)
    assert len(filas) == 3
    assert buscar(filas, "Jabalina (400g) Sub 14 Femenino", "Grupo A") == {
        "prueba": "Jabalina (400g) Sub 14 Femenino", "grupo": "Grupo A", "pagina": 1,
        "acceso": ["09:40"], "inicio": ["10:00"]}
    assert buscar(filas, "Jabalina (500g) Sub 14 Masculino", "Grupo B")["acceso"] == ["11:00", "11:10"]


def test_la_tabla_de_cuatro_horas_no_cambia():
    pdf = pdf_horarios([[bloque("cuatro", [fila("Serie 1", horas("09:00", "09:05", "09:10", "09:30"),
                                                ["800m Femenino"])])]])
    assert leer_pdf(pdf) == [{"prueba": "800m Femenino", "grupo": "Serie 1", "pagina": 1,
                              **horas("09:00", "09:05", "09:10", "09:30")}]


def sin_columnas(monkeypatch, plantilla, *quitadas):
    """La plantilla sintética sin esas columnas (ni sus cabeceras)."""
    columnas, cabeceras = pdfs_sinteticos.PLANTILLAS[plantilla]
    for columna in quitadas:
        x0, x1 = columnas[columna]
        cabeceras = [c for c in cabeceras if not x0 <= c[0] < x1]
    monkeypatch.setitem(pdfs_sinteticos.PLANTILLAS, plantilla,
                        ({k: v for k, v in columnas.items() if k not in quitadas}, cabeceras))


COMPLETA = horas("09:00", "09:05", "09:10", "09:30")


@pytest.mark.parametrize("quitadas", [("calentamiento",), ("camara",), ("pista",), ("calentamiento", "pista"),
                                      ("calentamiento", "camara", "pista")])
def test_se_leen_las_tablas_a_las_que_les_faltan_horas(monkeypatch, quitadas):
    sin_columnas(monkeypatch, "cuatro", *quitadas)
    pdf = pdf_horarios([[bloque("cuatro", [fila("Serie 1", COMPLETA, ["800m Femenino"])])]])
    assert leer_pdf(pdf) == [{"prueba": "800m Femenino", "grupo": "Serie 1", "pagina": 1,
                              **{c: v for c, v in COMPLETA.items() if c not in quitadas}}]


def test_una_tabla_con_solo_inicio_se_lee():
    pdf = pdf_horarios([[bloque("inicio", [fila("Grupo A", {"inicio": ["10:00"]}, ["800m Femenino"])])]])
    assert leer_pdf(pdf) == [{"prueba": "800m Femenino", "grupo": "Grupo A", "pagina": 1, "inicio": ["10:00"]}]


@pytest.mark.parametrize("cabecera", ["Inicio", "Serie", "Prueba"])
def test_sin_inicio_prueba_o_grupo_es_plantilla_desconocida(monkeypatch, cabecera):
    columnas, cabeceras = pdfs_sinteticos.PLANTILLAS["cuatro"]
    monkeypatch.setitem(pdfs_sinteticos.PLANTILLAS, "cuatro",
                        (columnas, [c for c in cabeceras if c[2] != cabecera]))
    pdf = pdf_horarios([[bloque("cuatro", [fila("Serie 1", COMPLETA, ["800m Femenino"])])]])
    with pytest.raises(PlantillaDesconocida):
        leer_pdf(pdf)


def test_cabecera_en_dos_lineas_con_inicio_mas_arriba():
    pdf = pdf_horarios([[bloque("dos_lineas", [fila("Serie 1", COMPLETA, ["200m Sub 8 Femenino"])])]])
    assert leer_pdf(pdf) == [{"prueba": "200m Sub 8 Femenino", "grupo": "Serie 1", "pagina": 1, **COMPLETA}]


def test_varias_tablas_con_la_cabecera_en_dos_lineas_en_la_misma_pagina():
    pdf = pdf_horarios([[
        bloque("dos_lineas", [fila("Grupo A", horas("09:40", "10:00", "10:05", "10:15"),
                                   ["Longitud Sub 14 Femenino", "Longitud Sub 14 Masculino"])], y=180),
        bloque("dos_lineas", [fila("Grupo A", horas("09:55", "10:15", "10:20", "10:30"),
                                   ["Peso (2kg) Sub 10 Femenino"])], y=300),
        bloque("dos_lineas", [fila("Grupo A", horas("09:35", "09:55", "10:00", "10:15"),
                                   ["Altura Sub 12 Femenino"])], y=420),
    ]])
    filas = leer_pdf(pdf)
    assert len(filas) == 4
    assert buscar(filas, "Longitud Sub 14 Masculino", "Grupo A") == {
        "prueba": "Longitud Sub 14 Masculino", "grupo": "Grupo A", "pagina": 1,
        **horas("09:40", "10:00", "10:05", "10:15")}
    assert buscar(filas, "Peso (2kg) Sub 10 Femenino", "Grupo A")["calentamiento"] == ["09:55"]
    assert buscar(filas, "Altura Sub 12 Femenino", "Grupo A")["inicio"] == ["10:15"]


def test_cabecera_con_prueba_y_serie_pero_sin_inicio_es_plantilla_desconocida(monkeypatch):
    columnas, cabeceras = pdfs_sinteticos.PLANTILLAS["dos_lineas"]
    x0, x1 = columnas["inicio"]
    monkeypatch.setitem(pdfs_sinteticos.PLANTILLAS, "dos_lineas",
                        (columnas, [c for c in cabeceras if not x0 <= c[0] < x1]))
    pdf = pdf_horarios([[bloque("dos_lineas", [fila("Serie 1", COMPLETA, ["800m Femenino"])])]])
    with pytest.raises(PlantillaDesconocida, match="inicio"):
        leer_pdf(pdf)


def test_fila_con_prueba_y_grupo_como_palabras_no_es_cabecera():
    pdf = pdf_horarios([[bloque("dos_lineas", [
        fila("Serie 1", COMPLETA, ["800m Femenino"]),
        fila("Grupo Z", COMPLETA, ["Prueba inexistente"]),
    ])]])
    assert [f["prueba"] for f in leer_pdf(pdf)] == ["800m Femenino", "Prueba inexistente"]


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
    (fila_pdf("Serie 1", "11:00", "09:05", "09:10", "09:30"), "fuera de orden"),
    # sin inicio en el PDF, las demás no pueden ser posteriores al de la FAM
    ({**fila_pdf("Serie 1", "09:00", "09:05", "09:45", "09:30"), "inicio": []}, "fuera de orden"),
    ({**fila_pdf("Serie 1", "", "", "", ""), "calentamiento": [], "camara": [], "pista": [],
      "inicio": ["09:30", "10:00"]}, "varios valores"),
])
def test_asignar_rechaza_filas_dudosas(fila_mala, motivo):
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [fila_mala])
    assert "horario" not in j["pruebas"][0]["grupos"][0]
    assert informe["identificados"] == 0 and informe["incompletos"] == []
    assert motivo in informe["sin_identificar"][0]["motivo"]


@pytest.mark.parametrize("cambio,horario,faltan,motivo", [
    ({"calentamiento": ["11:00", "10:00"]}, {"camara": "09:05", "pista": "09:10"}, ["calentamiento"],
     "varios valores (11:00, 10:00)"),
    ({"pista": []}, {"calentamiento": "09:00", "camara": "09:05"}, ["pista"], "no trae la hora de pista"),
    ({"inicio": []}, {"calentamiento": "09:00", "camara": "09:05", "pista": "09:10"}, ["inicio"],
     "no trae la hora de inicio"),
    ({"inicio": ["09:30", "10:00"]}, {"calentamiento": "09:00", "camara": "09:05", "pista": "09:10"},
     ["inicio"], "varios valores"),
    ({"calentamiento": [], "camara": [], "pista": []}, {}, ["calentamiento", "camara", "pista"],
     "no trae la hora de camara"),
])
def test_asignar_omite_solo_las_horas_vacias_o_dudosas(cambio, horario, faltan, motivo):
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [{**fila_pdf("Serie 1", "09:00", "09:05", "09:10", "09:30"), **cambio}])
    g = j["pruebas"][0]["grupos"][0]
    assert g["horario"] == horario and g["hora"] == "09:30"
    assert (informe["identificados"], informe["sin_identificar"]) == (1, [])
    [incompleto] = informe["incompletos"]
    assert incompleto["faltan"] == faltan and motivo in incompleto["motivo"]


def test_asignar_ninguna_hora_legible():
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [{**fila_pdf("Serie 1", "", "", "", ""), "calentamiento": [], "camara": [],
                           "pista": [], "inicio": []}])
    assert "horario" not in j["pruebas"][0]["grupos"][0]
    assert informe["identificados"] == 0 and "no trae la hora" in informe["sin_identificar"][0]["motivo"]


def test_asignar_tabla_sin_una_columna_informa_de_la_ausencia():
    j = jornada(("Serie 1", "09:30"))
    sin_pista = fila_pdf("Serie 1", "09:00", "09:05", "", "09:30")
    del sin_pista["pista"]
    informe = asignar(j, [sin_pista])
    assert j["pruebas"][0]["grupos"][0]["horario"] == {"calentamiento": "09:00", "camara": "09:05"}
    assert informe["columnas_ausentes"] == ["pista"] and informe["incompletos"] == []


def test_asignar_solo_inicio_que_coincide_da_un_horario_vacio():
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [{"prueba": "800m Femenino", "grupo": "Serie 1", "inicio": ["09:30"]}])
    assert j["pruebas"][0]["grupos"][0]["horario"] == {}
    assert informe["identificados"] == 1
    assert informe["columnas_ausentes"] == ["calentamiento", "camara", "pista"]


@pytest.mark.parametrize("inicio,motivo", [(["10:00"], "no coincide"), ([], "no trae la hora de inicio")])
def test_asignar_solo_inicio_que_no_coincide_no_cambia_la_hora(inicio, motivo):
    j = jornada(("Serie 1", "09:30"))
    informe = asignar(j, [{"prueba": "800m Femenino", "grupo": "Serie 1", "inicio": inicio}])
    g = j["pruebas"][0]["grupos"][0]
    assert "horario" not in g and g["hora"] == "09:30"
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


# --- tablas de acceso e inicio ------------------------------------------------------------------------

JABALINA = "Jabalina (600g) Sub 16 Masculino"


def fila_acceso(grupo, acceso, inicio, prueba=JABALINA):
    return {"prueba": prueba, "grupo": grupo, "acceso": [acceso], "inicio": [inicio]}


def jornada_jabalina(*grupos, hora_prueba="09:30"):
    j = jornada(*grupos, desc=JABALINA)
    j["pruebas"][0]["hora"] = hora_prueba
    return j


def test_la_fam_publica_como_inicio_la_hora_de_acceso():
    j = jornada_jabalina(("Grupo A", "09:30"))
    informe = asignar(j, [fila_acceso("Grupo A", "09:30", "10:00")])
    assert j["pruebas"][0]["grupos"][0] == {"nombre": "Grupo A", "hora": "10:00", "atletas": [],
                                            "horario": {"camara": "09:30"}}
    assert j["pruebas"][0]["hora"] == "10:00"
    assert informe["identificados"] == 1
    assert informe["sustituidas"] == [{"evento": "event1", "prueba": JABALINA, "grupo": "Grupo A",
                                       "antes": "09:30", "despues": "10:00", "propio": False}]


def test_el_inicio_ya_coincide():
    j = jornada_jabalina(("Grupo A", "12:10"), hora_prueba="12:10")
    informe = asignar(j, [fila_acceso("Grupo A", "11:55", "12:10")])
    g = j["pruebas"][0]["grupos"][0]
    assert (g["hora"], g["horario"]) == ("12:10", {"camara": "11:55"})
    assert informe["sustituidas"] == [] and informe["columnas_ausentes"] == []


def test_la_convocatoria_prevalece_aunque_la_hora_de_la_fam_no_sea_ni_acceso_ni_inicio():
    j = jornada_jabalina(("Grupo A", "08:00"))
    asignar(j, [fila_acceso("Grupo A", "09:30", "10:00")])
    assert j["pruebas"][0]["grupos"][0]["hora"] == "10:00"


def test_la_hora_de_la_prueba_es_el_primer_inicio_de_sus_filas():
    # el grupo de las 11:50 ni siquiera está en la jornada: cuenta igualmente
    j = jornada_jabalina(("Grupo B", "12:50"), hora_prueba="12:50")
    asignar(j, [fila_acceso("Grupo B", "12:50", "13:05"), fila_acceso("Grupo A", "11:35", "11:50"),
                fila_acceso("Grupo C", "09:00", "08:00"),                       # fila dudosa: no cuenta
                fila_acceso("Grupo D", "08:00", "08:15", prueba="Otra prueba")])
    assert j["pruebas"][0]["hora"] == "11:50"


@pytest.mark.parametrize("filas,motivo", [
    ([fila_acceso("Grupo A", "10:15", "10:00")], "fuera de orden"),
    ([{**fila_acceso("Grupo A", "09:45", "10:00"), "inicio": []}], "fuera de orden"),   # posterior al de la FAM
    ([fila_acceso("Grupo A", "09:30", "10:00"), fila_acceso("Grupo A", "09:30", "10:15")],
     "varias filas distintas"),
    ([fila_acceso("Grupo A", "09:30", "10:00"),
      fila_pdf("Grupo A", "09:00", "09:05", "09:10", "09:30", JABALINA)], "varias filas distintas"),
    ([{**fila_acceso("Grupo A", "", ""), "acceso": [], "inicio": []}], "no trae la hora de acceso"),
    ([], "sin fila en el PDF"),
])
def test_una_fila_de_acceso_dudosa_deja_la_hora_de_la_fam(filas, motivo):
    j = jornada_jabalina(("Grupo A", "09:30"))
    informe = asignar(j, filas)
    g = j["pruebas"][0]["grupos"][0]
    assert g["hora"] == "09:30" and "horario" not in g
    assert j["pruebas"][0]["hora"] == "09:30"
    assert motivo in informe["sin_identificar"][0]["motivo"] and informe["sustituidas"] == []


@pytest.mark.parametrize("inicio", [[], ["10:00", "10:15"]])
def test_inicio_dudoso_conserva_la_hora_de_la_fam_y_da_la_camara(inicio):
    j = jornada_jabalina(("Grupo A", "10:00"), hora_prueba="10:00")
    informe = asignar(j, [{**fila_acceso("Grupo A", "09:30", ""), "inicio": inicio}])
    g = j["pruebas"][0]["grupos"][0]
    assert (g["hora"], g["horario"]) == ("10:00", {"camara": "09:30"})
    assert j["pruebas"][0]["hora"] == "10:00" and informe["sustituidas"] == []
    assert informe["incompletos"][0]["faltan"] == ["inicio"]


@pytest.mark.parametrize("acceso", [[], ["09:30", "09:45"]])
def test_acceso_dudoso_deja_el_inicio_de_la_convocatoria_sin_camara(acceso):
    j = jornada_jabalina(("Grupo A", "09:30"))
    informe = asignar(j, [{**fila_acceso("Grupo A", "", "10:00"), "acceso": acceso}])
    g = j["pruebas"][0]["grupos"][0]
    assert (g["hora"], g["horario"]) == ("10:00", {})
    assert j["pruebas"][0]["hora"] == "10:00" and informe["sustituidas"][0]["despues"] == "10:00"
    assert informe["incompletos"][0]["faltan"] == ["acceso"]


def test_acceso_igual_al_inicio_se_acepta():
    j = jornada_jabalina(("Grupo A", "10:00"))
    asignar(j, [fila_acceso("Grupo A", "10:00", "10:00")])
    assert j["pruebas"][0]["grupos"][0]["horario"] == {"camara": "10:00"}


def test_la_tabla_de_cuatro_horas_no_cambia_ninguna_hora():
    j = jornada(("Serie 1", "09:30"))
    j["pruebas"][0]["hora"] = "09:15"
    informe = asignar(j, [fila_pdf("Serie 1", "09:00", "09:05", "09:10", "09:30")])
    assert j["pruebas"][0]["hora"] == "09:15" and j["pruebas"][0]["grupos"][0]["hora"] == "09:30"
    assert informe["sustituidas"] == []


def test_sustitucion_leida_de_un_pdf_en_un_grupo_del_club_propio():
    j = jornada_jabalina(("Grupo A", "09:30"))
    j["pruebas"][0]["grupos"][0]["atletas"] = [{"club": "Atletismo Moralzarzal"}]
    pdf = pdf_horarios([[bloque("dos", [fila("Grupo A", dos("09:30", "10:00"), [JABALINA])])]])
    informe = asignar(j, leer_pdf(pdf), Club(["Atletismo Moralzarzal"]))
    assert j["pruebas"][0]["grupos"][0]["horario"] == {"camara": "09:30"}
    assert informe["sustituidas"][0]["propio"] is True


# --- 2.4 informe --------------------------------------------------------------------------------------

def test_informe_14042_33_de_33():
    j = jornada_de("horarios_14042_grupos.json")
    informe = asignar(j, leer_pdf(pdf_real("horarios_14042.pdf")))
    assert (informe["total"], informe["identificados"]) == (33, 33)
    assert informe["sin_identificar"] == [] and informe["filas_sin_grupo"] == []
    assert informe["incompletos"] == [] and informe["columnas_ausentes"] == []


def test_informe_14038_el_grupo_ambiguo_queda_sin_calentamiento():
    j = jornada_de("horarios_14038_grupos.json")
    informe = asignar(j, leer_pdf(pdf_real("horarios_14038.pdf")))
    assert (informe["total"], informe["identificados"]) == (115, 115)
    assert {(s["prueba"], s["grupo"]) for s in informe["incompletos"]} == {
        ("Longitud Sub 12 Femenino", "Grupo F"), ("Longitud Sub 12 Masculino", "Grupo F")}
    assert all(s["faltan"] == ["calentamiento"] and "varios valores (11:00, 10:00)" in s["motivo"]
               for s in informe["incompletos"])
    assert informe["sin_identificar"] == [] and informe["filas_sin_grupo"] == []
    ambiguo = next(p for p in j["pruebas"] if p["descripcion"] == "Longitud Sub 12 Femenino")
    grupo_f = next(g for g in ambiguo["grupos"] if g["nombre"] == "Grupo F")
    assert grupo_f["horario"] == {"camara": "10:05", "pista": "10:10"}


def test_informe_marca_los_grupos_del_club_propio():
    j = jornada_de("horarios_14038_grupos.json")
    ambiguo = next(p for p in j["pruebas"] if p["descripcion"] == "Longitud Sub 12 Femenino")
    grupo_f = next(g for g in ambiguo["grupos"] if g["nombre"] == "Grupo F")
    grupo_f["atletas"] = [{"club": "Atletismo Moralzarzal"}]
    informe = asignar(j, leer_pdf(pdf_real("horarios_14038.pdf")), Club(["Atletismo Moralzarzal"]))
    propios = {(s["prueba"], s["grupo"]): s["propio"] for s in informe["incompletos"]}
    assert propios == {("Longitud Sub 12 Femenino", "Grupo F"): True,
                       ("Longitud Sub 12 Masculino", "Grupo F"): False}


# --- combinadas -----------------------------------------------------------------------------------------

def test_asignar_combinada_por_el_nombre_de_la_prueba_suelta():
    desc = "Pentatlón Sub 18 Femenino · 60m vallas (0,762) Sub 18 Femenino"
    j = jornada(("Serie 2", "10:28"), desc=desc)
    informe = asignar(j, [fila_pdf("Serie 2", "09:58", "10:18", "10:23", "10:28",
                                   prueba="60m vallas (0,762) Sub 18 Femenino")])
    assert j["pruebas"][0]["grupos"][0]["horario"] == {
        "calentamiento": "09:58", "camara": "10:18", "pista": "10:23"}
    assert informe["filas_sin_grupo"] == []


def test_asignar_concurso_de_combinada_sin_nombre_de_grupo():
    desc = "Pentatlón Sub 18 Femenino · Altura Sub 18 Femenino"
    j = jornada(("", "10:30"), desc=desc)
    asignar(j, [fila_pdf("Grupo A", "09:50", "10:10", "10:15", "10:30", prueba="Altura Sub 18 Femenino")])
    assert j["pruebas"][0]["grupos"][0]["horario"]["camara"] == "10:10"


def test_asignar_grupo_sin_nombre_con_varias_filas_no_elige():
    j = jornada(("", "10:30"), desc="Pentatlón Sub 16 Femenino · 600m Sub 16 Femenino")
    informe = asignar(j, [fila_pdf("Serie 1", "09:50", "10:10", "10:15", "10:30", prueba="600m Sub 16 Femenino"),
                          fila_pdf("Serie 2", "09:54", "10:14", "10:19", "10:34", prueba="600m Sub 16 Femenino")])
    assert "horario" not in j["pruebas"][0]["grupos"][0]
    assert informe["sin_identificar"][0]["motivo"] == "sin fila en el PDF"
