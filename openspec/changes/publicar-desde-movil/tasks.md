# Tasks

## 1. Preparar el portátil

- [x] 1.1 Crear el clon dedicado (p. ej. `C:\publicador`) desde el remoto, con su entorno virtual, e instalar `pip install -r requirements.txt git-filter-repo`; verificar con `git filter-repo --version` y `python -m pytest -q` ejecutados dentro del clon con el entorno activado.
- [x] 1.2 Copiar `correo.json` y `.avisos/enviados.json` desde la copia de trabajo al clon dedicado; verificar con `git status --ignored` que ambos aparecen como ignorados y con `python -m fam <url-de-una-jornada-ya-avisada> --simular-avisos` (sin `--publicar`) que los clubes ya avisados salen como «ya enviado, sin cambios».
- [x] 1.3 Crear el usuario de Windows limitado para el servicio y darle acceso solo al clon y a Python; verificar con una sesión de ese usuario que puede ejecutar `python -m fam --help` en el clon y que no es administrador.
- [x] 1.4 Crear una deploy key de escritura para `oianer/atletismo`, guardarla para el usuario limitado, cambiar el remoto del clon a SSH y fijar `user.name`/`user.email` del clon; verificar con `git fetch` y con un `git push --dry-run` desde ese usuario.
- [x] 1.5 Instalar el runner de GitHub como servicio con ese usuario y la etiqueta `publicador`; verificar que aparece en línea en *Settings → Actions → Runners* y que sigue en línea tras reiniciar el portátil.
- [ ] 1.6 Configurar la energía del portátil enchufado (suspender: nunca; cerrar tapa: no hacer nada; pantalla puede apagarse) y el límite de carga al 80 % con la aplicación del fabricante; verificar dejando el portátil inactivo con la tapa cerrada 30 minutos y comprobando que el runner sigue en línea.

## 2. Workflow Publicar jornada

- [x] 2.1 Crear `.github/workflows/publicar.yml` con `workflow_dispatch` (entradas `id`, `simular_avisos`, `sin_avisos`), el job `comprobar` en `ubuntu-latest` (id solo dígitos, casillas no simultáneas, ejecución solo desde `main`, rechazo si hay otra ejecución del workflow en curso o en cola, `permissions: actions: read`) y el job `publicar` en `[self-hosted, windows, publicador]` con `needs: comprobar`, que actualiza el clon (`fetch` + `reset --hard origin/main`, sin `clean -x`), instala dependencias y ejecuta `python -m fam <url> --publicar` con las opciones elegidas; los valores de entrada se pasan solo por `env:`. Verificar que el YAML es válido (`actionlint` o abrirlo en GitHub sin errores).
- [x] 2.2 Añadir `tests/test_workflows.py` que compruebe sobre el texto de `publicar.yml` que el único disparador es `workflow_dispatch`, que ningún bloque `run:` contiene `${{ inputs.` y que el job de publicación usa la etiqueta `publicador`; verificar que `pytest` pasa y que falla si se introduce `${{ inputs.id }}` dentro de un `run:`.
- [x] 2.3 Actualizar el comentario de cabecera de `.github/workflows/tests.yml` (ya no se publica «en local» solamente) y el README: sección «Publicar desde el móvil» (qué hace, cómo lanzarlo desde GitHub Mobile con id y casillas, qué esperar en el registro), puesta en marcha del portátil (clon dedicado, estado de avisos, runner, deploy key, energía), el aviso de que publicar a mano desde otra copia divide el estado de avisos, cómo cancelar una ejecución en cola, y el procedimiento para alinear la copia de trabajo con el remoto tras una limpieza de historial; verificar leyendo el README que cada paso se puede seguir tal cual y con `grep -n "en local" .github/workflows/tests.yml README.md` que no quedan menciones desfasadas.

## 3. Pruebas de extremo a extremo

- [x] 3.1 Lanzar el workflow desde la app GitHub Mobile con «simular avisos» sobre una jornada ya publicada (p. ej. 14041); verificar que el registro muestra el resumen, que no se envía ningún correo y que lo único que se publica es la hora de extracción (`extraido_en`: cada extracción la reescribe, así que relanzar una jornada nunca da «Publicar: sin cambios»). Verificado con las ejecuciones 45040892699 y 45041142970; la segunda cambió solo `extraido_en` (commit `43a4bf5`).
- [x] 3.2 Probar las entradas inválidas: id con letras, id vacío y las dos casillas a la vez; verificar que `comprobar` falla en los tres casos sin que el job `publicar` llegue a empezar y sin cambios en el repo.
- [x] 3.3 Lanzar dos ejecuciones seguidas (la segunda mientras la primera sigue en curso); verificar que la segunda falla con el mensaje de «ya hay una publicación en curso» y que la primera termina con normalidad.
- [ ] 3.4 Publicar una jornada nueva real, con avisos si corresponde; verificar que se crea el commit, que se ejecuta Tests sobre ese push, que Vercel despliega producción y que la web muestra la jornada.
- [x] 3.5 Con la copia de trabajo en otra rama y con cambios sin guardar, lanzar una publicación desde el móvil; verificar que no sube nada de esa copia y que la publicación usa el código de `main`.
- [x] 3.6 Con el portátil apagado o con el servicio del runner detenido, lanzar el workflow; verificar que queda en cola sin publicar, que un segundo lanzamiento falla y que, al volver a arrancar el servicio, la ejecución en cola termina. **Verificado:** con el servicio parado `publicar` esperó en cola unos 3 min y terminó en verde al arrancarlo (ejecución 45051445474, intento 2). **No verificado en la práctica:** que un segundo lanzamiento falle *estando otro en cola*; el único intento (45052138056) falló antes por tener las dos casillas marcadas. La usuaria lo da por bueno sin repetir la prueba; se apoya en que `comprobar` cuenta también las ejecuciones `queued` con el mismo código que ya rechazó una ejecución `in_progress` en 3.3.
- [ ] 3.7 Revisar el registro de una ejecución con envío o simulación de avisos; verificar que no aparecen credenciales ni claves y que las direcciones de los clubes solo salen en las líneas `Avisos:`.
- [x] 3.8 Comprobar que GitHub Mobile envía una notificación cuando termina o falla la ejecución; si no la envía, activarla en los ajustes de notificaciones de la app o anotar en el README cómo mirar el resultado.

## Workflow follow-up

- Archivar el cambio cuando una publicación real desde el móvil haya funcionado de extremo a extremo (3.4).
