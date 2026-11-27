# Design

## Context

Ver `proposal.md` (Why). Lo que condiciona el diseño:

- `python -m fam <url> --publicar` hace cinco cosas: leer la FAM, generar `web/`, retirar jornadas de 7+
  días (con `git filter-repo` y `push --force-with-lease`), `commit` + `push` (Vercel despliega al
  recibir el push) y enviar los avisos por correo.
- Solo la lectura de la FAM exige conexión residencial: la FAM da 403 a los runners de GitHub.
- `correo.json` y `.avisos/enviados.json` no se versionan: viven en la copia local desde la que se
  publica. Publicar desde dos copias reenvía los avisos.
- `--publicar` hace `git push` de **todo** lo que haya en la rama actual, y la limpieza del historial
  hace `reset --hard`, `reflog expire` y `gc` en la copia donde se ejecuta.
- El portátil usa Modern Standby (S0, sin S3): dormido, el runner no es fiable.
- El workflow Tests (`tests.yml`, `ubuntu-latest`) se ejecuta en cada push y no gobierna el despliegue:
  Vercel despliega al recibir el push sin esperar a Tests.

## Goals / Non-Goals

**Goals:**
- Que lanzar una publicación desde el móvil sea: abrir GitHub Mobile, elegir el workflow, escribir un id.
- Cero puertos abiertos y el menor ámbito posible de credenciales.
- Que un lanzamiento remoto nunca publique nada que no sea el estado de `main` más la jornada pedida.

**Non-Goals:**
- Bot de Telegram, Termux en el móvil o un aparato dedicado siempre encendido: se valoraron y se
  dejan fuera. Se retoman si el portátil resulta poco fiable.
- Descubrir automáticamente los ids de jornada o programarlos con cron.
- Cambiar `fam/`: el comando, sus opciones y su salida no cambian.
- Automatizar la configuración de energía de Windows.

## Decisions

### 1. Runner autoalojado + `workflow_dispatch` (frente a Telegram, SSH o túnel)
El portátil ejecuta el runner de GitHub como servicio de Windows con un usuario limitado y una etiqueta
propia (`publicador`). El runner hace *long polling* saliente: no hay puertos entrantes. No añade
servicios de terceros ni tokens de larga duración nuevos, y la autenticación es la cuenta de GitHub con
2FA. Telegram añadiría un tercero y ~60 líneas que mantener; SSH o un túnel expondrían algo.

### 2. Dos jobs: comprobación en runner de GitHub, publicación en el portátil
- **Job `comprobar`** (`ubuntu-latest`): valida las entradas, comprueba que no hay otra ejecución y
  que el disparo es desde `main`. Corre en GitHub, así que **si el portátil está apagado el segundo
  lanzamiento también falla** en vez de quedar en cola (en un runner propio único, el segundo job
  esperaría su turno y `concurrency` tampoco lo haría fallar).
- **Job `publicar`** (`[self-hosted, windows, publicador]`): `needs: comprobar`; hace el trabajo real.

Validar en el job de GitHub deja el portátil sin tocar ante una entrada inválida; el job `publicar`
vuelve a validar el id (barato y por defensa en profundidad).

### 3. Entrada: solo el id, por variable de entorno
`inputs.id` (cadena) con `^[0-9]+$`; `inputs.simular_avisos` y `inputs.sin_avisos` (booleanos). Los
valores se pasan a los pasos con `env:`, **nunca interpolados** (`${{ inputs.id }}`) dentro de `run:`,
para evitar la inyección de comandos. La URL se construye en el paso:
`https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/<id>/index.html`.
Ambos booleanos a la vez falla en `comprobar`, igual que lo haría el CLI.

El workflow **siempre publica**: «simular avisos» equivale a `--publicar --simular-avisos` (publica y
muestra a quién se avisaría). No hay una opción de simulación pura sin publicar.

### 4. Rechazo de lanzamientos simultáneos
En `comprobar`, con el `GITHUB_TOKEN` (`permissions: actions: read`), listar las ejecuciones de este
workflow con estado `in_progress`, `queued`, `waiting` o `pending`, excluyendo `github.run_id`; si hay
alguna, fallar con un mensaje claro. Un lanzamiento simultáneo exacto podría hacer que fallen los dos;
es aceptable (no se espera y se vuelve a lanzar).

### 5. Clon dedicado en el portátil (frente a la carpeta de trabajo o a un checkout nuevo cada vez)
Carpeta fuera de la de trabajo (p. ej. `C:\publicador`), con su propio entorno virtual. Al empezar cada
ejecución: `git fetch origin main` y `git reset --hard origin/main`, sin `git clean -x` (no borra
`correo.json` ni `.avisos/`, que están ignorados), y `pip install -r requirements.txt git-filter-repo`.

*Por qué no la carpeta de trabajo:* `git push` subiría commits locales sin revisar, el código podría
estar a medias, la rama podría no ser `main` y la reescritura del historial (`reset --hard`, `gc`)
ocurriría bajo los pies del desarrollo.
*Por qué no un checkout nuevo en cada ejecución:* habría que inyectar `correo.json` y el registro de
avisos cada vez y cambiar el código para sacar el estado de la carpeta del repo; el clon persistente
es más simple.

### 6. Push con deploy key, no con `GITHUB_TOKEN`
El clon usa un remoto SSH con una **deploy key de escritura** del repo `oianer/atletismo`, guardada para
el usuario limitado del runner. Un push hecho con `GITHUB_TOKEN` no dispara otros workflows, y Tests no
se ejecutaría; con la deploy key sí. Además el ámbito es mínimo (un solo repo). El `push --force-with-lease`
de la limpieza de historial funciona con ella mientras `main` no tenga protección de rama.

### 7. Sin `actions/checkout`
El job `publicar` no clona nada en el área de trabajo del runner: los pasos usan `working-directory` en
el clon dedicado. Así no se persiste ninguna credencial del `GITHUB_TOKEN` ni se duplican datos.

### 8. Tests no cambia
`tests.yml` sigue igual (otro fichero, otro runner). Solo se actualiza el comentario de cabecera, que
dice que se publica «en local». No se añade pytest antes de publicar: el clon está en `main`, que ya
pasó por Tests, y la comprobación de privacidad sigue estando dentro de `publicar()` antes del push.
Como Tests tiene también `workflow_dispatch`, el nuevo workflow se llama **Publicar jornada** para no
confundirlos en la app.

### 9. Endurecimiento
- Repo privado (no usar jamás un runner propio en un repo público); 2FA y bloqueo biométrico en la app.
- Job `comprobar` falla si `github.ref` no es `refs/heads/main`, para no ejecutar un workflow editado
  en otra rama.
- Usuario de Windows limitado para el servicio, sin permisos de administrador.
- `timeout-minutes` en los jobs (la extracción espera 1 s entre peticiones).

### 10. Energía del portátil (manual, documentado)
Enchufado: suspender «nunca» y cerrar la tapa «no hacer nada» (la pantalla puede apagarse); límite de
carga al 80 % con la aplicación del fabricante. No se automatiza.

## Risks / Trade-offs

- **Portátil fuera de casa, apagado o dormido** → el job queda en cola y se ejecuta al volver, pero
  GitHub cancela los jobs que llevan más de ~24 h en cola y mientras tanto un segundo lanzamiento
  falla (por el requisito de un solo lanzamiento). Se documenta cómo cancelar la ejecución pendiente
  desde la app.
- **Ejecución con retraso el día de resultados** → no se pierde nada (`--publicar` lee el estado
  actual de la FAM), pero la web no se actualiza hasta que el portátil responda.
- **Quien escriba en el repo ejecuta código en el portátil** → repo privado, 2FA, usuario limitado,
  deploy key de un solo repo, guarda de rama.
- **El historial de la copia de desarrollo queda obsoleto** tras cada limpieza del historial
  (ahora hecha en el clon dedicado, no en ella) → antes de subir desde la copia de trabajo hay que
  alinearla con el remoto; si se hace `pull --rebase` sin cuidado podría volver a subir jornadas
  retiradas. Se documenta el procedimiento en el README (ya hay un aviso equivalente para «otros
  ordenadores»).
- **Estado de avisos dividido si se publica también a mano desde otra copia** → duplicados; por eso el
  workflow pasa a ser la forma de publicar y se documenta.
- **Las direcciones de los clubes aparecen en el registro de la ejecución** (el comando las imprime al
  enviar y al simular) → solo lo ve quien accede al repo privado; no se cambia `fam/` para ocultarlas.
- **Dependencia de la app GitHub Mobile** para lanzar con entradas → se verifica en la puesta en
  marcha; el fallback es la web de GitHub en el navegador del móvil.

## Migration Plan

1. Crear el clon dedicado y su entorno; copiar `correo.json` y `.avisos/enviados.json` desde la copia
   actual (para no reenviar avisos antiguos).
2. Crear el usuario limitado, la deploy key y el remoto SSH del clon; fijar `user.name`/`user.email` del
   clon.
3. Instalar el runner como servicio con la etiqueta `publicador`.
4. Añadir `publicar.yml` y probarlo con «simular avisos» sobre una jornada ya publicada (ej. 14041): no
   se envía ningún aviso y el único cambio que se publica es la hora de extracción (`extraido_en`).
   *Relanzar una jornada nunca es un no-op:* cada extracción reescribe `extraido_en` con la hora actual
   (`fam/lector.py`), así que `--publicar` siempre ve cambios, hace commit y Vercel despliega. Es el
   comportamiento actual del comando en local; no se cambia aquí.
5. Probar una publicación real con una jornada nueva y comprobar que se dispara Tests y que Vercel
   despliega.
6. Configurar la energía del portátil y documentar en el README.

*Reversión:* detener y eliminar el runner y retirar `publicar.yml`; la publicación local con
`python -m fam <url> --publicar` sigue funcionando (siempre que el estado de avisos se vuelva a
sincronizar con el clon dedicado, copiando `.avisos/enviados.json` de vuelta).
