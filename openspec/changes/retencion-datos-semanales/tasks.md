# Tasks

## 1. Eliminar el historial de resultados

- [x] 1.1 Mover a `tests/test_club.py` los tests de `Club` que hay en `tests/test_historial.py` (variantes del nombre, clubes parecidos y `Club.cargar`); borrar `fam/historial.py`, `tests/test_historial.py` y `historial/`; quitar de `fam/__main__.py` la importación, la llamada y la línea «Historial: …» del resumen; verificar con `python -m pytest` en verde y con una extracción de prueba (`--raiz` sobre una carpeta temporal) que no se crea `historial/`.
- [x] 1.2 Cambiar `publicar` para que haga `git add web` (ya no `historial`) y actualizar `problemas_privacidad` en `fam/salida.py` (sin la búsqueda de `id_atleta` ni de ficheros `.csv`; se mantienen licencias y ficheros privados), con su test en `tests/test_salida.py` y `tests/test_web.py`; verificar con `python -m pytest`.
- [x] 1.3 Quitar las referencias al historial del `README.md` (esquema, sección «Historial de resultados», `club.json` explicado solo para los avisos de nombres parecidos, «La web solo muestra…») y de `.github/workflows/tests.yml`; verificar con `grep -ri historial README.md .github` sin resultados y con la lectura del README.

## 2. Retirada de jornadas antiguas

- [x] 2.1 Añadir en `fam/salida.py` una función que, dada la fecha de la jornada publicada, devuelva las jornadas del índice con fecha 7 o más días anterior, y otra que las retire (JSON, fichero compartible y entrada del índice); verificar con tests: mismo fin de semana (21 y 22 con publicada 22: no se retira nada), semana siguiente (publicada 28: se retira la del 21 y no la del 22), jornada antigua publicada con una posterior guardada (la posterior se conserva), y ficheros y índice sin la jornada retirada.
- [x] 2.2 Integrar la retirada en `publicar` de `fam/__main__.py` (solo con `--publicar`, antes del commit) y mostrar en el resumen las jornadas retiradas; verificar con un test sobre un repo temporal con remoto local y con una ejecución con `--raiz` temporal que la extracción sin `--publicar` no borra nada.

## 3. Reescritura segura del historial de git

- [x] 3.1 Implementar en `fam/` (módulo nuevo o en `__main__.py`) las comprobaciones previas: `git filter-repo` instalado, sin cambios sin guardar fuera de `web/`, `git fetch` y remoto sin commits que falten en el local; cada fallo detiene la publicación indicando el motivo y sin tocar nada; verificar con tests en repos temporales que cubren los dos escenarios de «Reescritura del historial segura» y la falta de la herramienta.
- [x] 3.2 Implementar la reescritura según el diseño (commit normal, clon temporal con `filter-repo --invert-paths`, `fetch` del clon, `push --force-with-lease` con el SHA remoto esperado, y `reset --hard`, `reflog expire` y `gc --prune=now` solo tras el push); verificar con un test de extremo a extremo en repos temporales (un remoto `--bare` local) que, tras publicar una jornada que retira otra, el nombre de un atleta de la retirada no aparece en `git log --all -p` ni en el remoto, y que sin jornadas que retirar solo hay commit y push normales.
- [x] 3.3 Verificar el comportamiento ante fallos: un test en el que el push es rechazado (el remoto avanza entre la comprobación y el push) comprueba que el repo real conserva su historial anterior, solo con el commit normal añadido, y que no se pierde ningún dato nuevo.
- [x] 3.4 Documentar en el README la retención de la última semana, el requisito `pip install git-filter-repo`, que otros ordenadores deben volver a clonar tras una reescritura, que no hay que mantener otras ramas con datos y que hay que borrar los despliegues antiguos de Vercel; verificar que cada afirmación coincide con 2.2 y 3.2.

## 4. Datos de ejemplo ficticios

- [x] 4.1 Escribir, fuera del repo (en la carpeta temporal), un script que lea los HTML de `tests/fixtures/` con `fam.lector`, genere la tabla real → ficticio (nombres, fechas de nacimiento, dorsales y licencias) y la use para regenerar los HTML manteniendo su estructura y los casos que prueban los tests; verificar que los nuevos ficheros se leen con el lector sin errores y que ningún nombre ni licencia original queda en ellos.
- [x] 4.2 Aplicar la misma tabla a `tests/*.py`, `tests/web.test.js`, `README.md`, `openspec/specs/` y `openspec/changes/archive/` y ajustar los resultados esperados; verificar con `python -m pytest` y `node --test tests/web.test.js` en verde y con una búsqueda de los nombres reales (con la tabla, sin guardarla en el repo) que no encuentra nada en el árbol de trabajo.

## 5. Purga inicial del repo y limpieza externa

- [x] 5.1 Crear una copia de seguridad del repo (`git bundle create` fuera de la carpeta del proyecto) y, en una copia de trabajo, ejecutar `git filter-repo` para eliminar `historial/` y `tests/fixtures/` (versiones antiguas) de todo el historial, y también `web/jornadas/` y `web/descargas/` si ya se aplicó `alcance-club-configurable` (sus versiones con todos los clubes), y sustituir los nombres reales con la misma tabla (`--replace-text`); verificar en esa copia que `git log --all -p` no contiene nombres reales ni `historial/resultados.csv`.
- [x] 5.2 Subir la copia purgada a `origin` con `--force-with-lease` y borrar la rama remota y la local `migrar-hosting-vercel`; verificar que `git ls-remote origin` solo muestra `main` y que un clon nuevo no contiene nombres reales en ningún commit. **Pide confirmación antes de este paso: es irreversible.**
- [x] 5.3 Solicitar a GitHub Support la recolección de objetos huérfanos y la eliminación de vistas en caché del repo `oianer/atletismo`; verificar guardando la confirmación del ticket (no es automatizable).
- [x] 5.4 En Vercel, borrar los despliegues anteriores a la purga, comprobar si el plan permite acortar su retención y aplicarlo; verificar en el panel del proyecto que solo queda el despliegue de producción vigente y que `https://atletismofam.vercel.app` sigue sirviendo las jornadas.
- [x] 5.5 Destruir la copia de seguridad y la tabla real → ficticio una vez comprobado todo lo anterior; verificar que no quedan en el equipo.

## 6. Verificación final

- [x] 6.1 Ejecutar `python -m pytest` y `node --test tests/web.test.js`, y una publicación real con `--publicar` de una jornada de la semana; verificar que Vercel despliega, que el selector lista solo las jornadas de la última semana y que no hay historial de resultados.

## Workflow follow-up

- Archivar el cambio cuando la purga esté verificada; al archivar, `historial-resultados` desaparece de `openspec/specs/` y se crea `retencion-datos-jornada`.
- Actualizar la memoria del proyecto: el objetivo ya no incluye guardar resultados entre jornadas.
