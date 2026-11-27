"""Modo automático: decisiones puras con el reloj inyectado (portada, horario, frecuencia, horizonte,
retención de lecturas dudosas y fallos)."""

from datetime import date, datetime, timedelta, timezone

import pytest

from fam import automatico as a
from conftest import BASE

UTC = timezone.utc


def madrid(*args):
    return datetime(*args, tzinfo=a.MADRID)


def d(texto):
    return a.fecha(texto)


# --- 1.1 portada -----------------------------------------------------------------------------------------

def portada(items, titulo="Result. en Directo"):
    lis = "".join(f"<li>{x}</li>" for x in items)
    return (f"<html><body><aside><h2>Otra cosa</h2><div><ul><li>28.11 - <a href='{BASE}/1/index.html'>x</a></li>"
            f"</ul></div><h2>{titulo}</h2><div class='compt_circu_principal'><ul>{lis}</ul></div><br />"
            "<div><h2>Cross</h2><a href='images/stories/ficheros/eventos/resultadosDirecto/999/index.html'>y</a>"
            "</div></aside></body></html>")


def enlace(id_, fecha="28.11", pagina="index.html", nombre="Jornada"):
    return (f"{fecha} - <a href='images/stories/ficheros/eventos/resultadosDirecto/{id_}/{pagina}' "
            f"target='_blank'>{nombre}</a> - Gallur")


def test_portada_lee_las_jornadas_validas_con_su_url_y_fecha():
    html = portada([enlace("14037", "28.11"), enlace("14038", "29.11")])
    assert a.leer_portada(html, date(2026, 11, 27)) == [
        {"id": "14037", "url": f"{BASE}/14037/index.html", "fecha": "28/11/2026"},
        {"id": "14038", "url": f"{BASE}/14038/index.html", "fecha": "29/11/2026"},
    ]


def test_portada_ignora_otros_enlaces_y_las_jornadas_fuera_de_la_seccion():
    html = portada([
        enlace("14069", pagina="index.php"),                         # no es un índice de resultados en directo
        "28.11 - <a href='https://otra.web/resultadosDirecto/5/index.html'>z</a>",
        "28.11 - <a href='/images/cartel.jpg'>Cartel</a>",
        "28.11 - <a>sin enlace</a>",
        enlace("14268"),
        enlace("14268"),                                             # repetida
    ])
    assert [j["id"] for j in a.leer_portada(html, date(2026, 11, 27))] == ["14268"]


def test_portada_con_la_seccion_vacia_no_es_un_fallo():
    assert a.leer_portada(portada([]), date(2026, 11, 27)) == []


@pytest.mark.parametrize("html", [
    portada([enlace("14037")], titulo="Resultados"),
    "<html><body><h2>Result. en Directo</h2></body></html>",       # sin lista
    "",
])
def test_portada_sin_la_seccion_no_se_reconoce(html):
    with pytest.raises(a.PortadaNoReconocida):
        a.leer_portada(html, date(2026, 11, 27))


@pytest.mark.parametrize("hoy,lista,esperada", [
    (date(2026, 12, 30), "02.01", "02/01/2027"),
    (date(2027, 1, 2), "30.12", "30/12/2026"),
    (date(2026, 11, 27), "21.11", "21/11/2026"),
    (date(2026, 11, 27), "31.02", None),                             # fecha imposible
])
def test_portada_deduce_el_anio_mas_cercano(hoy, lista, esperada):
    assert a.leer_portada(portada([enlace("14037", lista)]), hoy)[0]["fecha"] == esperada


def test_portada_sin_fecha_en_la_lista():
    html = portada(["<a href='images/stories/ficheros/eventos/resultadosDirecto/7/index.html'>x</a>"])
    assert a.leer_portada(html, date(2026, 11, 27)) == [{"id": "7", "url": f"{BASE}/7/index.html", "fecha": None}]


def test_portada_real_del_27_11():
    """El fragmento real de la portada (27/11/2026), con una entrada .php y jornadas ya pasadas."""
    html = ("<h2>Result. en Directo</h2><div class='compt_circu_principal'><ul>"
            + "".join(f"<li>{enlace(i, f)}</li>" for i, f in (("14035", "21.11"), ("14036", "22.11"),
                                                             ("14037", "28.11"), ("14038", "29.11")))
            + f"<li>{enlace('14069', '28.11', 'index.php')}</li></ul></div>")
    jornadas = a.leer_portada(html, date(2026, 11, 27))
    assert [(j["id"], j["fecha"]) for j in jornadas] == [
        ("14035", "21/11/2026"), ("14036", "22/11/2026"), ("14037", "28/11/2026"), ("14038", "29/11/2026")]


# --- 1.2 seguimiento -----------------------------------------------------------------------------------

def test_jornada_pasada_en_la_lista_no_se_sigue():
    assert not a.en_seguimiento(d("21/11/2026"), date(2026, 11, 27))


def test_resultados_del_dia_anterior_se_siguen():
    assert a.en_seguimiento(d("28/11/2026"), date(2026, 11, 29))
    assert not a.en_seguimiento(d("27/11/2026"), date(2026, 11, 29))


def test_jornada_futura_y_sin_fecha_se_siguen():
    assert a.en_seguimiento(d("05/12/2026"), date(2026, 11, 27))
    assert a.en_seguimiento(None, date(2026, 11, 27))


# --- 1.2 horario -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("momento,dentro", [
    (madrid(2026, 11, 26, 8, 0), True),       # jueves 08:00
    (madrid(2026, 11, 26, 7, 59), False),
    (madrid(2026, 11, 29, 22, 0), True),      # domingo 22:00
    (madrid(2026, 11, 29, 22, 59), True),     # la de las 22 que empieza tarde
    (madrid(2026, 11, 29, 23, 0), False),
    (madrid(2026, 11, 28, 2, 0), False),      # pasada atrasada de madrugada
    (madrid(2026, 11, 24, 12, 0), False),     # martes
    (madrid(2026, 11, 30, 12, 0), False),     # lunes
    (madrid(2026, 11, 25, 12, 0), False),     # miércoles
])
def test_horario_de_las_pasadas(momento, dentro):
    assert a.en_horario(momento) is dentro


@pytest.mark.parametrize("utc,dentro", [
    # 25/10/2026 (domingo): fin del horario de verano, Madrid pasa a UTC+1
    (datetime(2026, 10, 25, 7, 30, tzinfo=UTC), True),    # 08:30 en Madrid
    (datetime(2026, 10, 25, 6, 30, tzinfo=UTC), False),   # 07:30 (en verano habrían sido las 08:30)
    (datetime(2026, 10, 25, 21, 59, tzinfo=UTC), True),   # 22:59
    (datetime(2026, 10, 25, 22, 0, tzinfo=UTC), False),   # 23:00
    # 29/03/2026 (domingo): empieza el horario de verano, Madrid pasa a UTC+2
    (datetime(2026, 3, 29, 6, 0, tzinfo=UTC), True),      # 08:00
    (datetime(2026, 3, 29, 5, 59, tzinfo=UTC), False),    # 07:59
    (datetime(2026, 3, 29, 20, 59, tzinfo=UTC), True),    # 22:59
    (datetime(2026, 3, 29, 21, 0, tzinfo=UTC), False),    # 23:00
])
def test_horario_con_cambio_de_hora(utc, dentro):
    assert a.en_horario(utc) is dentro


def test_lista_publicada_entre_semana_se_lee_el_jueves_a_las_ocho():
    jueves = madrid(2026, 12, 3, 8, 0)
    assert a.en_horario(jueves)
    assert a.toca_leer(d("05/12/2026"), False, None, jueves)


# --- 1.2 frecuencia -----------------------------------------------------------------------------------

def test_jornada_de_manana_se_lee_en_cada_pasada():
    viernes = madrid(2026, 11, 27, 15, 0)
    assert a.toca_leer(d("28/11/2026"), False, viernes - timedelta(hours=1), viernes)


def test_jornadas_sin_finalizar_de_ayer_y_hoy_se_leen_en_cada_pasada():
    domingo = madrid(2026, 11, 29, 15, 0)
    hace_una_hora = domingo - timedelta(hours=1)
    assert a.toca_leer(d("28/11/2026"), False, hace_una_hora, domingo)
    assert a.toca_leer(d("29/11/2026"), False, hace_una_hora, domingo)


def test_jornada_lejana_leida_hace_una_hora_no_se_lee():
    jueves = madrid(2026, 11, 26, 9, 0)
    assert not a.toca_leer(d("29/11/2026"), False, jueves - timedelta(hours=1), jueves)


def test_jornada_finalizada_de_ayer_se_lee_unas_tres_veces_al_dia():
    domingo = madrid(2026, 11, 29, 9, 0)
    assert not a.toca_leer(d("28/11/2026"), True, domingo - timedelta(hours=1), domingo)
    assert a.toca_leer(d("28/11/2026"), True, domingo - timedelta(hours=6), domingo)


def test_jornada_recien_publicada_se_lee_en_esa_pasada():
    assert a.toca_leer(d("29/11/2026"), False, None, madrid(2026, 11, 26, 9, 0))


def test_jornada_retenida_se_lee_en_cada_pasada():
    jueves = madrid(2026, 11, 26, 9, 0)
    assert a.toca_leer(d("29/11/2026"), False, jueves - timedelta(hours=1), jueves, retenida=True)


def test_sin_programar_se_leen_todas():
    jueves = madrid(2026, 11, 26, 9, 0)
    assert a.toca_leer(d("29/11/2026"), True, jueves - timedelta(minutes=5), jueves, programado=False)


def test_las_lejanas_se_leen_en_las_pasadas_de_las_8_14_y_20():
    """Leyendo cada hora de 08:00 a 22:00, una jornada lejana se lee a las 08, a las 14 y a las 20."""
    ultima, leidas = None, []
    for hora in range(8, 23):
        ahora = madrid(2026, 11, 26, hora, 0)
        if a.toca_leer(d("29/11/2026"), False, ultima, ahora):
            leidas.append(hora)
            ultima = ahora
    assert leidas == [8, 14, 20]


def test_frecuencia_con_cambio_de_hora():
    # sábado 24/10 20:00 (verano, 18:00 UTC) -> domingo 25/10 08:00 (invierno, 07:00 UTC): 13 h después
    ultima = datetime(2026, 10, 24, 18, 0, tzinfo=UTC)
    assert a.toca_leer(d("30/10/2026"), False, ultima, datetime(2026, 10, 25, 7, 0, tzinfo=UTC))
    # 5 h 29 min reales aunque el reloj de pared haya avanzado 4 h 29 min
    assert not a.toca_leer(d("30/10/2026"), False, ultima, ultima + timedelta(hours=5, minutes=29))


# --- 1.3 horizonte ----------------------------------------------------------------------------------------

def test_dos_fines_de_semana_en_la_lista():
    hoy = date(2026, 11, 27)
    leidas = {"14037": d("28/11/2026"), "14050": d("05/12/2026")}
    assert a.aplazadas(leidas, {}, hoy) == {"14050"}


def test_la_anterior_deja_el_seguimiento():
    hoy = date(2026, 12, 3)
    guardadas = {"14037": d("28/11/2026"), "14038": d("29/11/2026")}
    assert a.aplazadas({"14050": d("05/12/2026")}, guardadas, hoy) == set()


def test_una_guardada_en_seguimiento_aplaza_la_lejana():
    hoy = date(2026, 11, 29)
    assert a.aplazadas({"14050": d("05/12/2026")}, {"14037": d("28/11/2026")}, hoy) == {"14050"}
    assert a.aplazadas({"14050": d("04/12/2026")}, {"14037": d("28/11/2026")}, hoy) == set()  # 6 días


def test_jornada_sin_atletas_del_club_no_aplaza():
    # la del 28/11 no tiene datos: no está ni entre las guardadas ni entre las candidatas
    assert a.aplazadas({"14050": d("05/12/2026")}, {}, date(2026, 11, 27)) == set()


def test_ninguna_jornada_en_seguimiento_se_puede_retirar():
    """Lo que se publica con el horizonte nunca retira (retención: fecha <= publicada - 7) una seguida."""
    from fam.salida import DIAS_RETENCION
    hoy = date(2026, 11, 27)
    leidas = {"a": d("28/11/2026"), "b": d("29/11/2026"), "c": d("04/12/2026"), "e": d("05/12/2026")}
    publicadas = {i: f for i, f in leidas.items() if i not in a.aplazadas(leidas, {}, hoy)}
    mas_reciente = max(publicadas.values())
    assert all(f > mas_reciente - timedelta(days=DIAS_RETENCION) for f in publicadas.values())
    assert set(publicadas) == {"a", "b", "c"}


def test_dos_pasadas_seguidas_no_retiran_ni_reponen():
    """Segunda pasada con lo publicado en la primera ya guardado: mismo resultado, sin retirar nada."""
    from fam.salida import DIAS_RETENCION
    hoy = date(2026, 11, 27)
    leidas = {"a": d("28/11/2026"), "e": d("05/12/2026")}
    guardadas = {}
    for _ in range(2):
        aplaz = a.aplazadas(leidas, guardadas, hoy)
        publicadas = {i: f for i, f in leidas.items() if i not in aplaz}
        limite = max(publicadas.values()) - timedelta(days=DIAS_RETENCION)
        retiradas = {i for i, f in {**guardadas, **publicadas}.items() if f <= limite}
        assert aplaz == {"e"} and retiradas == set()
        guardadas.update(publicadas)


def test_una_lejana_publicada_a_mano_deja_de_refrescarse_y_se_recupera_la_pendiente():
    # a mano se publicó la del 05/12, que retiró la del 28/11; la pasada vuelve a leer la del 28/11
    hoy = date(2026, 11, 27)
    assert a.aplazadas({"a": d("28/11/2026"), "e": d("05/12/2026")}, {"e": d("05/12/2026")}, hoy) == {"e"}


def test_jornadas_pasadas_guardadas_no_cuentan_para_el_horizonte():
    hoy = date(2026, 12, 3)
    assert a.aplazadas({"e": d("05/12/2026")}, {"z": d("21/11/2026")}, hoy) == set()


# --- 1.4 lecturas dudosas -------------------------------------------------------------------------------

def jornada(horarios="ok", omitidas=()):
    return {"horarios": {"estado": horarios}, "omitidas": [{"evento": e, "motivo": m} for e, m in omitidas]}


def publicados(estado):
    return {"ok": "ok", "error": "error", "no_publicado": "error"}.get(estado)


def dudosa(j, guardado):
    return a.motivos_dudosa(j, guardado, publicados(j["horarios"]["estado"]))


GUARDADO_OK = {"horarios": "ok", "pruebas": [{"evento": "event1"}, {"evento": "event2"}]}


@pytest.mark.parametrize("estado", ["error", "no_publicado"])
def test_horarios_en_error_o_desaparecidos_cuando_estaban_bien(estado):
    assert dudosa(jornada(estado), GUARDADO_OK)


def test_horarios_ya_en_error_o_sin_pdf_no_son_dudosos():
    assert not dudosa(jornada("error"), {**GUARDADO_OK, "horarios": "error"})
    assert not dudosa(jornada("no_publicado"), {**GUARDADO_OK, "horarios": "error"})


def test_jornada_sin_guardar_con_el_pdf_en_error():
    assert dudosa(jornada("error"), None)
    assert not dudosa(jornada("no_publicado"), None)   # la FAM aún no lo ha enlazado: lo normal
    assert not dudosa(jornada("ok"), None)


def test_prueba_publicada_que_aparece_entre_las_omitidas():
    assert dudosa(jornada(omitidas=[("event2", "HTTPError: 500")]), GUARDADO_OK)
    assert not dudosa(jornada(omitidas=[("event9", "HTTPError: 500")]), GUARDADO_OK)


def test_jornada_nueva_con_omitidas_por_errores():
    assert dudosa(jornada(omitidas=[("event2", "HTTPError: 500")]), None)


def test_prueba_sin_atletas_todavia_no_es_un_error():
    sin_atletas = "EstructuraDesconocida: La prueba aún no tiene atletas publicados"
    assert not dudosa(jornada(omitidas=[("event2", sin_atletas)]), None)


def test_retencion_de_una_sola_pasada():
    retener, n = a.decidir_retencion(True, 0)
    assert (retener, n) == (True, 1)
    assert a.decidir_retencion(False, n) == (False, 0)     # la pasada siguiente lee bien: se publica


def test_retencion_publica_a_la_tercera():
    n, decisiones = 0, []
    for _ in range(4):
        retener, n = a.decidir_retencion(True, n)
        decisiones.append(retener)
    assert decisiones == [True, True, False, True]          # tras publicar, el contador vuelve a empezar


# --- fallos ---------------------------------------------------------------------------------------------

def test_fallo_inmediato_se_comunica_una_vez_mientras_persiste():
    fallos, enviar = a.registrar_fallos({}, {"publicacion": "push rechazado"}, set(), inmediatos=("publicacion",))
    assert enviar == [("publicacion", "push rechazado")]
    fallos, enviar = a.registrar_fallos(fallos, {"publicacion": "push rechazado"}, set(), inmediatos=("publicacion",))
    assert enviar == []
    fallos, enviar = a.registrar_fallos(fallos, {}, {"publicacion"})
    assert fallos == {}
    _, enviar = a.registrar_fallos(fallos, {"publicacion": "otra vez"}, set(), inmediatos=("publicacion",))
    assert enviar == [("publicacion", "otra vez")]


def test_fallo_de_lectura_se_comunica_a_la_tercera_pasada():
    fallos, enviados = {}, []
    for _ in range(4):
        fallos, enviar = a.registrar_fallos(fallos, {"jornada:14037": "403"}, set())
        enviados.append(bool(enviar))
    assert enviados == [False, False, True, False]


def test_un_fallo_no_observado_en_la_pasada_se_conserva():
    fallos, _ = a.registrar_fallos({}, {"jornada:1": "x"}, set())
    fallos, _ = a.registrar_fallos(fallos, {}, set())
    assert fallos == {"jornada:1": {"n": 1, "comunicado": False}}


# --- eventos con formato especial ---------------------------------------------------------------------

def test_portada_lee_los_eventos_especiales_con_nombre_lugar_y_fecha():
    html = portada([enlace("14037"),
                    "28.11 - <a href='images/stories/ficheros/eventos/resultadosDirecto/14069/index.php'>"
                    "I Cross Ciudad de Alcorcón</a> - Alcorcón",
                    enlace("14069", pagina="otra.php"),                       # repetido
                    "28.11 - <a href='/images/cartel.jpg'>Cartel</a>",        # no es la carpeta de un evento
                    enlace("14037", pagina="index.php")])                     # tiene índice normal: es jornada
    assert a.leer_especiales(html, date(2026, 11, 27)) == [{
        "id": "14069", "url": f"{BASE}/14069/index.php", "fecha": "28/11/2026",
        "nombre": "I Cross Ciudad de Alcorcón", "lugar": "Alcorcón"}]
    assert [j["id"] for j in a.leer_portada(html, date(2026, 11, 27))] == ["14037"]


def test_portada_sin_seccion_tampoco_tiene_especiales():
    with pytest.raises(a.PortadaNoReconocida):
        a.leer_especiales("<h2>Otra</h2><ul></ul>", date(2026, 11, 27))
