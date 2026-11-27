"""Avisos a la cuenta de pruebas: el correo real, desviado solo a «pruebas» de correo.json."""

import json

import pytest

from fam import __main__ as cli
from fam import avisos, correo, pasada
from fam.avisos import leer_registro
from conftest import URL_14036
from test_avisos import (  # noqa: F401 (fixtures)
    CONFIG, SOPORTE, URL_PDF, Enviador, Salida, cli_env, con_error, j14036, raiz,
)

PRUEBAS = ["pruebas@ejemplo.es"]
REALES = ("sprint@ejemplo.es", "otro@ejemplo.es", "valdemoro@ejemplo.es", "oculta@ejemplo.es",
          *SOPORTE)


@pytest.fixture
def raiz_pruebas(raiz):
    (raiz / "correo.json").write_text(json.dumps({**CONFIG, "soporte": SOPORTE, "pruebas": PRUEBAS}),
                                      encoding="utf-8")
    return raiz


def _destinatarios(mensaje):
    return f"{mensaje['To']} {mensaje['Cc'] or ''} {mensaje['Bcc'] or ''}"


def _solo_a_pruebas(mensajes):
    for m in mensajes:
        assert m["To"] == ", ".join(PRUEBAS) and m["Bcc"] is None and m["Cc"] is None
        assert not any(r in _destinatarios(m) for r in REALES)
        assert m["Subject"].startswith("[PRUEBA · ")


# --- 1.1 correo.a_pruebas -------------------------------------------------------------------------------

def test_a_pruebas_cambia_solo_los_destinatarios_y_el_asunto():
    config = {**CONFIG, "pruebas": PRUEBAS}
    m = correo.construir_mensaje_texto(config, ["a@x.es", "Club B <b@x.es>"], "Asunto", "Cuerpo",
                                       ocultos=["c@x.es"])
    correo.a_pruebas(config, m, "Club B")
    assert m["To"] == "pruebas@ejemplo.es" and m["Bcc"] is None
    assert m["Subject"] == "[PRUEBA · Club B · 3 direcciones] Asunto"
    assert m.get_content() == "Cuerpo\n"


def test_a_pruebas_no_cuenta_el_remitente_que_figura_sin_destinatarios_visibles():
    config = {**CONFIG, "pruebas": PRUEBAS}
    m = correo.construir_mensaje_texto(config, [], "Asunto", "Cuerpo", ocultos=["c@x.es"])
    assert m["To"] == CONFIG["remitente"]
    correo.a_pruebas(config, m, "Club C")
    assert m["Subject"] == "[PRUEBA · Club C · 1 dirección] Asunto"


def test_a_pruebas_sin_cuenta_de_pruebas_no_desvia():
    m = correo.construir_mensaje_texto(CONFIG, ["a@x.es"], "Asunto", "Cuerpo")
    with pytest.raises(correo.CorreoNoConfigurado, match="pruebas"):
        correo.a_pruebas(CONFIG, m, "Club")


@pytest.mark.parametrize("pruebas", ["pruebas@x.es", [""], [1], {}])
def test_pruebas_mal_formado(tmp_path, pruebas):
    (tmp_path / "correo.json").write_text(json.dumps({**CONFIG, "pruebas": pruebas}), encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado, match="«pruebas»"):
        correo.cargar_config(tmp_path / "correo.json")


# --- 1.2 los cuatro envíos ------------------------------------------------------------------------------

def test_aviso_de_jornada_a_pruebas_con_registro_aparte(raiz_pruebas, j14036):
    enviar, salida = Enviador(), Salida()
    res = avisos.avisar_clubes(j14036, raiz_pruebas, enviar=enviar, mostrar=salida, avisar=salida, pruebas=True)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    _solo_a_pruebas(enviar.mensajes)
    sprint, valdemoro = enviar.mensajes
    assert sprint["Subject"].startswith("[PRUEBA · A.D. Sprint · 2 direcciones] ")
    assert valdemoro["Subject"].startswith("[PRUEBA · A.A. Valdemoro · 1 dirección] ")
    assert any(p.get_content_type() == "application/pdf" for p in sprint.iter_attachments())
    assert not (raiz_pruebas / ".avisos" / "enviados.json").exists()
    assert len(leer_registro(raiz_pruebas / ".avisos" / "enviados-pruebas.json")) == 2
    texto = "\n".join(salida.mostrado)
    assert "cuenta de pruebas" in texto and "pruebas@ejemplo.es" not in texto

    # repetir la prueba no reenvía; borrando su registro, sí
    avisos.avisar_clubes(j14036, raiz_pruebas, enviar=enviar, mostrar=salida, avisar=salida, pruebas=True)
    assert len(enviar.mensajes) == 2
    (raiz_pruebas / ".avisos" / "enviados-pruebas.json").unlink()
    avisos.avisar_clubes(j14036, raiz_pruebas, enviar=enviar, mostrar=salida, avisar=salida, pruebas=True)
    assert len(enviar.mensajes) == 4

    # y la publicación real sigue enviando a los clubes
    reales = Enviador()
    res = avisos.avisar_clubes(j14036, raiz_pruebas, enviar=reales, mostrar=salida, avisar=salida)
    assert res["enviados"] == ["A.D. Sprint", "A.A. Valdemoro"]
    assert reales.mensajes[0]["To"] == "sprint@ejemplo.es, otro@ejemplo.es"


def test_sin_cuenta_de_pruebas_no_se_envia_nada(raiz, j14036):
    enviar, salida = Enviador(), Salida()
    res = avisos.avisar_clubes(j14036, raiz, enviar=enviar, mostrar=salida, avisar=salida, pruebas=True)
    assert enviar.mensajes == [] and res["fallidos"] == ["A.D. Sprint", "A.A. Valdemoro"]
    assert any("falta «pruebas»" in x for x in salida.mostrado)
    assert not (raiz / ".avisos").exists()


def test_evento_especial_a_pruebas_sin_copia_oculta(raiz_pruebas):
    (raiz_pruebas / "avisos.json").write_text(json.dumps([
        {"nombres": ["Club Oculto"], "cco": ["oculta@ejemplo.es"]}]), encoding="utf-8")
    evento = {"id": "14069", "nombre": "I Cross", "lugar": "Alcorcón", "fecha": "28/11/2026",
              "url": "https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14069/index.php"}
    enviar, salida = Enviador(), Salida()
    res = avisos.avisar_especial(evento, raiz_pruebas, enviar=enviar, mostrar=salida, avisar=salida, pruebas=True)
    assert res["enviados"] == ["Club Oculto"]
    _solo_a_pruebas(enviar.mensajes)
    assert enviar.mensajes[0]["Subject"].startswith("[PRUEBA · Club Oculto · 1 dirección] I Cross")
    assert "14069|club oculto|especial" in leer_registro(raiz_pruebas / ".avisos" / "enviados-pruebas.json")
    assert not (raiz_pruebas / ".avisos" / "enviados.json").exists()


def test_aviso_tecnico_de_horarios_a_pruebas(raiz_pruebas, j14036):
    enviar, salida = Enviador(), Salida()
    assert avisos.avisar_soporte(con_error(j14036), raiz_pruebas, enviar=enviar, mostrar=salida,
                                 avisar=salida, pruebas=True) == "enviado"
    _solo_a_pruebas(enviar.mensajes)
    assert enviar.mensajes[0]["Subject"].startswith("[PRUEBA · servicio técnico · 2 direcciones] ")
    assert URL_PDF in enviar.mensajes[0].get_content()
    assert not (raiz_pruebas / ".avisos" / "enviados.json").exists()


def test_aviso_de_fallo_a_pruebas_no_cuenta_como_comunicado(raiz_pruebas, capsys):
    enviar = Enviador()
    pasada.informar_fallo(raiz_pruebas, "actualizacion", "git fetch: error", enviar=enviar, pruebas=True)
    _solo_a_pruebas(enviar.mensajes)
    estado = pasada.cargar_estado(raiz_pruebas)
    assert estado["fallos"] == {} and estado["fallos_pruebas"]["actualizacion"]["comunicado"] is True
    # en producción el mismo fallo se comunica al servicio técnico
    reales = Enviador()
    pasada.informar_fallo(raiz_pruebas, "actualizacion", "git fetch: error", enviar=reales)
    assert reales.mensajes[0]["To"] == ", ".join(SOPORTE)
    for valor in ("secreta", "u@ejemplo.es", "pruebas@ejemplo.es"):
        assert valor not in capsys.readouterr().out


# --- 2.1 la opción ---------------------------------------------------------------------------------------

def test_cli_avisos_a_pruebas_sin_publicar(cli_env, monkeypatch, capsys):
    raiz_, enviar = cli_env
    (raiz_ / "correo.json").write_text(json.dumps({**CONFIG, "pruebas": PRUEBAS}), encoding="utf-8")
    monkeypatch.setattr(cli, "publicar", lambda *a, **k: pytest.fail("no debe publicar"))
    assert cli.main([URL_14036, "--raiz", str(raiz_), "--avisos-a-pruebas"]) == 0
    assert len(enviar.mensajes) == 2
    _solo_a_pruebas(enviar.mensajes)
    assert "2 enviados a la cuenta de pruebas" in capsys.readouterr().out


@pytest.mark.parametrize("otra", ["--simular-avisos", "--sin-avisos"])
def test_cli_avisos_a_pruebas_es_excluyente(otra):
    with pytest.raises(SystemExit):
        cli.main([URL_14036, "--avisos-a-pruebas", otra])
