"""Aviso por correo a los clubes suscritos: configuración, selección, contenido y orquestación.

El contenido del aviso de un club (``contenido_aviso``) es la única fuente del PDF, del cuerpo del
correo y del resumen que evita los reenvíos, de modo que los tres no pueden contradecirse.
"""

import hashlib
import html
import json
import re
import unicodedata
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from zoneinfo import ZoneInfo

from . import correo
from .club import Club
from .salida import (
    DOCUMENTO_NO_RECONOCIDO, PDF_NO_ACCESIBLE, PDF_NO_RECONOCIDO, error_horarios_publicado, estado_jornada,
    horario_publico, horarios_publicados,
)
from .texto import normalizar_club

ESTADO_AVISABLE = "Lista de salida"
RUTA_REGISTRO = Path(".avisos") / "enviados.json"
RUTA_REGISTRO_PRUEBAS = Path(".avisos") / "enviados-pruebas.json"  # los avisos enviados a la cuenta de pruebas
DESTINO_PRUEBAS = "cuenta de pruebas"


class AvisosNoValidos(ValueError):
    pass


def _direccion(texto):
    """La dirección sin nombre ni mayúsculas, para reconocer repetidas («Ana <A@x.es>» es «a@x.es»)."""
    return (parseaddr(texto)[1] or texto).casefold()


class Suscripcion:
    """Un club que quiere recibir el aviso: sus nombres en la FAM y sus direcciones.

    ``emails`` son las visibles y ``cco`` las de copia oculta; una que esté en las dos es oculta.
    """

    def __init__(self, nombres, emails, cco=()):
        self.nombres = nombres
        self.cco = list(cco)
        ocultas = {_direccion(d) for d in self.cco}
        self.emails = [d for d in emails if _direccion(d) not in ocultas]
        self._normalizados = {normalizar_club(n) for n in nombres}

    @property
    def clave(self):
        return normalizar_club(self.nombres[0])

    def es_del_club(self, club):
        return normalizar_club(club) in self._normalizados


# --- 2.1 configuración -------------------------------------------------------------------------

def _es_lista_de_textos(valor):
    return isinstance(valor, list) and all(isinstance(v, str) and v.strip() for v in valor)


def _lista_de_textos(entrada, campo, posicion):
    valor = entrada.get(campo)
    if not valor or not _es_lista_de_textos(valor):
        raise AvisosNoValidos(
            f"avisos.json: el club nº {posicion} necesita '{campo}' como lista de textos no vacíos")
    return [v.strip() for v in valor]


def _direcciones_del_club(entrada, posicion):
    """(visibles, ocultas). Cada campo puede faltar o estar vacío si el otro tiene alguna dirección."""
    listas = []
    for campo in ("emails", "cco"):
        valor = entrada.get(campo, [])
        if not _es_lista_de_textos(valor):
            raise AvisosNoValidos(
                f"avisos.json: el club nº {posicion} tiene '{campo}' que no es una lista de textos no vacíos")
        listas.append([v.strip() for v in valor])
    if not any(listas):
        raise AvisosNoValidos(
            f"avisos.json: el club nº {posicion} necesita alguna dirección en 'emails' o en 'cco'")
    return listas


def cargar_avisos(ruta):
    """Lee avisos.json. Un fichero ausente equivale a "sin avisos" (lista vacía)."""
    ruta = Path(ruta)
    if not ruta.exists():
        return []
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise AvisosNoValidos(f"avisos.json no es un JSON válido: {e}") from e
    if not isinstance(datos, list):
        raise AvisosNoValidos("avisos.json debe ser una lista de clubes")
    suscripciones = []
    for i, entrada in enumerate(datos, 1):
        if not isinstance(entrada, dict):
            raise AvisosNoValidos(
                f"avisos.json: el club nº {i} debe ser un objeto con 'nombres' y 'emails' o 'cco'")
        suscripciones.append(Suscripcion(_lista_de_textos(entrada, "nombres", i),
                                         *_direcciones_del_club(entrada, i)))
    return suscripciones


# --- 2.2 y 2.3 selección ------------------------------------------------------------------------

def clubes_de_la_jornada(jornada):
    return {a["club"] for p in jornada["pruebas"] for g in p["grupos"] for a in g["atletas"]}


def seleccionar(jornada, suscripciones):
    """Divide los clubes suscritos en (con atletas en la jornada, sin atletas con sus parecidos)."""
    clubes = clubes_de_la_jornada(jornada)
    con_atletas, sin_atletas = [], []
    for s in suscripciones:
        if any(s.es_del_club(c) for c in clubes):
            con_atletas.append(s)
        else:
            sin_atletas.append((s, Club(s.nombres).parecidos(clubes)))
    return con_atletas, sin_atletas


# --- 3.1 contenido ------------------------------------------------------------------------------

def _minutos(hora):
    try:
        h, m = str(hora).split(":")
        return int(h) * 60 + int(m)
    except ValueError:
        return 24 * 60  # sin hora: al final


def _clave_fecha(fecha):
    """(aaaa, mm, dd) de «dd/mm/aaaa»; sin fecha válida, al principio, como en la web."""
    try:
        d, m, a = (int(x) for x in str(fecha).split("/"))
        return (a, m, d)
    except ValueError:
        return (0, 0, 0)


def hora_destacada(entrada):
    """La hora que se destaca en cada prueba, como en la web: la del grupo del club o, si no tiene, la de la prueba."""
    return entrada.get("hora_grupo") or entrada.get("hora") or ""


def _dorsal(atleta):
    d = atleta["dorsal"]
    return (0, int(d), atleta["nombre"]) if str(d).isdigit() else (1, 0, atleta["nombre"])


def _numero_salida(atleta):
    """Calle (si es distinta de "0") u orden de salida como número; None si no hay ninguno válido."""
    calle = str(atleta.get("calle") or "")
    valor = calle if calle and calle != "0" else str(atleta.get("orden") or "")
    return int(valor) if valor.isdigit() else None


def _orden_salida(atleta):
    """Como la web: por calle u orden; los que no tienen ninguno, al final y por dorsal."""
    n = _numero_salida(atleta)
    return (0, n, *_dorsal(atleta)) if n is not None else (1, 0, *_dorsal(atleta))


def texto_posicion(atleta):
    """«Calle 5», «Orden 3» o vacío, igual que la web."""
    calle = str(atleta.get("calle") or "")
    if calle and calle != "0":
        return f"Calle {calle}"
    orden = str(atleta.get("orden") or "")
    return f"Orden {orden}" if orden else ""


def texto_mi(atleta):
    """«MI 8.86» o «Sin MI», igual que la web."""
    mi = str(atleta.get("mi") or "")
    return f"MI {mi}" if mi else "Sin MI"


# Abreviaturas como las de la web (es-ES), sin depender de la configuración regional del sistema.
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic")


def texto_hora_datos(extraido_en):
    """«Datos del 26 nov, 16:45», en hora de Madrid e igual que la web; vacío sin una hora válida."""
    try:
        momento = datetime.fromisoformat(extraido_en)
    except (TypeError, ValueError):
        return ""
    local = momento.astimezone(ZoneInfo("Europe/Madrid"))
    return f"Datos del {local.day} {MESES[local.month - 1]}, {local:%H:%M}"


MARCA_SIN_HORARIOS = "Horarios específicos no disponibles"
# Caso publicado (``horarios_error``) -> texto del aviso. Los mismos textos que AVISOS_HORARIOS en
# web/app.js (lo comprueba tests/web.test.js).
AVISOS_ERROR_HORARIOS = {
    caso: f"Error verificando horarios de cámara de llamada ({motivo}), recomendada verificación manual posterior"
    for caso, motivo in ((PDF_NO_ACCESIBLE, "PDF no accesible"),
                         (DOCUMENTO_NO_RECONOCIDO, "formato de documento no reconocido"),
                         (PDF_NO_RECONOCIDO, "formato del PDF no reconocido"))
}


def texto_error_horarios(caso):
    """Texto del aviso para el caso publicado; sin caso conocido, el de PDF no accesible."""
    return AVISOS_ERROR_HORARIOS.get(caso, AVISOS_ERROR_HORARIOS[PDF_NO_ACCESIBLE])
ETIQUETAS_HORARIO = (("calentamiento", "Calentamiento"), ("camara", "Cámara"), ("pista", "Pista"))


def horas_horario(entrada):
    """[(etiqueta, hora, destacada)] de las horas del grupo, o None si no hay horario.

    Las que tenga de Calentamiento, Cámara y Pista, y siempre Inicio al final. Un horario vacío es un
    grupo cuya única hora es el inicio.
    """
    h = entrada.get("horario")
    inicio = entrada.get("hora_grupo") or entrada.get("hora")
    if h is None or not inicio:
        return None
    return [(etq, h[clave], False) for clave, etq in ETIQUETAS_HORARIO if clave in h] + [("Inicio", inicio, True)]


def texto_horarios(entrada):
    """«Calentamiento 15:24 - Cámara 15:54 - Pista 15:59 - Inicio 16:04», con las horas que haya; vacío
    si no hay horario."""
    horas = horas_horario(entrada)
    return " - ".join(f"{etq} {hora}" for etq, hora, _ in horas) if horas else ""


def marca_horarios(contenido, entrada):
    """«Horarios específicos no disponibles» si se leyó el PDF pero este grupo no tiene horarios."""
    return MARCA_SIN_HORARIOS if contenido.get("horarios") == "ok" and entrada.get("horario") is None else ""


def aviso_error_horarios(contenido):
    """Aviso general cuando no se ha podido leer el PDF de horarios de la FAM o no hay enlace; si no, vacío."""
    return contenido.get("aviso_horarios", "")


def nota_hora_prueba(entrada):
    """«Inicio prueba general: X» solo si el grupo empieza a una hora distinta; si no, vacío."""
    hora_grupo = entrada["hora_grupo"]
    return f"Inicio prueba general: {entrada['hora']}" if hora_grupo and hora_grupo != entrada["hora"] else ""


def hora_datos_del_club(jornada, suscripcion):
    """La hora de los datos que ve ese club: la publicada (que se conserva si nada cambia) cuando todos sus
    atletas se publican; si no (otro club con alcance «club»), la de la extracción."""
    publicado = jornada.get("publicado")
    clubes = {c for c in clubes_de_la_jornada(jornada) if suscripcion.es_del_club(c)}
    if publicado and clubes <= publicado["clubes"]:
        return publicado["extraido_en"]
    return jornada.get("extraido_en")


def contenido_aviso(jornada, suscripcion):
    """Lo que ve un club en su aviso: solo sus atletas, con nombre, dorsal, categoría, MI y calle u orden.

    Se construye campo a campo (sin resultado, puesto, licencia ni nacimiento) para que no pueda
    colarse nada más.
    """
    entradas = []  # (clave de orden, entrada): la fecha solo cuenta para ordenar, no va en el contenido
    for p in jornada["pruebas"]:
        for g in p["grupos"]:
            atletas = [a for a in g["atletas"] if suscripcion.es_del_club(a["club"])]
            if not atletas:
                continue
            fecha = g.get("fecha") or p.get("fecha") or jornada.get("fecha")
            entradas.append(({
                "hora": p["hora"],
                "descripcion": p["descripcion"],
                "grupo": g["nombre"],
                "hora_grupo": g["hora"],
                # Solo con horario: sin la clave, el contenido de antes de existir los horarios no cambia de huella.
                **({"horario": horario_publico(g["horario"])} if g.get("horario") is not None else {}),
                "atletas": [{"nombre": a["nombre"], "dorsal": a["dorsal"], "categoria": a["categoria"],
                             "mi": a.get("mi", ""), "calle": a.get("calle", ""), "orden": a.get("orden", "")}
                            for a in sorted(atletas, key=_orden_salida)],
            }, _clave_fecha(fecha)))
    # Como en la web: por fecha y hora del grupo; luego por la hora de la prueba y la descripción.
    entradas.sort(key=lambda x: (x[1], _minutos(hora_destacada(x[0])), _minutos(x[0]["hora"]), x[0]["descripcion"]))
    entradas = [e for e, _ in entradas]
    horarios = horarios_publicados(jornada)
    datos = texto_hora_datos(hora_datos_del_club(jornada, suscripcion))
    return {
        "jornada": jornada["nombre"],
        "fecha": jornada["fecha"],
        "lugar": jornada["lugar"],
        "club": suscripcion.nombres[0],
        **({"datos": datos} if datos else {}),  # no cuenta en la huella (ver resumen)
        # «ok» (PDF leído) o «error» (no se ha podido leer o no hay enlace).
        **({"horarios": horarios} if horarios else {}),
        # El texto va en el contenido para que, si cambia, cambie la huella y se reenvíe.
        **({"aviso_horarios": texto_error_horarios(error_horarios_publicado(jornada))}
           if horarios == "error" else {}),
        "pruebas": entradas,
    }


# --- 4.1 resumen --------------------------------------------------------------------------------

def resumen(contenido):
    """Huella del contenido del aviso: solo cambia si cambia algo que lleva el PDF, sin contar la hora de
    los datos (por sí sola no reenvía nada)."""
    sin_hora = {k: v for k, v in contenido.items() if k != "datos"}
    texto = json.dumps(sin_hora, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# --- 4.2 registro de envíos ---------------------------------------------------------------------

def _clave_registro(id_jornada, suscripcion):
    return f"{id_jornada}|{suscripcion.clave}"


def leer_registro(ruta):
    """Registro local de envíos. Ausente, vacío o corrupto equivale a un registro vacío."""
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return datos if isinstance(datos, dict) else {}


def ruta_registro(raiz, pruebas=False):
    """Registro de envíos: el real o, con ``pruebas``, el de la cuenta de pruebas (nunca se mezclan)."""
    return Path(raiz) / (RUTA_REGISTRO_PRUEBAS if pruebas else RUTA_REGISTRO)


def cargar_config(raiz, pruebas=False):
    """correo.json; con ``pruebas`` exige la cuenta de pruebas (sin ella no se envía nada)."""
    config = correo.cargar_config(Path(raiz) / "correo.json")
    if pruebas and not correo.destinos_pruebas(config):
        raise correo.CorreoNoConfigurado("falta «pruebas» (direcciones de la cuenta de pruebas) en correo.json")
    return config


def enviar_mensaje(config, mensaje, enviar=None, pruebas=False, etiqueta=""):
    """Envía el mensaje; con ``pruebas``, desviado a la cuenta de pruebas (ver ``correo.a_pruebas``)."""
    if pruebas:
        mensaje = correo.a_pruebas(config, mensaje, etiqueta)
    (enviar or correo.enviar)(config, mensaje)


def escribir_registro(ruta, registro):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")


# --- 4.3 cuerpo del correo ----------------------------------------------------------------------

def asunto(contenido):
    return f"Aviso de jornada: {contenido['jornada']} ({contenido['fecha']})"


def cuerpo_texto(contenido):
    """Cuerpo en texto plano con la misma información que el PDF."""
    lineas = [
        "Este es un aviso automático con la hora de las pruebas de vuestros atletas.",
        "",
        f"{contenido['jornada']} - {contenido['fecha']} - {contenido['lugar']}",
        f"Club: {contenido['club']}",
        *([contenido["datos"]] if contenido.get("datos") else []),
        "",
    ]
    if aviso_error_horarios(contenido):
        lineas += [f"(!) {aviso_error_horarios(contenido)}", ""]
    for e in contenido["pruebas"]:
        nota = nota_hora_prueba(e)
        lineas.append(f"{hora_destacada(e)}  {e['descripcion']} - {e['grupo']} ({e['hora_grupo']})"
                      + (f" - {nota}" if nota else ""))
        horarios = texto_horarios(e)
        marca = marca_horarios(contenido, e)
        if horarios:
            lineas.append(f"       {horarios}")
        elif marca:
            lineas.append(f"       (!) {marca}")
        for a in e["atletas"]:
            datos = [x for x in (texto_posicion(a), texto_mi(a)) if x]
            lineas.append(f"       {a['nombre']} (dorsal {a['dorsal']}, {a['categoria']}) - {' - '.join(datos)}")
        lineas.append("")
    lineas.append("El PDF adjunto contiene lo mismo, listo para imprimir.")
    return "\n".join(lineas) + "\n"


# Estilos en línea y sin imágenes (los clientes de correo ignoran hojas de estilo y bloquean imágenes):
# el símbolo de aviso es texto dentro de un círculo con borde.
_ICONO_HTML = ('<span style="display:inline-block;width:15px;height:15px;border:1.5px solid #8a5a00;'
               'border-radius:50%;text-align:center;font-size:11px;line-height:15px;font-weight:bold;">!</span>')


def _html_horarios(contenido, entrada):
    """Tira de horas del grupo, marca de «no disponibles» o nada."""
    e = html.escape
    horas = horas_horario(entrada)
    if horas:
        celdas = "".join(
            f'<td style="padding:3px 14px 3px 0;"><div style="font-size:11px;color:{"#1a5fb4" if dest else "#666"};">'
            f'{e(etq)}</div><div style="font-size:15px;font-weight:bold;color:{"#1a5fb4" if dest else "#222"};">'
            f'{e(hora)}</div></td>' for etq, hora, dest in horas)
        return ('<table cellpadding="0" cellspacing="0" style="margin:2px 0 8px;border-collapse:collapse;">'
                f'<tr>{celdas}</tr></table>')
    marca = marca_horarios(contenido, entrada)
    if marca:
        return ('<div style="margin:2px 0 8px;font-size:13px;color:#8a5a00;background:#fbf0d9;padding:6px 10px;">'
                f'{_ICONO_HTML}&nbsp; {e(marca)}</div>')
    return ""


def cuerpo_html(contenido):
    """Versión HTML del cuerpo: mismo contenido, con la jornada y cada prueba resaltadas.

    Solo estilos en línea (los clientes de correo ignoran las hojas de estilo), sin imágenes,
    enlaces ni scripts. Todo texto procedente de la FAM se escapa.
    """
    e = html.escape
    partes = [
        '<html><body style="margin:0;padding:16px;background:#f4f4f4;font-family:Arial,Helvetica,sans-serif;'
        'color:#222;">',
        '<div style="max-width:560px;margin:0 auto;background:#ffffff;padding:16px;">',
        '<p style="margin:0 0 12px;font-size:13px;color:#666;">'
        'Este es un aviso automático con la hora de las pruebas de vuestros atletas.</p>',
        f'<h1 style="margin:0 0 4px;font-size:22px;">{e(contenido["jornada"])}</h1>',
        f'<p style="margin:0 0 4px;font-size:14px;">{e(contenido["fecha"])} &middot; {e(contenido["lugar"])}</p>',
        f'<p style="margin:0 0 4px;font-size:14px;"><b>Club:</b> {e(contenido["club"])}</p>',
        f'<p style="margin:0 0 16px;font-size:13px;color:#666;">{e(contenido.get("datos", ""))}</p>',
    ]
    if aviso_error_horarios(contenido):
        partes.append('<div style="margin:0 0 14px;font-size:14px;color:#8a5a00;background:#fbf0d9;'
                      f'border:1px solid #8a5a00;padding:10px 12px;">{_ICONO_HTML}&nbsp; '
                      f'{e(aviso_error_horarios(contenido))}</div>')
    for p in contenido["pruebas"]:
        nota = nota_hora_prueba(p)
        partes.append(
            '<div style="margin:0 0 14px;border-left:4px solid #1a5fb4;background:#eef4fb;padding:8px 12px;">'
            f'<div style="font-size:16px;"><b>{e(hora_destacada(p))}</b> &nbsp;<b>{e(p["descripcion"])}</b></div>'
            f'<div style="font-size:13px;color:#555;margin:2px 0 6px;">{e(p["grupo"])} &middot; {e(p["hora_grupo"])}'
            + (f' &middot; {e(nota)}' if nota else '') + '</div>'
            + _html_horarios(contenido, p) +
            '<table cellpadding="3" cellspacing="0" style="font-size:14px;border-collapse:collapse;">')
        for a in p["atletas"]:
            partes.append(
                f'<tr><td style="width:56px;"><b>{e(str(a["dorsal"]))}</b></td>'
                f'<td>{e(a["nombre"])}</td>'
                f'<td style="color:#555;padding-left:12px;">{e(a["categoria"])}</td>'
                f'<td style="color:#555;padding-left:12px;">{e(texto_posicion(a))}</td>'
                f'<td style="padding-left:12px;">{e(texto_mi(a))}</td></tr>')
        partes.append('</table></div>')
    partes.append('<p style="margin:16px 0 0;font-size:13px;color:#666;">'
                  'El PDF adjunto contiene lo mismo, listo para imprimir.</p></div></body></html>')
    return "\n".join(partes) + "\n"


def nombre_pdf(id_jornada, suscripcion):
    ascii_ = unicodedata.normalize("NFKD", suscripcion.nombres[0]).encode("ascii", "ignore").decode()
    seguro = re.sub(r"[^A-Za-z0-9]+", "-", ascii_).strip("-")
    return f"aviso-jornada-{id_jornada}-{seguro}.pdf"


# --- 5.1 orquestación ---------------------------------------------------------------------------

def avisar_clubes(jornada, raiz, simular=False, enviar=None, generar_pdf=None,
                  mostrar=print, avisar=print, pruebas=False):
    """Envía el aviso a cada club suscrito con atletas. Devuelve {enviados, omitidos, fallidos}.

    Con ``pruebas`` cada aviso va a la cuenta de pruebas y se anota en el registro de pruebas.

    Nunca lanza por un fallo de correo: se informa y se sigue con el siguiente club.
    ``enviar(config, mensaje)`` y ``generar_pdf(contenido)`` se pueden sustituir (tests).
    """
    resultado = {"enviados": [], "omitidos": [], "fallidos": []}
    raiz = Path(raiz)
    try:
        suscripciones = cargar_avisos(raiz / "avisos.json")
    except AvisosNoValidos as e:
        avisar(f"AVISO: no se envían avisos: {e}")
        return resultado
    if not suscripciones:
        return resultado

    estado = estado_jornada(jornada)
    if estado != ESTADO_AVISABLE:
        mostrar(f"Avisos: la jornada está '{estado}'; solo se avisa en '{ESTADO_AVISABLE}'.")
        return resultado

    con_atletas, sin_atletas = seleccionar(jornada, suscripciones)
    for s, parecidos in sin_atletas:
        sugerencia = (f" Clubes de la jornada con nombre parecido: {', '.join(sorted(parecidos))}."
                      if parecidos else "")
        avisar(f"AVISO: el club suscrito {s.nombres[0]!r} no tiene atletas en la jornada.{sugerencia}")

    ruta = ruta_registro(raiz, pruebas)
    registro = leer_registro(ruta)
    config = None
    sin_config = False
    for s in con_atletas:
        contenido = contenido_aviso(jornada, s)
        huella = resumen(contenido)
        clave = _clave_registro(jornada["id"], s)
        destinos = (DESTINO_PRUEBAS if pruebas
                    else ", ".join(s.emails + [f"{d} (copia oculta)" for d in s.cco]))
        if registro.get(clave) == huella:
            resultado["omitidos"].append(s.nombres[0])
            mostrar(f"Avisos: {s.nombres[0]}: ya enviado, sin cambios.")
            continue
        if simular:
            resultado["enviados"].append(s.nombres[0])
            pruebas = {(e["hora"], e["descripcion"]) for e in contenido["pruebas"]}
            atletas = sum(len(e["atletas"]) for e in contenido["pruebas"])
            mostrar(f"Avisos (simulación): se enviaría a {s.nombres[0]} -> {destinos} "
                    f"({len(pruebas)} pruebas, {atletas} atletas).")
            continue
        if sin_config:
            resultado["fallidos"].append(s.nombres[0])
            continue
        try:
            if config is None:
                config = cargar_config(raiz, pruebas)
        except correo.CorreoNoConfigurado as e:
            sin_config = True
            resultado["fallidos"].append(s.nombres[0])
            avisar(f"AVISO: no se envía ningún aviso: {e}")
            continue
        try:
            pdf = (generar_pdf or _generar_pdf)(contenido)
            mensaje = correo.construir_mensaje(
                config, s.emails, asunto(contenido), cuerpo_texto(contenido),
                pdf, nombre_pdf(jornada["id"], s), cuerpo_html(contenido), ocultos=s.cco)
            enviar_mensaje(config, mensaje, enviar, pruebas, s.nombres[0])
        except Exception as e:  # un club fallido no detiene a los demás
            resultado["fallidos"].append(s.nombres[0])
            avisar(f"AVISO: no se ha podido enviar el aviso a {s.nombres[0]}: "
                   f"{type(e).__name__}: {correo.sin_secretos(e, config)}")
            continue
        registro[clave] = huella
        escribir_registro(ruta, registro)
        resultado["enviados"].append(s.nombres[0])
        mostrar(f"Avisos: enviado a {s.nombres[0]} -> {destinos}.")

    modo = "simulados" if simular else "enviados a la cuenta de pruebas" if pruebas else "enviados"
    mostrar(f"Avisos: {len(resultado['enviados'])} {modo}, "
            f"{len(resultado['omitidos'])} omitidos, {len(resultado['fallidos'])} fallidos.")
    return resultado


def _generar_pdf(contenido):
    from .aviso_pdf import generar_pdf  # fpdf2 solo se importa si hay algo que enviar
    return generar_pdf(contenido)


# --- aviso de un evento con formato especial (modo automático) -----------------------------------------

def asunto_especial(evento):
    return f"{evento['nombre']} ({evento['fecha']}): evento con formato especial"


def cuerpo_especial(evento):
    """Solo lo que dice la portada de la FAM (nombre, lugar, fecha y enlace): nunca datos de atletas."""
    donde = ", ".join(x for x in (evento.get("lugar"), evento["fecha"]) if x)
    return "\n".join([
        f"La FAM ha publicado «{evento['nombre']}» ({donde}) en sus resultados en directo.",
        "",
        "Es un evento con un formato distinto al habitual: no se puede mostrar su información en el planning "
        "ni preparar el aviso con las pruebas y los horarios de vuestros atletas.",
        "",
        "Consultadlo en la web de la FAM:",
        evento["url"],
        "",
    ])


def avisar_especial(evento, raiz, simular=False, enviar=None, mostrar=print, avisar=print, pruebas=False):
    """Avisa a todos los clubes suscritos (no se sabe cuáles participan) de un evento con formato especial.

    Una sola vez por evento y club (registro ``<id>|<club>|especial``). Devuelve {enviados, omitidos,
    fallidos} como ``avisar_clubes``; nunca lanza.
    """
    resultado = {"enviados": [], "omitidos": [], "fallidos": []}
    raiz = Path(raiz)
    try:
        suscripciones = cargar_avisos(raiz / "avisos.json")
    except AvisosNoValidos as e:
        avisar(f"AVISO: no se envían avisos: {e}")
        return resultado
    ruta = ruta_registro(raiz, pruebas)
    registro = leer_registro(ruta)
    config, sin_config = None, False
    for s in suscripciones:
        clave = f"{_clave_registro(evento['id'], s)}|especial"
        if clave in registro:
            resultado["omitidos"].append(s.nombres[0])
            continue
        destinos = (DESTINO_PRUEBAS if pruebas
                    else ", ".join(s.emails + [f"{d} (copia oculta)" for d in s.cco]))
        if simular:
            resultado["enviados"].append(s.nombres[0])
            mostrar(f"Avisos (simulación): se enviaría el evento especial {evento['id']} a {s.nombres[0]} "
                    f"-> {destinos}.")
            continue
        if sin_config:
            resultado["fallidos"].append(s.nombres[0])
            continue
        try:
            if config is None:
                config = cargar_config(raiz, pruebas)
            mensaje = correo.construir_mensaje_texto(config, s.emails, asunto_especial(evento),
                                                     cuerpo_especial(evento), ocultos=s.cco)
            enviar_mensaje(config, mensaje, enviar, pruebas, s.nombres[0])
        except correo.CorreoNoConfigurado as e:
            sin_config = True
            resultado["fallidos"].append(s.nombres[0])
            avisar(f"AVISO: no se envía el aviso del evento especial {evento['id']}: {e}")
            continue
        except Exception as e:  # un club fallido no detiene a los demás
            resultado["fallidos"].append(s.nombres[0])
            avisar(f"AVISO: no se ha podido enviar el aviso del evento especial {evento['id']} a "
                   f"{s.nombres[0]}: {type(e).__name__}: {correo.sin_secretos(e, config)}")
            continue
        registro[clave] = evento["fecha"]
        escribir_registro(ruta, registro)
        resultado["enviados"].append(s.nombres[0])
        mostrar(f"Avisos: evento especial {evento['id']} enviado a {s.nombres[0]} -> {destinos}.")
    if resultado["enviados"] or resultado["fallidos"]:
        mostrar(f"Avisos del evento especial {evento['id']}: {len(resultado['enviados'])} "
                f"{'simulados' if simular else 'enviados'}, {len(resultado['omitidos'])} omitidos, "
                f"{len(resultado['fallidos'])} fallidos.")
    return resultado


# --- aviso al servicio técnico si no se pueden leer los horarios --------------------------------------------

def huella_error_horarios(horarios):
    """Huella del error (tipo y PDF, sin el mensaje, que puede cambiar de una ejecución a otra)."""
    texto = f"{horarios.get('tipo', '')}|{horarios.get('url', '')}"
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _direcciones(destinos):
    """«1 dirección» o «2 direcciones»: las direcciones son de correo.json y no se muestran."""
    return f"{len(destinos)} dirección" if len(destinos) == 1 else f"{len(destinos)} direcciones"


def asunto_soporte(jornada):
    return f"Error leyendo los horarios de la FAM: jornada {jornada['id']}"


def cuerpo_soporte(jornada):
    """Texto del aviso técnico: qué ha fallado y qué verificar. Nunca datos de atletas ni de clubes."""
    h = jornada["horarios"]
    return "\n".join([
        "No se han podido leer los horarios (calentamiento, cámara y pista) del PDF de la FAM.",
        "Los clubes han recibido su aviso con «" + texto_error_horarios(error_horarios_publicado(jornada)) + "».",
        "",
        f"Jornada: {jornada['id']} - {jornada['nombre']} ({jornada['fecha']})",
        f"Índice de la jornada: {jornada.get('url', '')}",
        f"PDF de horarios: {h.get('url') or '(sin enlace válido)'}",
        f"Tipo de error: {h.get('tipo', '')}",
        f"Detalle: {h.get('mensaje', '')}",
        f"Extraído en: {jornada.get('extraido_en', '')}",
        "",
        "Hay que verificar si ha cambiado la integración con la Federación: si el PDF sigue enlazado, si "
        "ha cambiado su formato o si la FAM está rechazando las peticiones. Mientras tanto, la web y los "
        "avisos indican a las familias que verifiquen los horarios a mano.",
        "",
    ])


def avisar_soporte(jornada, raiz, simular=False, motivo_sin_envio="simulación", enviar=None,
                   mostrar=print, avisar=print, pruebas=False):
    """Avisa al servicio técnico de que no se han podido leer los horarios de la FAM.

    Devuelve ``None`` (no hay error), ``"enviado"``, ``"omitido"`` (ya avisado de ese mismo error),
    ``"simulado"`` o ``"fallido"``. Nunca lanza: un fallo aquí no debe impedir nada más.
    Con ``simular`` no se envía ni se registra; ``motivo_sin_envio`` dice por qué (simulación o sin avisos).
    """
    horarios = jornada.get("horarios") or {}
    if horarios.get("estado") != "error":
        return None
    raiz = Path(raiz)
    huella = huella_error_horarios(horarios)
    clave = f"{jornada['id']}|soporte"
    ruta = ruta_registro(raiz, pruebas)
    registro = leer_registro(ruta)
    if registro.get(clave) == huella:
        mostrar("Aviso técnico: ya enviado para este error, sin cambios.")
        return "omitido"
    try:
        config = cargar_config(raiz, pruebas)
        destinos = correo.destinos_soporte(config)
        if not destinos:
            raise correo.CorreoNoConfigurado("falta «soporte» (direcciones del servicio técnico) en correo.json")
    except correo.CorreoNoConfigurado as e:
        avisar(f"AVISO: no se avisa al servicio técnico de que fallan los horarios: {e}")
        return "fallido"
    if simular:
        mostrar(f"Aviso técnico ({motivo_sin_envio}): se avisaría al servicio técnico "
                f"({_direcciones(destinos)}).")
        return "simulado"
    try:
        mensaje = correo.construir_mensaje_texto(config, destinos, asunto_soporte(jornada), cuerpo_soporte(jornada))
        enviar_mensaje(config, mensaje, enviar, pruebas, "servicio técnico")
    except Exception as e:  # el fallo del aviso técnico no detiene nada
        avisar(f"AVISO: no se ha podido avisar al servicio técnico: "
               f"{type(e).__name__}: {correo.sin_secretos(e, config)}")
        return "fallido"
    registro[clave] = huella
    escribir_registro(ruta, registro)
    mostrar(f"Aviso técnico: enviado ({DESTINO_PRUEBAS if pruebas else _direcciones(destinos)}).")
    return "enviado"


# --- aviso al servicio técnico si falla el modo automático ------------------------------------------------

DESCRIPCION_FALLOS = {
    "actualizacion": "No se ha podido actualizar el código de la copia dedicada del publicador.",
    "publicacion": "No se ha podido publicar (commit o push) la pasada automática.",
    "portada_no_reconocida": "No se reconoce la lista «Result. en Directo» de la portada de la FAM: "
                             "puede haber cambiado la portada.",
    "portada": "No se ha podido leer la portada de la FAM en 3 pasadas seguidas.",
    "jornada": "No se ha podido leer una jornada de la FAM en 3 pasadas seguidas.",
}


def descripcion_fallo(clave):
    causa, _, id_jornada = clave.partition(":")
    texto = DESCRIPCION_FALLOS.get(causa, f"Fallo del modo automático ({causa}).")
    return texto + (f" Jornada: {id_jornada}." if id_jornada else "")


def asunto_fallo(clave):
    causa, _, id_jornada = clave.partition(":")
    return f"Fallo del modo automático: {causa}" + (f" (jornada {id_jornada})" if id_jornada else "")


def cuerpo_fallo(clave, detalle, config=None):
    """Texto del aviso técnico de un fallo del automático: la causa y el error. Nunca datos de atletas."""
    return "\n".join([
        descripcion_fallo(clave),
        "",
        f"Detalle: {correo.sin_secretos(detalle, config) if detalle else '(ver el registro del portátil)'}",
        "",
        "Mientras persista no se envían más correos por este fallo. Revisa el registro del día en "
        ".automatico/ de la copia dedicada; las jornadas se pueden seguir publicando a mano.",
        "",
    ])


def avisar_fallo(raiz, clave, detalle, simular=False, enviar=None, mostrar=print, avisar=print, pruebas=False):
    """Avisa al servicio técnico de un fallo del modo automático.

    Devuelve ``"enviado"``, ``"simulado"`` o ``"fallido"`` (sin «soporte» o sin poder enviar: solo queda en
    la salida). Nunca lanza. Quién decide si hay que avisar (una vez por fallo) es la pasada.
    """
    config = None
    try:
        config = cargar_config(raiz, pruebas)
        destinos = correo.destinos_soporte(config)
        if not destinos:
            raise correo.CorreoNoConfigurado("falta «soporte» (direcciones del servicio técnico) en correo.json")
    except correo.CorreoNoConfigurado as e:
        avisar(f"AVISO: no se avisa al servicio técnico del fallo {clave!r}: {e}")
        return "fallido"
    if simular:
        mostrar(f"Aviso técnico (simulación): se avisaría al servicio técnico del fallo {clave!r} "
                f"({_direcciones(destinos)}).")
        return "simulado"
    try:
        mensaje = correo.construir_mensaje_texto(config, destinos, asunto_fallo(clave),
                                                 cuerpo_fallo(clave, detalle, config))
        enviar_mensaje(config, mensaje, enviar, pruebas, "servicio técnico")
    except Exception as e:
        avisar(f"AVISO: no se ha podido avisar al servicio técnico del fallo {clave!r}: "
               f"{type(e).__name__}: {correo.sin_secretos(e, config)}")
        return "fallido"
    mostrar(f"Aviso técnico: enviado el fallo {clave!r} "
            f"({DESTINO_PRUEBAS if pruebas else _direcciones(destinos)}).")
    return "enviado"
