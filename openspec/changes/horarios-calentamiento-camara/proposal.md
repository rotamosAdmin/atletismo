# Proposal

## Why

La FAM publica, junto a cada jornada, un PDF «Reglamento y horario» con algo que la web de resultados
no muestra: para cada serie o grupo, la hora de **acceso a la zona de calentamiento**, la **cámara de
llamadas** (hora límite para estar listo) y el **acceso a pista**, además del **inicio**. Es lo que
un atleta, o quien lo acompaña, necesita el día de la competición, y hoy hay que abrir el PDF y
buscar la fila a mano. El PDF ya está enlazado desde el índice de cada jornada, de modo que se puede
recoger de forma automática y mostrarlo junto a cada atleta en la web, en el correo y en el PDF del aviso.

## What Changes

- Al extraer una jornada se lee el enlace «Reglamento y horario» del índice, se descarga el PDF y se
  leen las horas de calentamiento, cámara y pista de cada serie o grupo. La hora de inicio sigue siendo
  la que ya publica la FAM en la página de la prueba.
- Cada fila del PDF se asigna a un grupo por `(descripción de la prueba, nombre del grupo)`, y solo se
  acepta si su hora de inicio **coincide** con la del grupo. Si no coincide, o la celda del PDF es
  ambigua (por ejemplo, dos horas de calentamiento en la misma celda), **no se muestran horarios de
  ese grupo** y se avisa en la salida, destacando los grupos del club propio.
- La **web** muestra bajo cada grupo (vista por hora) y bajo cada prueba del atleta (vista por
  atleta) una tira con Calentamiento, Cámara, Pista e Inicio. Un grupo sin identificar muestra
  «Horarios específicos no disponibles».
- El **aviso por correo** (HTML, texto plano y PDF adjunto) incluye la misma tira y la misma marca de
  «Horarios específicos no disponibles». Los horarios forman parte del contenido que decide si hay
  que reenviar: si el PDF de la FAM se corrige, la siguiente ejecución actualiza la web y reenvía el
  aviso completo.
- Si el PDF **no se puede leer** (descarga fallida, 404, plantilla desconocida), la jornada se publica
  igualmente sin horarios y web, correo y PDF muestran arriba «Error conectando con la Federación,
  recomendada verificación manual». Esto incluye el aviso a los clubes, aunque ya hubieran recibido
  uno con horarios: prima que sepan que deben verificar a mano.
- Además, ante ese fallo se envía un **correo al servicio técnico** (direcciones en `correo.json`,
  fuera de la web) para que verifique si ha cambiado la integración con la Federación. Se envía una
  vez por jornada y error, sin datos de atletas, y no en simulación ni con «sin avisos».
- Solo se reconoce la plantilla de la FAM con cuatro columnas de hora (calentamiento, cámara, pista,
  inicio). Otras plantillas, como la de organizadores externos con solo «Acceso» e «Inicio», se tratan
  como PDF no legible.
- **Fuera de alcance**: las notas del PDF («Tabla 2m», «2 intentos», «Sin mejora»), el nombre del
  foso o zona y cualquier otro dato del reglamento.

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
- `extraccion-jornada-fam`: requisitos nuevos de lectura del horario del PDF, validación contra la
  hora de inicio de la FAM, informe de los grupos identificados y tolerancia a fallos del PDF.
- `consulta-jornada`: requisitos nuevos para mostrar los horarios (vista por hora y por atleta) y
  las marcas de «no disponibles» y de error. Los requisitos existentes no cambian.
- `aviso-por-email`: requisitos nuevos para los horarios y las marcas en el PDF y el correo, y para el
  aviso al servicio técnico; `Un solo aviso por jornada y club` modificado (reenvío si cambian los
  horarios o si el aviso pasa a llevar, o a dejar de llevar, el error de lectura).

## Impact

- **Código**: nuevo módulo de lectura del PDF (`fam/horarios.py`), `fam/lector.py` (enlace del PDF
  y descarga binaria), `fam/__main__.py` (resumen y avisos de la salida), `fam/salida.py` (campos
  públicos), `fam/avisos.py` y `fam/aviso_pdf.py` (contenido, correo, PDF y aviso técnico),
  `fam/correo.py` (campo opcional `soporte` de `correo.json`), `correo.ejemplo.json`, `web/app.js` y
  `web/style.css` (tira y marcas).
- **Dependencia nueva**: `pdfplumber` en `requirements.txt` (la instalan el CI de tests y el
  publicador del portátil). Añade peso al entorno, pero solo se usa al extraer.
- **Tests**: PDFs de ejemplo recortados como fixtures (la jornada 14042 y la de menores 14038, para
  celdas combinadas, páginas de continuación y la celda ambigua) y lógica pura en `tests/web.test.js`.
- **Sin impacto**: retención de datos y purga del historial (el PDF no contiene datos personales),
  hosting, `vercel.json`, `sw.js` y `manifest.json`. Como `web/app.js` cambia, se despliega en
  producción al publicar.
- **Límite conocido**: la FAM bloquea las IPs de GitHub Actions, también para el PDF, que se descarga
  desde el mismo servidor. Se mantiene el modelo actual: la extracción se ejecuta en el portátil.
