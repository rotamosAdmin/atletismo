"""Ningún valor de correo.json (en particular la contraseña) llega a la salida, a un error ni a un correo.

Se usan valores centinela: si alguno aparece en lo capturado, el test falla sin mostrar valores reales.
"""

import json
import smtplib
from pathlib import Path

import pytest

from fam import __main__ as cli
from fam import avisos, correo
from fam.avisos import Suscripcion, contenido_aviso, cuerpo_html, cuerpo_texto
from fam.lector import extraer_jornada
from conftest import URL_14036, ObtenerFixtures

RAIZ = Path(__file__).resolve().parent.parent

CENTINELAS = {
    "servidor": "servidor-centinela.ejemplo.es",
    "puerto": 587,
    "usuario": "usuario-centinela@ejemplo.es",
    "contrasena": "CENTINELA-123",
    "remitente": "Remitente Centinela <remitente-centinela@ejemplo.es>",
    "soporte": ["soporte-centinela@ejemplo.es"],
}
VALORES = ["servidor-centinela", "usuario-centinela", "CENTINELA-123", "Remitente Centinela",
           "remitente-centinela", "soporte-centinela"]
SPRINT = Suscripcion(["A.D. Sprint"], ["sprint@ejemplo.es"])


class Salida:
    def __init__(self):
        self.lineas = []

    def __call__(self, texto):
        self.lineas.append(texto)


def sin_valores(*textos):
    """Falla, sin mostrar nada, si algún texto contiene un valor centinela de correo.json."""
    todo = "\n".join(str(t) for t in textos)
    if any(v in todo for v in VALORES):
        pytest.fail("un valor de correo.json ha llegado a la salida")


@pytest.fixture
def jornada():
    return extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / "correo.json").write_text(json.dumps(CENTINELAS), encoding="utf-8")
    (tmp_path / "avisos.json").write_text(json.dumps([{"nombres": ["A.D. Sprint"], "emails": ["sprint@ejemplo.es"]}]),
                                          encoding="utf-8")
    (tmp_path / "club.json").write_text('{"nombres": ["Atletismo Moralzarzal"]}', encoding="utf-8")
    return tmp_path


class ServidorQueRechaza:
    """SMTP falso: rechaza el login y, para probar el filtro, repite las credenciales en su mensaje."""

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, usuario, contrasena):
        raise smtplib.SMTPAuthenticationError(535, f"rechazado para {usuario} con {contrasena}".encode())

    def send_message(self, mensaje):
        pass


def enviar_rechazado(config, mensaje):
    correo.enviar(config, mensaje, fabrica_smtp=ServidorQueRechaza)


# --- los mensajes de error de la configuración nombran campos, nunca valores -------------------------------

def test_configuracion_incompleta(tmp_path):
    datos = {k: v for k, v in CENTINELAS.items() if k != "contrasena"}
    (tmp_path / "correo.json").write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado) as e:
        correo.cargar_config(tmp_path / "correo.json")
    assert "contrasena" in str(e.value)  # el nombre del campo sí
    sin_valores(e.value)


def test_json_invalido_con_valores_dentro(tmp_path):
    (tmp_path / "correo.json").write_text(
        '{"usuario": "usuario-centinela@ejemplo.es" "contrasena": "CENTINELA-123"}', encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado) as e:
        correo.cargar_config(tmp_path / "correo.json")
    assert "JSON" in str(e.value)
    sin_valores(e.value)


@pytest.mark.parametrize("soporte", ["soporte-centinela@ejemplo.es", ["", "soporte-centinela@ejemplo.es"],
                                     {"a": "soporte-centinela@ejemplo.es"}])
def test_soporte_mal_formado_no_repite_su_valor(tmp_path, soporte):
    (tmp_path / "correo.json").write_text(json.dumps({**CENTINELAS, "soporte": soporte}), encoding="utf-8")
    with pytest.raises(correo.CorreoNoConfigurado) as e:
        correo.cargar_config(tmp_path / "correo.json")
    assert "soporte" in str(e.value)
    sin_valores(e.value)


def test_falta_el_fichero(tmp_path):
    with pytest.raises(correo.CorreoNoConfigurado) as e:
        correo.cargar_config(tmp_path / "correo.json")
    sin_valores(e.value)


# --- el filtro de secretos ------------------------------------------------------------------------------

def test_sin_secretos_sustituye_contrasena_y_usuario():
    texto = correo.sin_secretos("fallo para usuario-centinela@ejemplo.es con CENTINELA-123", CENTINELAS)
    assert texto == "fallo para *** con ***"
    assert correo.sin_secretos("sin nada", None) == "sin nada"
    assert correo.sin_secretos("sin nada", {"contrasena": ""}) == "sin nada"


# --- los caminos de ejecución ---------------------------------------------------------------------------

@pytest.mark.parametrize("simular", [False, True])
def test_todo_en_copia_oculta_no_muestra_el_remitente(raiz, jornada, capsys, simular):
    (raiz / "avisos.json").write_text(json.dumps([{"nombres": ["A.D. Sprint"], "cco": ["sprint@ejemplo.es"]}]),
                                      encoding="utf-8")
    enviados = []
    salida, avisos_ = Salida(), Salida()
    avisos.avisar_clubes(jornada, raiz, simular=simular, enviar=lambda c, m: enviados.append(m),
                         mostrar=salida, avisar=avisos_)
    assert len(enviados) == (0 if simular else 1)
    assert any("sprint@ejemplo.es (copia oculta)" in linea for linea in salida.lineas)
    capturado = capsys.readouterr()
    sin_valores(salida.lineas, avisos_.lineas, capturado.out, capturado.err)


def test_rechazo_de_todos_los_destinatarios_no_muestra_el_remitente(raiz, jornada, capsys):
    """Con todo en copia oculta el remitente es destinatario y puede aparecer entre los rechazados."""
    (raiz / "avisos.json").write_text(json.dumps([{"nombres": ["A.D. Sprint"], "cco": ["sprint@ejemplo.es"]}]),
                                      encoding="utf-8")

    def rechazar(config, mensaje):
        raise smtplib.SMTPRecipientsRefused({d: (550, b"no") for d in
                                             ("remitente-centinela@ejemplo.es", "sprint@ejemplo.es")})
    salida, avisos_ = Salida(), Salida()
    res = avisos.avisar_clubes(jornada, raiz, enviar=rechazar, mostrar=salida, avisar=avisos_)
    assert res["fallidos"] == ["A.D. Sprint"] and any("***" in a for a in avisos_.lineas)
    capturado = capsys.readouterr()
    sin_valores(salida.lineas, avisos_.lineas, capturado.out, capturado.err)


def test_autenticacion_rechazada_en_el_aviso_a_un_club(raiz, jornada, capsys):
    salida, avisos_ = Salida(), Salida()
    res = avisos.avisar_clubes(jornada, raiz, enviar=enviar_rechazado, mostrar=salida, avisar=avisos_)
    assert res["fallidos"] == ["A.D. Sprint"]
    assert any("SMTPAuthenticationError" in a for a in avisos_.lineas)  # se informa del fallo...
    assert any("***" in a for a in avisos_.lineas)                      # ...con las credenciales ocultas
    capturado = capsys.readouterr()
    sin_valores(salida.lineas, avisos_.lineas, capturado.out, capturado.err)


def test_autenticacion_rechazada_en_el_aviso_tecnico(raiz, jornada, capsys):
    jornada["horarios"] = {"estado": "error", "tipo": "descarga", "url": "https://atletismomadrid.com/x.pdf",
                           "mensaje": "OSError: 404"}
    salida, avisos_ = Salida(), Salida()
    res = avisos.avisar_soporte(jornada, raiz, enviar=enviar_rechazado, mostrar=salida, avisar=avisos_)
    assert res == "fallido" and any("***" in a for a in avisos_.lineas)
    capturado = capsys.readouterr()
    sin_valores(salida.lineas, avisos_.lineas, capturado.out, capturado.err)


def test_envio_normal_y_simulacion_no_muestran_valores(raiz, jornada):
    jornada["horarios"] = {"estado": "error", "tipo": "descarga", "url": "https://atletismomadrid.com/x.pdf",
                           "mensaje": "OSError: 404"}
    enviados = []
    salida, avisos_ = Salida(), Salida()
    avisos.avisar_clubes(jornada, raiz, enviar=lambda c, m: enviados.append(m), mostrar=salida, avisar=avisos_)
    avisos.avisar_soporte(jornada, raiz, enviar=lambda c, m: enviados.append(m), mostrar=salida, avisar=avisos_)
    assert len(enviados) == 2
    sin_valores(salida.lineas, avisos_.lineas)
    salida2, avisos2 = Salida(), Salida()
    raiz2 = raiz / "otra"
    raiz2.mkdir()
    for f in ("correo.json", "avisos.json"):
        (raiz2 / f).write_text((raiz / f).read_text(encoding="utf-8"), encoding="utf-8")
    avisos.avisar_clubes(jornada, raiz2, simular=True, mostrar=salida2, avisar=avisos2)
    avisos.avisar_soporte(jornada, raiz2, simular=True, mostrar=salida2, avisar=avisos2)
    assert salida2.lineas  # algo se ha mostrado
    sin_valores(salida2.lineas, avisos2.lineas)


def test_los_correos_a_los_clubes_no_llevan_la_configuracion(jornada):
    c = contenido_aviso(jornada, SPRINT)
    sin_valores(json.dumps(c), cuerpo_texto(c), cuerpo_html(c))


def test_salida_de_python_m_fam_completa(raiz, jornada, monkeypatch, capsys):
    jornada["horarios"] = {"estado": "error", "tipo": "descarga", "url": "https://atletismomadrid.com/x.pdf",
                           "mensaje": "OSError: 404"}
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: jornada)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "x.html")
    monkeypatch.setattr(cli, "publicar", lambda r, m, f=None: 0)
    monkeypatch.setattr(correo, "enviar", enviar_rechazado)
    for opciones in ((), ("--publicar",), ("--publicar", "--simular-avisos"), ("--publicar", "--sin-avisos")):
        assert cli.main([URL_14036, "--raiz", str(raiz), *opciones]) == 0
    capturado = capsys.readouterr()
    sin_valores(capturado.out, capturado.err)


# --- el fichero de ejemplo ------------------------------------------------------------------------------

def test_el_ejemplo_solo_tiene_valores_ficticios():
    ejemplo = json.loads((RAIZ / "correo.ejemplo.json").read_text(encoding="utf-8-sig"))
    assert "contraseña" in ejemplo["contrasena"]  # texto explicativo, no una contraseña
    assert all(d.endswith("@ejemplo.es") for d in ejemplo["soporte"])
    real = RAIZ / "correo.json"
    if real.exists():
        datos = json.loads(real.read_text(encoding="utf-8-sig"))
        # El servidor (p. ej. smtp.gmail.com) es público y puede repetirse; lo personal, no.
        repetidos = [c for c in ("usuario", "contrasena", "remitente") if ejemplo.get(c) == datos.get(c)]
        repetidos += [d for d in ejemplo["soporte"] if d in (datos.get("soporte") or [])]
        if repetidos:  # sin mostrar los valores
            pytest.fail("correo.ejemplo.json repite valores personales del correo.json real")
