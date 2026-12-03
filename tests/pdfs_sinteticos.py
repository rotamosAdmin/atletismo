"""PDFs de horarios sintéticos (fpdf2) con la misma estructura de líneas que los de la FAM.

Sirven para los casos que los PDFs reales no cubren: plantilla de «Acceso» e «Inicio», celdas ambiguas
forzadas y horas fuera de orden. Todas las medidas están en puntos, con el origen arriba a la izquierda.
"""

from fpdf import FPDF

ALTO = 18

# columna -> (x0, x1) de la plantilla de cuatro horas de la FAM
CUATRO = {"calentamiento": (26, 89), "camara": (89, 139), "pista": (139, 189), "inicio": (189, 239),
          "prueba": (239, 419), "serie": (419, 469)}
# plantilla de organizadores externos: solo «Acceso» e «Inicio»
DOS = {"acceso": (83, 133), "inicio": (133, 183), "prueba": (183, 363), "serie": (363, 413)}

CABECERAS_CUATRO = [
    (30, 171, "Acceso Zona"), (52, 180, "de"), (30, 189, "Calentamiento"),
    (92, 171, "Cámara"), (108, 180, "de"), (92, 189, "Llamadas"),
    (142, 177, "Acceso a"), (155, 186, "Pista"),
    (192, 180, "Inicio"), (243, 180, "Prueba"), (423, 180, "Serie"),
]
# cabecera de la convocatoria de 14058: etiquetas en dos líneas, con «Inicio» más arriba que «Prueba»
CABECERAS_DOS_LINEAS = [
    (30, 180, "Calentamiento"),
    (92, 175, "Cámara"), (92, 184, "Llamadas"),
    (142, 175, "Acceso"), (142, 184, "pista"),
    (192, 175, "Inicio"), (192, 184, "prueba"),
    (243, 180, "Prueba"), (423, 180, "Serie"),
]
CABECERAS_DOS = [(86, 180, "Acceso"), (136, 180, "Inicio"), (187, 180, "Prueba"), (367, 180, "Serie")]

# plantilla sin ninguno de los dos juegos de columnas: solo «Inicio»
SOLO_INICIO = {"inicio": (133, 183), "prueba": (183, 363), "serie": (363, 413)}
PLANTILLAS = {"cuatro": (CUATRO, CABECERAS_CUATRO), "dos": (DOS, CABECERAS_DOS),
              "dos_lineas": (CUATRO, CABECERAS_DOS_LINEAS),
              "inicio": (SOLO_INICIO, CABECERAS_DOS[1:])}


def fila(grupo, horas, pruebas):
    """Una fila (celda de horas y de serie combinada) para varias pruebas, que comparten ``horas``.

    ``horas`` es ``{columna: [valores]}``; una lista de dos valores simula una celda ambigua.
    """
    return {"grupo": grupo, "horas": horas, "pruebas": list(pruebas)}


def bloque(plantilla, filas, y=180):
    return {"plantilla": plantilla, "filas": filas, "y": y}


def _linea_columna(pdf, columna, ys):
    for y in ys:
        pdf.line(columna[0], y, columna[1], y)


def pdf_horarios(paginas, portada=()):
    """``paginas``: lista de páginas; cada una, lista de bloques (``bloque(...)``).

    ``portada``: líneas de texto en la cabecera de la primera página (p. ej. «DÍA: 28/11/2026»).
    """
    pdf = FPDF(unit="pt", format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_font("Helvetica", size=8)
    for numero, bloques in enumerate(paginas):
        pdf.add_page()
        if numero == 0:
            for i, texto in enumerate(portada):
                pdf.text(40, 40 + 14 * i, texto)
        for b in bloques:
            columnas, cabeceras = PLANTILLAS[b["plantilla"]]
            for x, y, texto in cabeceras:
                pdf.text(x, y + b["y"] - 180, texto)
            y = b["y"] + 23
            for f in b["filas"]:
                alto = ALTO * max(1, len(f["pruebas"]))
                for nombre, columna in columnas.items():
                    if nombre == "prueba":
                        _linea_columna(pdf, columna, [y + ALTO * i for i in range(len(f["pruebas"]) + 1)])
                    else:
                        _linea_columna(pdf, columna, [y, y + alto])
                for i, texto in enumerate(f["pruebas"]):
                    pdf.text(columnas["prueba"][0] + 4, y + ALTO * i + 12, texto)
                pdf.text(columnas["serie"][0] + 4, y + alto / 2 + 3, f["grupo"])
                for nombre, valores in f["horas"].items():
                    if nombre not in columnas:
                        continue
                    for j, v in enumerate(valores):
                        # varios valores en la misma celda: uno bajo otro, dentro de ella
                        yy = y + alto / 2 + 3 if len(valores) == 1 else y + 7 + 8 * j
                        pdf.text(columnas[nombre][0] + 4, yy, v)
                y += alto
    return bytes(pdf.output())
