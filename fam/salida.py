"""Escritura de los datos públicos de la web (sin licencias ni historial)."""

import json
import re
from datetime import datetime
from pathlib import Path

# Licencias FAM: "M12345" o "M-1234567-A-T-s"
PATRON_LICENCIA = re.compile(r"\bM-?\d{5,7}(?:-[A-Z]-[A-Z]-s)?\b")

# Ficheros privados del aviso por correo (direcciones de terceros y credenciales)
FICHEROS_PRIVADOS = {"avisos.json", "correo.json"}


def problemas_privacidad(dir_web):
    """Lista de problemas si algún fichero publicado contiene licencias o datos del historial."""
    problemas = []
    for f in sorted(Path(dir_web).rglob("*")):
        if not f.is_file():
            continue
        if f.name in FICHEROS_PRIVADOS:
            problemas.append(f"{f}: fichero privado del aviso por correo")
            continue
        if f.suffix == ".csv" or "historial" in f.parts:
            problemas.append(f"{f}: parece un fichero del historial")
            continue
        if f.suffix in {".html", ".json", ".js", ".css", ".svg"}:
            texto = f.read_text(encoding="utf-8")
            if PATRON_LICENCIA.search(texto) or '"licencia"' in texto:
                problemas.append(f"{f}: contiene una licencia")
            if "id_atleta" in texto:
                problemas.append(f"{f}: contiene datos del historial")
    return problemas

CAMPOS_ATLETA_PUBLICOS = (
    "orden", "calle", "dorsal", "nombre", "categoria", "nacimiento",
    "club", "mi", "resultado", "puesto", "intentos",
)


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


def datos_publicos(jornada):
    """Copia de la jornada solo con los campos publicables (nunca la licencia)."""
    return {
        "id": jornada["id"],
        "nombre": jornada["nombre"],
        "lugar": jornada["lugar"],
        "fecha": jornada["fecha"],
        "estado": estado_jornada(jornada),
        "extraido_en": jornada["extraido_en"],
        "fuente": jornada.get("url", ""),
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


def escribir_jornada(jornada, dir_web):
    """Escribe web/jornadas/<id>.json y actualiza web/jornadas/index.json."""
    dir_jornadas = Path(dir_web) / "jornadas"
    publicos = datos_publicos(jornada)
    _escribir_json(dir_jornadas / f"{jornada['id']}.json", publicos)

    ruta_indice = dir_jornadas / "index.json"
    indice = []
    if ruta_indice.exists():
        indice = json.loads(ruta_indice.read_text(encoding="utf-8"))
    indice = [e for e in indice if str(e["id"]) != str(jornada["id"])]
    indice.append({k: publicos[k] for k in ("id", "nombre", "lugar", "fecha", "estado", "extraido_en")})
    indice.sort(key=_clave_orden, reverse=True)
    _escribir_json(ruta_indice, indice)
    return publicos
