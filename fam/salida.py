"""Escritura de los datos públicos de la web (sin licencias)."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from .club import ALCANCE_CLUB

# Licencias FAM: "M12345" o "M-1234567-A-T-s"
PATRON_LICENCIA = re.compile(r"\bM-?\d{5,7}(?:-[A-Z]-[A-Z]-s)?\b")

# Ficheros privados del aviso por correo (direcciones de terceros y credenciales)
FICHEROS_PRIVADOS = {"avisos.json", "correo.json"}


def problemas_privacidad(dir_web):
    """Lista de problemas si algún fichero publicado contiene licencias o es un fichero privado."""
    problemas = []
    for f in sorted(Path(dir_web).rglob("*")):
        if not f.is_file():
            continue
        if f.name in FICHEROS_PRIVADOS:
            problemas.append(f"{f}: fichero privado del aviso por correo")
            continue
        if f.suffix in {".html", ".json", ".js", ".css", ".svg"}:
            texto = f.read_text(encoding="utf-8")
            if PATRON_LICENCIA.search(texto) or '"licencia"' in texto:
                problemas.append(f"{f}: contiene una licencia")
    return problemas

CAMPOS_ATLETA_PUBLICOS = (
    "orden", "calle", "dorsal", "nombre", "categoria", "nacimiento",
    "club", "mi", "resultado", "puesto", "intentos",
)


CAMPOS_HORARIO_PUBLICOS = ("calentamiento", "camara", "pista")


def horario_publico(horario):
    """Las horas del PDF que tenga el grupo (el inicio es la hora del grupo, que ya se publica).

    Puede quedar vacío: la única hora de la convocatoria es el inicio.
    """
    return {k: horario[k] for k in CAMPOS_HORARIO_PUBLICOS if k in horario}


def es_finalizada(prueba):
    return "finaliz" in (prueba.get("estado") or "").lower()


def estado_jornada(jornada):
    pruebas = jornada["pruebas"]
    finalizadas = sum(1 for p in pruebas if es_finalizada(p))
    if pruebas and finalizadas == len(pruebas):
        return "Finalizada"
    if finalizadas:
        return "En curso"
    return "Lista de salida"


def horarios_publicados(jornada):
    """Lo que la web y los avisos dicen de los horarios: «ok» (PDF leído), «error» (no se puede leer o la
    jornada no enlaza ninguno) o None (no se dice nada)."""
    estado = (jornada.get("horarios") or {}).get("estado")
    if estado == "no_publicado":
        return "error"
    return estado if estado in ("ok", "error") else None


# Tipo de error de la extracción -> caso que se publica (``horarios_error``).
PDF_NO_ACCESIBLE = "pdf_no_accesible"
DOCUMENTO_NO_RECONOCIDO = "documento_no_reconocido"
PDF_NO_RECONOCIDO = "pdf_no_reconocido"
CASOS_ERROR_HORARIOS = {"enlace": PDF_NO_ACCESIBLE, "descarga": PDF_NO_ACCESIBLE,
                        "formato": DOCUMENTO_NO_RECONOCIDO,
                        "pdf": PDF_NO_RECONOCIDO, "plantilla": PDF_NO_RECONOCIDO}


def error_horarios_publicado(jornada):
    """Caso que ha impedido leer los horarios cuando ``horarios_publicados`` es «error», o None.

    Sin enlace o con un tipo desconocido es «PDF no accesible». Nunca el tipo ni el mensaje del error.
    """
    if horarios_publicados(jornada) != "error":
        return None
    horarios = jornada.get("horarios") or {}
    if horarios.get("estado") == "no_publicado":
        return PDF_NO_ACCESIBLE
    return CASOS_ERROR_HORARIOS.get(horarios.get("tipo"), PDF_NO_ACCESIBLE)


def filtrar_por_club(jornada, club):
    """Copia de la jornada solo con los atletas del club propio, si el alcance es «club».

    Sin grupos ni pruebas vacíos. Con alcance «todos» (o sin club) devuelve la jornada tal cual.
    La jornada original no se modifica: los avisos por correo siguen usándola completa.
    """
    if club is None or club.alcance != ALCANCE_CLUB:
        return jornada
    pruebas = []
    for p in jornada["pruebas"]:
        grupos = []
        for g in p["grupos"]:
            atletas = [a for a in g["atletas"] if club.es_propio(a.get("club", ""))]
            if atletas:
                grupos.append({**g, "atletas": atletas})
        if grupos:
            pruebas.append({**p, "grupos": grupos})
    return {**jornada, "pruebas": pruebas}


def datos_publicos(jornada, club=None):
    """Copia de la jornada solo con los campos publicables (nunca la licencia).

    Con alcance «club» solo incluye a los atletas del club propio; el estado se calcula siempre
    sobre la jornada completa.
    """
    estado = estado_jornada(jornada)
    horarios = horarios_publicados(jornada)
    error_horarios = error_horarios_publicado(jornada)
    jornada = {**filtrar_por_club(jornada, club), "omitidas": jornada["omitidas"]}
    return {
        "id": jornada["id"],
        "nombre": jornada["nombre"],
        "lugar": jornada["lugar"],
        "fecha": jornada["fecha"],
        # Solo si la fecha se ha tomado de la convocatoria: la siguiente extracción la conserva si el PDF falla.
        **({"fecha_convocatoria": True} if jornada.get("fecha_convocatoria") else {}),
        "estado": estado,
        "extraido_en": jornada["extraido_en"],
        "fuente": jornada.get("url", ""),
        # «ok» (PDF leído) o «error» (no se ha podido leer o no hay enlace); nunca el informe ni los motivos
        # del error. Con alcance «club» permite marcar los grupos sin horarios aunque ningún otro grupo
        # publicado los tenga.
        **({"horarios": horarios} if horarios else {}),
        # Con «error», el caso: pdf_no_accesible, documento_no_reconocido o pdf_no_reconocido.
        **({"horarios_error": error_horarios} if error_horarios else {}),
        "pruebas": [
            {
                "evento": p["evento"],
                "descripcion": p["descripcion"],
                "fecha": p["fecha"],
                "hora": p["hora"],
                "estado": p["estado"],
                "grupos": [
                    {
                        "nombre": g["nombre"],
                        "fecha": g["fecha"],
                        "hora": g["hora"],
                        **({"horario": horario_publico(g["horario"])} if g.get("horario") is not None else {}),
                        "atletas": [
                            {k: a.get(k, [] if k == "intentos" else "") for k in CAMPOS_ATLETA_PUBLICOS}
                            for a in g["atletas"]
                        ],
                    }
                    for g in p["grupos"]
                ],
            }
            for p in jornada["pruebas"]
        ],
        "omitidas": [{"evento": o["evento"], "descripcion": o.get("descripcion", ""), "motivo": o["motivo"]}
                     for o in jornada["omitidas"]],
    }


def _escribir_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _clave_orden(entrada):
    try:
        fecha = datetime.strptime(entrada.get("fecha", ""), "%d/%m/%Y")
    except ValueError:
        fecha = datetime.min
    return (fecha, int(entrada["id"]) if str(entrada["id"]).isdigit() else 0)


def fecha_de_convocatoria(dir_web, id_jornada):
    """Fecha que una extracción anterior ya guardada tomó de la convocatoria, o None."""
    try:
        datos = json.loads((Path(dir_web) / "jornadas" / f"{id_jornada}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(datos, dict) or datos.get("fecha_convocatoria") is not True:
        return None
    return datos.get("fecha") if _fecha(datos.get("fecha")) else None


def hora_conservada(publicos, ruta):
    """La hora de los datos guardados en `ruta` si son los mismos que `publicos` (sin contar la hora);
    si no, la de `publicos`."""
    try:
        anteriores = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return publicos["extraido_en"]
    if not isinstance(anteriores, dict) or not anteriores.get("extraido_en"):
        return publicos["extraido_en"]
    nuevos = json.loads(json.dumps(publicos))  # con los mismos tipos que lo leído
    hora = anteriores.pop("extraido_en")
    del nuevos["extraido_en"]
    return hora if nuevos == anteriores else publicos["extraido_en"]


def escribir_jornada(jornada, dir_web, club=None):
    """Escribe web/jornadas/<id>.json y actualiza web/jornadas/index.json.

    Si los datos públicos no han cambiado, conserva la hora de los guardados. Anota en
    `jornada["publicado"]` la hora publicada y los clubes cuyos atletas se publican (para los avisos).

    Devuelve los datos públicos, o None (sin escribir nada) si con el alcance «club» no queda
    ninguna prueba del club en la jornada.
    """
    dir_jornadas = Path(dir_web) / "jornadas"
    publicos = datos_publicos(jornada, club)
    if not publicos["pruebas"]:
        return None
    ruta = dir_jornadas / f"{jornada['id']}.json"
    publicos["extraido_en"] = hora_conservada(publicos, ruta)
    jornada["publicado"] = {
        "extraido_en": publicos["extraido_en"],
        "clubes": {a["club"] for p in publicos["pruebas"] for g in p["grupos"] for a in g["atletas"]},
    }
    _escribir_json(ruta, publicos)

    ruta_indice = dir_jornadas / "index.json"
    indice = []
    if ruta_indice.exists():
        indice = json.loads(ruta_indice.read_text(encoding="utf-8"))
    indice = [e for e in indice if str(e["id"]) != str(jornada["id"])]
    indice.append({k: publicos[k] for k in ("id", "nombre", "lugar", "fecha", "estado", "extraido_en")})
    indice.sort(key=_clave_orden, reverse=True)
    _escribir_json(ruta_indice, indice)
    return publicos


def escribir_especial(evento, dir_web):
    """Añade o actualiza en web/jornadas/index.json un evento con formato especial (sin datos propios).

    La entrada lleva ``especial`` y ``fuente`` (su página en la FAM) para que la web muestre el aviso y el
    enlace. Devuelve True si el índice ha cambiado.
    """
    ruta_indice = Path(dir_web) / "jornadas" / "index.json"
    indice = json.loads(ruta_indice.read_text(encoding="utf-8")) if ruta_indice.exists() else []
    entrada = {"id": str(evento["id"]), "nombre": evento["nombre"], "lugar": evento.get("lugar") or "",
               "fecha": evento["fecha"], "especial": True, "fuente": evento["url"]}
    if entrada in indice:
        return False
    indice = [e for e in indice if str(e["id"]) != entrada["id"]]
    indice.append(entrada)
    indice.sort(key=_clave_orden, reverse=True)
    _escribir_json(ruta_indice, indice)
    return True


# --- retención: solo la última semana -----------------------------------------------------------------

DIAS_RETENCION = 7


def _fecha(texto):
    try:
        return datetime.strptime(texto or "", "%d/%m/%Y")
    except ValueError:
        return None


def jornadas_a_retirar(dir_web, fecha_publicada, dias=DIAS_RETENCION):
    """Ids de las jornadas del índice con fecha `dias` o más días anterior a la publicada.

    Las más recientes o dentro del margen se conservan; una entrada sin fecha válida también
    (no se borra lo que no se sabe datar).
    """
    publicada = _fecha(fecha_publicada)
    ruta_indice = Path(dir_web) / "jornadas" / "index.json"
    if publicada is None or not ruta_indice.exists():
        return []
    limite = publicada - timedelta(days=dias)
    indice = json.loads(ruta_indice.read_text(encoding="utf-8"))
    return [str(e["id"]) for e in indice
            if (f := _fecha(e.get("fecha"))) is not None and f <= limite]


def retirar_jornadas(dir_web, ids):
    """Borra el JSON, el fichero compartible y la entrada del índice de cada jornada.

    Devuelve las rutas de los ficheros retirados, relativas a la carpeta que contiene `web/`
    (con «/»), para poder eliminarlas también del historial de git.
    """
    dir_web = Path(dir_web)
    ids = {str(i) for i in ids}
    if not ids:
        return []
    retirados = []
    for i in sorted(ids):
        for sub, ext in (("jornadas", "json"), ("descargas", "html")):
            ruta = dir_web / sub / f"{i}.{ext}"
            retirados.append(f"{dir_web.name}/{sub}/{i}.{ext}")
            ruta.unlink(missing_ok=True)
    ruta_indice = dir_web / "jornadas" / "index.json"
    if ruta_indice.exists():
        indice = json.loads(ruta_indice.read_text(encoding="utf-8"))
        _escribir_json(ruta_indice, [e for e in indice if str(e["id"]) not in ids])
    return retirados
