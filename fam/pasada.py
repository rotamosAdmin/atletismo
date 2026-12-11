"""Una pasada del modo automático: leer la portada y las jornadas que tocan, decidir, escribir, publicar una
vez y avisar. Las decisiones están en ``automatico.py``; leer, escribir, publicar y avisar de una jornada son
las mismas operaciones del lanzamiento con URL (se reciben en ``Operaciones``).

El estado de las pasadas (``.automatico/estado.json``, ignorado por git) guarda de cada jornada su última
lectura, su fecha y estado leídos y las retenciones seguidas, y los fallos comunicados al servicio técnico
(los comunicados en modo pruebas, aparte en ``fallos_pruebas``).
Las lecturas solo se anotan tras publicar bien (o sin cambios), para que un push fallido se reintente.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from . import automatico as a
from . import avisos
from .salida import datos_publicos, escribir_especial, estado_jornada, horarios_publicados

RUTA_ESTADO = Path(".automatico") / "estado.json"
CAUSAS_EXTERNAS = {"actualizacion"}  # las comunica scripts/publicador.ps1 con --informar-fallo
INMEDIATOS = ("actualizacion", "publicacion", "portada_no_reconocida")
CLAVE_FALLOS_PRUEBAS = "fallos_pruebas"  # los comunicados a la cuenta de pruebas no cuentan como comunicados


def _clave_fallos(pruebas):
    return CLAVE_FALLOS_PRUEBAS if pruebas else "fallos"


@dataclass
class Operaciones:
    leer: Callable            # (url, dir_web, club, obtener) -> jornada
    escribir: Callable        # (jornada, dir_web, club) -> datos públicos o None
    publicar: Callable        # (raiz, mensaje, fecha) -> código de salida
    avisar_jornada: Callable  # (jornada, raiz, simular, sin_avisos, pruebas)
    avisar: Callable = print


# --- estado -------------------------------------------------------------------------------------------

def cargar_estado(raiz):
    """Ausente o corrupto equivale a vacío."""
    try:
        datos = json.loads((Path(raiz) / RUTA_ESTADO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    if not isinstance(datos, dict):
        datos = {}
    jornadas = datos.get("jornadas") if isinstance(datos.get("jornadas"), dict) else {}
    estado = {"jornadas": {k: v for k, v in jornadas.items() if isinstance(v, dict)}}
    for clave in ("fallos", CLAVE_FALLOS_PRUEBAS):
        estado[clave] = datos.get(clave) if isinstance(datos.get(clave), dict) else {}
    return estado


def guardar_estado(raiz, estado):
    ruta = Path(raiz) / RUTA_ESTADO
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    temporal.replace(ruta)


def _momento(texto):
    try:
        momento = datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        return None
    return momento if momento.tzinfo else None


def _guardadas(dir_web):
    """{id: entrada del índice} de las jornadas publicadas en la web."""
    try:
        indice = json.loads((Path(dir_web) / "jornadas" / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(e["id"]): e for e in indice if isinstance(e, dict) and "id" in e} if isinstance(indice, list) else {}


def _guardado(dir_web, id_jornada):
    try:
        datos = json.loads((Path(dir_web) / "jornadas" / f"{id_jornada}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return datos if isinstance(datos, dict) else None


# --- fallos -------------------------------------------------------------------------------------------

def _comunicar_fallos(raiz, estado, ocurridos, resueltos, simular, enviar, avisar, pruebas=False):
    k = _clave_fallos(pruebas)
    estado[k], a_comunicar = a.registrar_fallos(estado[k], ocurridos, resueltos, INMEDIATOS)
    for clave, detalle in a_comunicar:
        avisos.avisar_fallo(raiz, clave, detalle, simular=simular, enviar=enviar, avisar=avisar, pruebas=pruebas)
    for clave in ocurridos:
        if clave not in dict(a_comunicar) and estado[k][clave]["comunicado"]:
            print(f"Aviso técnico: el fallo {clave!r} ya se ha comunicado; no se repite mientras persista.")


def informar_fallo(raiz, causa, detalle, simular=False, enviar=None, avisar=print, pruebas=False):
    """``--informar-fallo``: un fallo ajeno a la pasada (p. ej. no se ha podido actualizar el clon)."""
    estado = cargar_estado(raiz)
    print(f"Fallo del modo automático: {causa}" + (f": {detalle}" if detalle else ""))
    _comunicar_fallos(raiz, estado, {causa: detalle}, set(), simular, enviar, avisar, pruebas)
    if not simular:
        guardar_estado(raiz, estado)
    return 0


# --- la pasada ----------------------------------------------------------------------------------------

def ejecutar(raiz, club, obtener, ahora, operaciones, programado=False, publicar=False, simular=False,
             sin_avisos=False, enviar=None, pruebas=False):
    """Una pasada. Devuelve 0 si ha ido bien (aunque alguna jornada no se haya podido leer) y 1 si no se ha
    podido leer la portada o publicar.

    Sin ``publicar`` no hay commit ni se toca el estado de las pasadas, y los avisos técnicos solo se
    muestran; con ``simular`` ningún aviso se envía. Con ``pruebas`` todos los avisos van a la cuenta de
    pruebas, también sin ``publicar``.
    """
    op, avisar = operaciones, operaciones.avisar
    raiz, dir_web = Path(raiz), Path(raiz) / "web"
    hoy = a.hoy_en_madrid(ahora)
    print(f"Pasada {'programada' if programado else 'automática'} del {a.local(ahora):%d/%m/%Y %H:%M} (Madrid)")
    if programado and not a.en_horario(ahora):
        print("Fuera del horario de las pasadas (jueves a domingo, 08:00-22:59): no se lee, publica ni envía nada.")
        return 0

    estado = cargar_estado(raiz)
    previas = estado["jornadas"]
    simular_tecnico = simular or sin_avisos or not (publicar or pruebas)
    ocurridos, resueltos = {}, set(CAUSAS_EXTERNAS)  # si la pasada corre, el clon se ha actualizado bien

    def terminar(codigo, jornadas=None):
        if jornadas is not None:
            estado["jornadas"] = jornadas
        _comunicar_fallos(raiz, estado, ocurridos, resueltos, simular_tecnico, enviar, avisar, pruebas)
        if publicar:
            guardar_estado(raiz, estado)
        return codigo

    # 1. La portada.
    try:
        html = obtener(a.URL_PORTADA)
        lista = a.leer_portada(html, hoy)
        especiales = a.leer_especiales(html, hoy)
    except a.PortadaNoReconocida as e:
        print(f"ERROR: {e}. No se modifica ninguna jornada.")
        ocurridos["portada_no_reconocida"] = str(e)
        resueltos.add("portada")
        return terminar(1)
    except Exception as e:
        print(f"ERROR: no se ha podido leer la portada de la FAM: {type(e).__name__}: {e}")
        ocurridos["portada"] = f"{type(e).__name__}: {e}"
        return terminar(1)
    resueltos |= {"portada", "portada_no_reconocida"}
    en_lista = {j["id"] for j in lista}
    resueltos |= {k for k in estado[_clave_fallos(pruebas)] if k.startswith("jornada:") and k[len("jornada:"):] not in en_lista}
    print(f"Portada: {len(lista)} jornadas en «{a.TITULO_SECCION}»"
          + (f" y {len(especiales)} con formato especial." if especiales else "."))

    # 2. Qué jornadas tocan, por la fecha ya leída (o guardada, o la de la lista).
    guardadas = _guardadas(dir_web)
    a_leer = []
    for j in lista:
        previa = previas.get(j["id"], {})
        guardada = guardadas.get(j["id"], {})
        texto_fecha = previa.get("fecha") or guardada.get("fecha") or j["fecha"]
        f = a.fecha(texto_fecha)
        if not a.en_seguimiento(f, hoy):
            print(f"  {j['id']} ({texto_fecha}): fuera de seguimiento.")
            continue
        ultima = _momento(previa.get("leida"))
        finalizada = (previa.get("estado") or guardada.get("estado")) == "Finalizada"
        if not a.toca_leer(f, finalizada, ultima, ahora, programado, retenida=previa.get("retenciones", 0) > 0):
            print(f"  {j['id']} ({texto_fecha}): no toca leerla (última lectura: {a.local(ultima):%d/%m %H:%M}).")
            continue
        a_leer.append((f or date.max, j))
    a_leer.sort(key=lambda x: x[0])

    # Eventos con formato especial: no se leen; se publica su entrada (nombre, lugar, fecha y enlace).
    especiales_seguidos = {}
    for e in especiales:
        f = a.fecha(e["fecha"])
        if f is None:
            avisar(f"AVISO: el evento con formato especial {e['id']} ({e['nombre']}) no tiene una fecha "
                   "reconocible en la portada; no se publica.")
        elif not a.en_seguimiento(f, hoy):
            print(f"  {e['id']} ({e['fecha']}): evento con formato especial fuera de seguimiento.")
        else:
            especiales_seguidos[e["id"]] = e

    # 3. Leer todo antes de escribir nada.
    nuevas = {}   # estado de cada jornada leída
    leidas, sin_listas = [], []
    for _, j in a_leer:
        print(f"Leyendo la jornada {j['id']} ({j['url']})")
        clave = f"jornada:{j['id']}"
        try:
            jornada = op.leer(j["url"], dir_web, club, obtener)
            if not jornada["pruebas"]:
                if a.sin_listas_de_salida(jornada):
                    # No es un fallo: la FAM aún no ha puesto atletas. No se anota la lectura, para releerla.
                    print(f"  {j['id']}: ninguna prueba tiene aún atletas publicados (sin listas de salida); "
                          "se vuelve a leer en la siguiente pasada.")
                    resueltos.add(clave)
                    sin_listas.append(j["id"])
                    continue
                raise ValueError("no se ha podido leer ninguna prueba")
        except Exception as e:
            avisar(f"AVISO: no se ha podido leer la jornada {j['id']}: {type(e).__name__}: {e}")
            ocurridos[clave] = f"{j['url']}: {type(e).__name__}: {e}"
            continue
        resueltos.add(clave)
        if j["fecha"] and jornada["fecha"] and j["fecha"] != jornada["fecha"]:
            avisar(f"AVISO: la portada indica el {j['fecha']} para la jornada {j['id']} y la jornada el "
                   f"{jornada['fecha']}; se usa la de la jornada.")
        nuevas[j["id"]] = {"leida": ahora.isoformat(timespec="seconds"), "fecha": jornada["fecha"],
                           "estado": estado_jornada(jornada),
                           "retenciones": previas.get(j["id"], {}).get("retenciones", 0)}
        leidas.append(jornada)

    # 4. Decidir: fuera de seguimiento, retenidas por una lectura dudosa y aplazadas por el horizonte.
    candidatas, para_publicar, retenidas = {}, [], []
    for jornada in leidas:
        id_ = jornada["id"]
        f = a.fecha(jornada["fecha"])
        if not a.en_seguimiento(f, hoy):
            print(f"  {id_} ({jornada['fecha']}): fuera de seguimiento según la jornada; no se publica.")
            continue
        motivos = a.motivos_dudosa(jornada, _guardado(dir_web, id_), horarios_publicados(jornada))
        retener, n = a.decidir_retencion(bool(motivos), nuevas[id_]["retenciones"])
        nuevas[id_]["retenciones"] = n
        if retener:
            retenidas.append(id_)
            print(f"  {id_} retenida ({'; '.join(motivos)}): pasada {n} de {a.PASADAS_RETENCION - 1}; "
                  "no se publica ni se avisa hasta la siguiente.")
            continue
        if motivos:
            avisar(f"AVISO: {id_}: {'; '.join(motivos)} en {a.PASADAS_RETENCION} pasadas seguidas; se publica "
                   "tal como llega.")
        if datos_publicos(jornada, club)["pruebas"]:
            candidatas[id_] = f
        para_publicar.append(jornada)
    for id_, e in especiales_seguidos.items():
        candidatas[id_] = a.fecha(e["fecha"])
    guardadas_fechas = {i: a.fecha(e.get("fecha")) for i, e in guardadas.items() if i not in candidatas}
    aplazadas = a.aplazadas(candidatas, guardadas_fechas, hoy)
    if aplazadas:
        m, _ = a.horizonte([*candidatas.values(), *guardadas_fechas.values()], hoy)
        for id_ in sorted(aplazadas):
            print(f"  {id_} ({candidatas[id_]:%d/%m/%Y}) aplazada: publicarla retiraría la jornada del "
                  f"{m:%d/%m/%Y}, aún en seguimiento.")
    para_publicar = [j for j in para_publicar if j["id"] not in aplazadas]
    especiales_publicar = [e for i, e in especiales_seguidos.items() if i not in aplazadas]

    # 5. Escribir y publicar una sola vez.
    escritas = []
    for jornada in para_publicar:
        print()
        if op.escribir(jornada, dir_web, club):
            escritas.append(jornada)
    for e in especiales_publicar:
        if escribir_especial(e, dir_web):
            print(f"Evento con formato especial {e['id']}: {e['nombre']} ({e['fecha']}): se publica con el aviso "
                  "y el enlace a la FAM.")
            escritas.append(e)
        else:
            print(f"Evento con formato especial {e['id']}: sin cambios.")
    codigo = 0
    if publicar and escritas:
        fechas = [f for f in (a.fecha(j["fecha"]) for j in escritas) if f]
        codigo = op.publicar(raiz, f"Actualización automática: {', '.join(j['id'] for j in escritas)}",
                             max(fechas).strftime("%d/%m/%Y") if fechas else None)
    elif publicar:
        print("Publicar: ninguna jornada que publicar.")

    if codigo != 0:
        ocurridos["publicacion"] = "falló el commit o el push (ver el registro de la pasada)"
        # Nada de lo leído cuenta como publicado: se vuelve a leer en la pasada siguiente.
        jornadas = dict(previas)
        for j in escritas:
            if "pruebas" in j:  # los eventos especiales no tienen estado: se reescriben en la siguiente
                jornadas[j["id"]] = {**jornadas.get(j["id"], {}), "leida": None}
        _resumen(leidas, [], retenidas, aplazadas, ocurridos, sin_listas)
        return terminar(1, jornadas)
    resueltos.add("publicacion")

    # 6. Avisos, solo tras publicar bien (o sin cambios).
    if publicar or simular or pruebas:
        for jornada in para_publicar:
            op.avisar_jornada(jornada, raiz, simular=simular, sin_avisos=sin_avisos, pruebas=pruebas)
        if not sin_avisos:
            for e in especiales_publicar:
                avisos.avisar_especial(e, raiz, simular=simular, enviar=enviar, avisar=avisar, pruebas=pruebas)

    _resumen(leidas, [j["id"] for j in escritas], retenidas, aplazadas, ocurridos, sin_listas)
    jornadas = {i: v for i, v in {**previas, **nuevas}.items() if i in en_lista}
    return terminar(0, jornadas)


def _resumen(leidas, escritas, retenidas, aplazadas, ocurridos, sin_listas=()):
    def lista(ids):
        return ", ".join(sorted(ids)) or "ninguna"
    errores = [k for k in ocurridos if k.startswith("jornada:")]
    print(f"Resumen: leídas {lista(j['id'] for j in leidas)}; escritas {lista(escritas)}; "
          f"retenidas {lista(retenidas)}; aplazadas {lista(aplazadas)}; "
          f"sin listas de salida {lista(sin_listas)}; "
          f"sin poder leer {lista(k.split(':', 1)[1] for k in errores)}.")
