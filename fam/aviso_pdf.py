"""PDF del aviso de un club (fpdf2, en memoria, fuente base Latin-1)."""

import unicodedata

from fpdf import FPDF

ANCHOS = (22, 118, 40)  # dorsal, nombre, categoría (suman 180 mm: A4 con márgenes de 15 mm)
ALTO_FILA = 7


def latin1(texto):
    """Sustituye lo que no cabe en Latin-1 por su equivalente sin tilde o por '?', sin fallar."""
    salida = []
    for c in str(texto):
        try:
            c.encode("latin-1")
            salida.append(c)
            continue
        except UnicodeEncodeError:
            pass
        base = unicodedata.normalize("NFKD", c)[:1]
        try:
            base.encode("latin-1")
            salida.append(base if base and unicodedata.category(base) != "Mn" else "?")
        except UnicodeEncodeError:
            salida.append("?")
    return "".join(salida)


def _alto_bloque(entrada):
    return ALTO_FILA * (2 + len(entrada["atletas"])) + 4  # títulos + cabecera + filas + hueco


def generar_pdf(contenido):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_compression(False)  # PDF pequeño; así su texto se puede comprobar en los tests
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(True, margin=15)
    pdf.set_title(latin1(f"{contenido['jornada']} - {contenido['club']}"))
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, latin1(contenido["jornada"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 6, latin1(f"{contenido['fecha']} - {contenido['lugar']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, latin1(f"Club: {contenido['club']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for entrada in contenido["pruebas"]:
        if pdf.will_page_break(_alto_bloque(entrada)):
            pdf.add_page()  # una prueba nunca se corta entre dos páginas
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, ALTO_FILA, latin1(f"{entrada['hora']}  {entrada['descripcion']}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, ALTO_FILA, latin1(f"{entrada['grupo']} - {entrada['hora_grupo']}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_fill_color(225, 225, 225)
        for ancho, titulo in zip(ANCHOS, ("Dorsal", "Atleta", "Categoría")):
            pdf.cell(ancho, ALTO_FILA, latin1(titulo), border=1, fill=True)
        pdf.ln(ALTO_FILA)
        pdf.set_font("Helvetica", "", 10)
        for a in entrada["atletas"]:
            for ancho, valor in zip(ANCHOS, (a["dorsal"], a["nombre"], a["categoria"])):
                pdf.cell(ancho, ALTO_FILA, latin1(valor), border=1)
            pdf.ln(ALTO_FILA)
        pdf.ln(4)

    return bytes(pdf.output())
