"""PDF del aviso de un club (fpdf2, en memoria, fuente base Latin-1)."""

import unicodedata

from fpdf import FPDF

from .avisos import (
    aviso_error_horarios, hora_destacada, marca_horarios, nota_hora_prueba, texto_horarios, texto_mi,
    texto_posicion,
)

# dorsal, atleta, categoría, calle/orden, MI (suman 180 mm: A4 con márgenes de 15 mm)
ANCHOS = (16, 72, 18, 38, 36)
ALTO_FILA = 5.5
HUECO = 3  # tras cada prueba
ALTO_SEPARADOR = 3  # línea entre pruebas y hueco por debajo (el de encima es el HUECO de la prueba anterior)
LETRA_PRUEBA, LETRA_GRUPO, LETRA_TABLA = 11, 9.5, 9  # puntos: título de la prueba, sus líneas y la tabla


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


def _ajustar(pdf, texto, ancho):
    """Recorta el texto para que quepa en una celda de ese ancho (mm) con la fuente actual."""
    texto = latin1(texto)
    disponible = ancho - 2 * pdf.c_margin
    while texto and pdf.get_string_width(texto) > disponible:
        texto = texto[:-1]
    return texto


def _alto_bloque(contenido, entrada, separador=False):
    lineas_titulo = 2 + (1 if nota_hora_prueba(entrada) else 0)  # prueba, grupo y nota de hora
    if texto_horarios(entrada) or marca_horarios(contenido, entrada):
        lineas_titulo += 1  # horarios del grupo o marca de «no disponibles»
    alto = ALTO_FILA * (lineas_titulo + 1 + len(entrada["atletas"])) + HUECO  # + cabecera, filas y hueco
    return alto + (ALTO_SEPARADOR if separador else 0)


def _separador(pdf):
    """Línea gris fina a todo el ancho: separa una prueba de la anterior, también en blanco y negro."""
    y = pdf.get_y()
    pdf.set_draw_color(150, 150, 150)
    pdf.set_line_width(0.3)
    pdf.line(pdf.l_margin, y, pdf.l_margin + pdf.epw, y)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.ln(ALTO_SEPARADOR)


def _marca(pdf, texto, borde=0.2):
    """Recuadro gris con borde y «(!)» en negrita: se distingue también impreso en blanco y negro.

    El texto ocupa las líneas que necesite; el «(!)» queda junto a la primera.
    """
    pdf.set_fill_color(238, 238, 238)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(borde)
    pdf.set_font("Helvetica", "B", LETRA_TABLA)
    ancho_signo = pdf.get_string_width("(!) ") + 2 * pdf.c_margin
    pdf.set_font("Helvetica", "", LETRA_TABLA)
    ancho = pdf.epw - ancho_signo
    lineas = pdf.multi_cell(ancho, ALTO_FILA, latin1(texto), align="L", dry_run=True, output="LINES")
    alto = ALTO_FILA if len(lineas) == 1 else 4.5  # varias líneas, más juntas
    x, y = pdf.get_x(), pdf.get_y()
    pdf.cell(ancho_signo, alto * len(lineas), "", border="LTB", fill=True)
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", LETRA_TABLA)
    pdf.cell(ancho_signo, alto, "(!)")
    pdf.set_font("Helvetica", "", LETRA_TABLA)
    pdf.multi_cell(ancho, alto, latin1(texto), border="RTB", align="L", fill=True,
                   new_x="LMARGIN", new_y="NEXT")
    pdf.set_line_width(0.2)


class AvisoPDF(FPDF):
    """A4 con pie «Página X de N» en todas las páginas y cabecera de la competición desde la segunda."""

    def __init__(self, contenido):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.contenido = contenido
        self.alias_nb_pages()

    def header(self):
        if self.page_no() == 1:
            return  # la primera página ya lleva el título completo
        c = self.contenido
        self.set_font("Helvetica", "", 9)
        self.set_text_color(90, 90, 90)
        self.cell(0, 6, latin1(f"{c['jornada']} {c['fecha']} Club: {c['club']}"), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(90, 90, 90)
        self.cell(0, 6, latin1(f"Página {self.page_no()} de {{nb}}"), align="C")
        self.set_text_color(0, 0, 0)


def generar_pdf(contenido):
    pdf = AvisoPDF(contenido)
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
    if contenido.get("datos"):
        pdf.cell(0, 6, latin1(contenido["datos"]), new_x="LMARGIN", new_y="NEXT")
    if aviso_error_horarios(contenido):
        _marca(pdf, aviso_error_horarios(contenido), borde=0.5)
    pdf.ln(4)

    pagina_anterior = None  # página de la prueba anterior
    for entrada in contenido["pruebas"]:
        separador = pagina_anterior == pdf.page_no()
        if pdf.will_page_break(_alto_bloque(contenido, entrada, separador)):
            pdf.add_page()  # una prueba nunca se corta entre dos páginas
            separador = False  # la primera prueba de la página no lleva línea
        if separador:
            _separador(pdf)
        pagina_anterior = pdf.page_no()
        pdf.set_font("Helvetica", "B", LETRA_PRUEBA)
        pdf.cell(0, ALTO_FILA, latin1(f"{hora_destacada(entrada)}  {entrada['descripcion']}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", LETRA_GRUPO)
        pdf.cell(0, ALTO_FILA, latin1(f"{entrada['grupo']} - {entrada['hora_grupo']}"),
                 new_x="LMARGIN", new_y="NEXT")
        nota = nota_hora_prueba(entrada)
        if nota:
            pdf.cell(0, ALTO_FILA, latin1(nota), new_x="LMARGIN", new_y="NEXT")
        horarios = texto_horarios(entrada)
        marca = marca_horarios(contenido, entrada)
        if horarios:
            pdf.cell(0, ALTO_FILA, latin1(horarios), new_x="LMARGIN", new_y="NEXT")
        elif marca:
            _marca(pdf, marca)
        pdf.set_font("Helvetica", "B", LETRA_TABLA)
        pdf.set_fill_color(225, 225, 225)
        for ancho, titulo in zip(ANCHOS, ("Dorsal", "Atleta", "Cat.", "Calle/Orden", "MI")):
            pdf.cell(ancho, ALTO_FILA, latin1(titulo), border=1, fill=True)
        pdf.ln(ALTO_FILA)
        pdf.set_font("Helvetica", "", LETRA_TABLA)
        for a in entrada["atletas"]:
            valores = (a["dorsal"], a["nombre"], a["categoria"], texto_posicion(a), texto_mi(a))
            for ancho, valor in zip(ANCHOS, valores):
                pdf.cell(ancho, ALTO_FILA, _ajustar(pdf, valor, ancho), border=1)
            pdf.ln(ALTO_FILA)
        pdf.ln(HUECO)

    return bytes(pdf.output())
