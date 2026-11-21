# Tasks

## 1. Estructura del proyecto

- [x] 1.1 Crear la estructura `fam/`, `web/`, `historial/`, `tests/fixtures/` y `club.json` con "Atletismo Moralzarzal", y verificar que existen
- [x] 1.2 Añadir `requirements.txt` (requests, beautifulsoup4, pytest) y `.gitignore`, y verificar que `pip install -r requirements.txt` termina sin errores
- [x] 1.3 Guardar como fixtures el índice y `event14.html` de la jornada 14036 (lista de salida) y el índice y `event13.html` de la 14035 (finalizada), y verificar que se abren y contienen `fam-template-version: 2`

## 2. Lector de jornadas FAM (spec: extraccion-jornada-fam)

- [x] 2.1 Validar la URL de entrada (patrón `resultadosDirecto/<id>/index.html`) y verificar con tests que una URL inválida da error sin tocar datos
- [x] 2.2 Leer la cabecera de la jornada (nombre, lugar, fecha) y el listado de pruebas (hora, fecha, descripción, estado, enlace), y verificar con el fixture 14036 que aparecen "Jornada de Menores 6 Gallur" y "Altura Sub 14 Femenino" a las 10:15
- [x] 2.3 Leer los grupos de una prueba con su hora y los atletas, identificando las columnas por cabecera y separando nombre/licencia y categoría/nacimiento, y verificar con el fixture `event14` los grupos A–F y el atleta dorsal 144 con MI 2.95
- [x] 2.4 Leer resultado, puesto e intentos en pruebas finalizadas, y verificar con el fixture 14035 resultado 3.43, puesto 1 e intentos [3.40, 3.43], y que "DNS" (Lorun Sotuzigo Pogaze) se conserva literal con el puesto vacío; añadir como fixture una carrera por series (500m Sub 10 Femenino) y verificar que sus series se leen como grupos
- [x] 2.5 Reparar los caracteres rotos evidentes (`��` entre dos vocales → "ñ") en nombres y clubes antes de cualquier otro uso, informando de cada reparación, y verificar con tests "Carre��o" → "Carreño" y "Mar��a" sin cambios
- [x] 2.6 Hacer que un fallo en una prueba se registre en `omitidas` sin detener las demás y avisar si `fam-template-version` es distinta de 2, y verificar ambos casos con un test que use un HTML alterado
- [x] 2.7 Escribir `web/jornadas/<id>.json` sin licencias y actualizar `web/jornadas/index.json` (más reciente primero), y verificar con un test que el JSON no contiene licencias y que reextraer sustituye la versión anterior
- [x] 2.8 Crear el punto de entrada `python -m fam <url>` con peticiones secuenciales y pausa entre ellas, y verificar ejecutándolo contra la jornada 14036 real
- [x] 2.9 Documentar en `README.md` cómo lanzar la extracción en local, y verificar que el comando documentado funciona tal cual

## 3. Web de consulta (spec: consulta-jornada)

- [x] 3.1 Crear `index.html` y `style.css` adaptados al móvil, y verificar a 360 px de ancho que no hay desplazamiento horizontal
- [x] 3.2 Implementar en `app.js` el selector de jornada y el filtro por club (pruebas ordenadas por hora, solo atletas del club, con grupo, hora, dorsal, categoría, orden/calle y MI), y verificar en el navegador con la jornada 14036
- [x] 3.3 Implementar la búsqueda por nombre (sin distinguir acentos ni mayúsculas) o dorsal, con mensaje cuando no hay resultados, y verificar "tono pogaze", "144" y un texto sin coincidencias
- [x] 3.4 Mostrar resultado y puesto junto a la MI en las pruebas finalizadas, y verificar con la jornada 14035
- [x] 3.5 Añadir la vista por atleta (todas las pruebas de cada atleta ordenadas por hora), y verificar con "Vunuro Lovuvidita Niden" en la jornada 14035
- [x] 3.6 Mostrar el indicador "Mejora MI" (tiempo menor en carreras, marca mayor en concursos, nunca sin MI ni con DNS/DNF/DQ/NM), y verificar con tests de la comparación y con Vunuro Lovuvidita (Longitud) y Renus Murivodir (500m)
- [x] 3.7 Aplicar el tema en tonos rojos compatibles con la FAM, modo claro y oscuro, sin logotipo de la FAM y con el aviso de web no oficial y el enlace a atletismomadrid.com, y verificar ambos modos en el navegador tomando el prototipo como referencia
- [x] 3.8 Añadir `sw.js` y `manifest.json` (caché primero para la estructura, red primero para los JSON), y verificar que, tras una primera carga, la web funciona con el navegador en modo sin conexión
- [x] 3.9 Generar desde Python `web/descargas/<id>.html` con CSS, JS y datos incrustados, enlazarlo desde la web, y verificar que el fichero abierto en local, sin conexión, permite filtrar por club y buscar
- [x] 3.10 Añadir un test que compruebe que ningún fichero de `web/` contiene licencias ni datos del historial
- [x] 3.11 Documentar en `README.md` el uso de la web y del fichero compartible, y verificar el texto con la web real

- [x] 3.12 Quitar el club preseleccionado de la web: eliminar la `<meta name="club">` y el uso de `clubes[0]`, resolver el club con enlace, luego recuerdo del dispositivo y, si no hay ninguno, la opción "Elige un club…" con su mensaje; regenerar `web/descargas/`; y verificar con un test de `seleccionar` sin club y, en el navegador, la primera carga sin club, la carga con club recordado, la carga con un recordado que no participa y la carga con `#club=...`

## 4. Historial de resultados (spec: historial-resultados)

- [x] 4.1 Cargar `club.json` con varios nombres del club, compararlos normalizados y listar en el log los clubes de la jornada que se parecen al configurado, y verificar con tests las variantes "Atletismo Moralzarzal" / "ATLETISMO MORALZARZAL" / "At. Moralzarzal"
- [x] 4.2 Calcular `id_atleta` (nombre normalizado + fecha de nacimiento) y la temporada (año natural: empieza el 1 de enero), y verificar con tests el caso de acentos distintos y el de cambio de temporada
- [x] 4.3 Escribir `historial/resultados.csv` (separador `;`, UTF-8 con BOM) con las entradas de las pruebas finalizadas del club, sustituyendo las de la jornada si ya existían, y verificar con tests que no hay duplicados y que una jornada sin resultados no lo modifica
- [x] 4.4 Abrir el CSV generado con el fixture 14035 en Excel, y verificar que se ve una fila por resultado con acentos correctos
- [x] 4.5 Documentar en `README.md` el formato del historial y `club.json`, y verificar que la documentación coincide con el fichero generado

## 5. Automatización y publicación

- [x] 5.1 Añadir `python -m fam <url> --publicar` (comprobación de privacidad de `web/`, commit único solo si hay cambios y push) y el workflow `.github/workflows/tests.yml` (tests en cada push), y verificar publicando la jornada 14036 y que el workflow pasa en GitHub
- [x] 5.2 Conectar Netlify al repo privado con `web/` como carpeta publicada y sin build, y verificar que la URL publicada muestra la jornada y que `historial/resultados.csv` no es accesible
- [x] 5.3 Documentar en `README.md` la puesta en marcha (repo, Netlify, `club.json`) y cómo publicar una jornada desde el ordenador, y verificar siguiendo los pasos

## 6. Verificación de extremo a extremo

- [ ] 6.1 Con una jornada real: publicarla con `--publicar` antes de la jornada, abrir la web en el móvil, desactivar la conexión y comprobar que se consulta; después, relanzar con la misma URL al terminar y comprobar que la web muestra los resultados y que el historial recibe las filas del club sin duplicados
- [x] 6.2 Probar el lector con al menos dos jornadas más de distinto tipo (con carreras con calles y, si es posible, relevos o varias fases), y verificar que las pruebas que no se pueden leer aparecen en `omitidas` sin romper la ejecución

## Workflow follow-up

- Archivar el cambio cuando la verificación de extremo a extremo esté completa.
