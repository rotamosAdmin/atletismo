"""Historial privado de resultados del club (historial/resultados.csv)."""

import csv
from datetime import datetime
from pathlib import Path

from .salida import es_finalizada
from .texto import normalizar

COLUMNAS = [
    "fecha", "temporada", "jornada", "jornada_nombre", "evento", "prueba", "grupo",
    "id_atleta", "nombre", "nacimiento", "categoria", "dorsal", "licencia", "club",
    "mi", "resultado", "puesto", "intentos",
]
SEPARADOR = ";"
SEPARADOR_INTENTOS = " / "


def id_atleta(nombre, nacimiento):
    return f"{normalizar(nombre)}|{nacimiento}"


def temporada(fecha):
    """La temporada coincide con el año natural de la fecha (dd/mm/aaaa)."""
    return str(datetime.strptime(fecha, "%d/%m/%Y").year)


def filas_jornada(jornada, club):
    """Una fila por atleta del club y prueba finalizada."""
    filas = []
    for p in jornada["pruebas"]:
        if not es_finalizada(p):
            continue
        for g in p["grupos"]:
            for a in g["atletas"]:
                if not club.es_propio(a["club"]):
                    continue
                fecha = g["fecha"] or p["fecha"] or jornada["fecha"]
                filas.append({
                    "fecha": fecha,
                    "temporada": temporada(fecha),
                    "jornada": jornada["id"],
                    "jornada_nombre": jornada["nombre"],
                    "evento": p["evento"],
                    "prueba": p["descripcion"],
                    "grupo": g["nombre"],
                    "id_atleta": id_atleta(a["nombre"], a["nacimiento"]),
                    "nombre": a["nombre"],
                    "nacimiento": a["nacimiento"],
                    "categoria": a["categoria"],
                    "dorsal": a["dorsal"],
                    "licencia": a.get("licencia", ""),
                    "club": a["club"],
                    "mi": a["mi"],
                    "resultado": a["resultado"],
                    "puesto": a["puesto"],
                    "intentos": SEPARADOR_INTENTOS.join(a["intentos"]),
                })
    return filas


def leer(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=SEPARADOR))


def actualizar(jornada, club, ruta):
    """Sustituye en el CSV las filas de la jornada por las nuevas.

    Devuelve el número de filas escritas para la jornada, o None si no se ha modificado
    (jornada sin pruebas finalizadas del club).
    """
    nuevas = filas_jornada(jornada, club)
    if not nuevas:
        return None
    ruta = Path(ruta)
    existentes = [f for f in leer(ruta) if f.get("jornada") != str(jornada["id"])]
    vistas, unicas = set(), []
    for f in nuevas:  # clave de fila: (jornada, evento, id_atleta)
        clave = (f["jornada"], f["evento"], f["id_atleta"])
        if clave not in vistas:
            vistas.add(clave)
            unicas.append(f)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=SEPARADOR, extrasaction="ignore")
        w.writeheader()
        w.writerows(existentes + unicas)
    return len(unicas)
