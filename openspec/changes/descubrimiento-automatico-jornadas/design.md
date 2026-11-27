# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo comprobado el 27/11/2026 y lo que condiciona el diseño:

- La portada (`https://www.atletismomadrid.com/`) tiene
  `<h2>Result. en Directo</h2><div class='compt_circu_principal'><ul><li>28.11 - <a href='images/stories/ficheros/eventos/resultadosDirecto/<id>/index.html'>Nombre</a> - Sede</li>…`.
  La fecha no lleva año y la lista conserva jornadas pasadas (el 27/11 aún salían las del 21/11).
- Para la 14268 la lista decía 28.11 (correcto) y su índice 02/12/2026.
- Los índices envían `Last-Modified` pero no `ETag` y respondieron 200 a una petición condicional, y las
  pruebas se suben por separado: para detectar cambios hay que releer la jornada.
- `robots.txt` no veta `resultadosDirecto` al agente genérico (sí a algunos buscadores).
- La FAM da 403 a los runners de GitHub; la lectura se hace desde el portátil.
- `--publicar` exige un árbol limpio fuera de `web/` y un remoto no adelantado, y puede reescribir el
  historial. La retención es relativa a la fecha de la jornada publicada.
- `publicar.yml` actualiza el clon `C:\publicador` con `git reset --hard` y `git clean -fd` antes de ejecutar:
  haría lo mismo bajo los pies de una pasada en curso.
- `correo.json` y `.avisos/` viven solo en ese clon.

## Goals / Non-Goals

**Goals:**
- Que las decisiones (qué leer, qué aplazar, qué retener) sean funciones puras con el reloj inyectado.
- Reutilizar sin duplicar la extracción, la publicación y los avisos existentes.

**Non-Goals:**
- Lanzar pasadas desde GitHub o la nube, o intentar sortear el 403.
- Avisar de que el portátil está apagado.
- Detectar cambios sin releer la jornada.
- Pasadas de lunes a miércoles.

## Decisions

### 1. Programador de tareas de Windows
Frente a un `schedule` de GitHub Actions: ambos necesitan el portátil encendido y GitHub omite o retrasa
ejecuciones programadas con frecuencia. Un cron en la nube queda descartado por el 403.

### 2. Un modo más de la línea de órdenes
`python -m fam --descubrir [--programado] [--publicar] [--simular-avisos]`; `url` pasa a ser opcional y
excluyente con `--descubrir`. `--programado` aplica el horario y la frecuencia; sin él se leen todas las
jornadas en seguimiento. La lectura de la portada (HTML → id, URL, fecha de la lista) es una función pura; el
año es el que deja la fecha más cerca de hoy.

### 3. Primero leer todo, luego decidir, luego escribir
La pasada lee las jornadas que tocan, en orden de fecha, decide cuáles se retienen o aplazan y solo entonces
escribe en `web/`. Después, una única llamada a `publicar` (mensaje
`Actualización automática: <ids>`, con la fecha más reciente de las jornadas con datos) y, si va bien,
avisos a clubes y servicio técnico por jornada. El preselector es la fecha de la lista o la guardada; la
decisión final usa la fecha leída.

### 4. Horizonte en lugar de cambiar la retención
Sea `m` la fecha más antigua, de ayer en adelante, entre las jornadas guardadas y las leídas con datos. No se
publican las de fecha `≥ m + 7`. Como la retención retira las de fecha `≤ publicada − 7`, ninguna en
seguimiento puede retirarse y no hay bucle de retirar y volver a publicar. Si alguien publica a mano una
lejana y retira una pendiente, la pasada siguiente recupera la pendiente y deja de refrescar la lejana.
Alternativa descartada: hacer la retención relativa a hoy, que cambia una regla que se quiere mantener.

### 5. Retención de lecturas dudosas
Comparando con `web/jornadas/<id>.json`: (a) horarios en error o desaparecidos cuando lo guardado no estaba
así, incluida una jornada sin guardar con el PDF en error; (b) una prueba guardada que aparece entre las
omitidas; (c) una jornada sin guardar con omitidas por algo distinto de «sin atletas publicados». Mientras se
retiene no se envía tampoco el aviso técnico de horarios, y la jornada toca en cada pasada. A la tercera se
trata como una lectura normal, con el comportamiento actual.

### 6. Estado local de las pasadas
`.automatico/estado.json` (ignorado por git): última lectura de cada jornada, retenciones y fallos
consecutivos y fallos ya comunicados. Solo se actualiza tras publicar bien (o sin cambios), para que un push
fallido se reintente. Ausente o corrupto equivale a vacío. «Unas 3 veces al día» es: toca si su última
lectura tiene 5 h 30 min o más, lo que da las pasadas de las 08, 14 y 20 y recupera las perdidas.

### 7. Un script único para la copia dedicada
`scripts/publicador.ps1` hace, bajo el mutex con nombre `Global\fam-publicador`: actualizar el clon
(`fetch`, `checkout --force main`, `reset --hard`, `clean -fd` sin `-x`), instalar dependencias solo si
`requirements.txt` ha cambiado, ejecutar `python -m fam` y, en modo programado, escribir
`.automatico/registro-AAAA-MM-DD.log` y borrar los de más de 14 días. Lo usan la tarea (sin esperar el mutex;
si está ocupado, sale bien) y `publicar.yml` (espera 10 minutos). Windows libera el mutex si el proceso muere.
Si falla la actualización, avisa mediante `python -m fam --informar-fallo`; si ni Python arranca, queda en el
registro. PowerShell lee el script entero antes de ejecutarlo, así que un cambio del propio script se aplica
en la ejecución siguiente. En `publicar.yml` las entradas siguen llegando por `env:` y no se interpolan.

*Alternativa descartada:* un fichero de bloqueo, que queda huérfano si la ejecución muere.

### 8. Aviso técnico
Reutiliza `soporte` de `correo.json` y el mensaje de solo texto. Sin `soporte`, solo queda en el registro.

### 9. Configuración de la tarea (manual y documentada)
Usuario `publicador`, «ejecutar tanto si el usuario inició sesión como si no»; semanal de jueves a domingo a
las 08:00, repetida cada hora hasta las 22:00 incluidas; iniciar lo antes posible si se perdió, activar el
equipo, no iniciar una segunda instancia y detener a los 30 minutos. El usuario necesita el derecho «iniciar
sesión como proceso por lotes».

### 10. Eventos con formato especial
Son los enlaces de la lista a otra página de la carpeta del evento (`…/resultadosDirecto/<id>/index.php`). De
la portada solo se toman nombre, lugar y fecha; no se descargan. Se guardan como una entrada del índice con
`"especial": true` y `"fuente"` (la URL de la FAM), sin `jornadas/<id>.json` ni fichero compartible, de modo
que la retención y el horizonte los tratan como a cualquier jornada y no hay commit si nada cambia. La web,
al elegirlos, muestra el aviso y el enlace en lugar del planning. El correo va a todos los clubes suscritos
(no se sabe cuáles participan), una vez por evento y club (registro de envíos `<id>|<club>|especial`), y solo
tras publicar bien. No contiene datos de atletas.

## Risks / Trade-offs

- **Se envían correos sin revisión humana** → retención de lecturas dudosas, un aviso por cambio y solo en
  horario diurno.
- **Portátil apagado o suspendido** → no hay pasadas ni aviso; completar antes la configuración de energía.
- **Resultados del domingo posteriores a las 22:00 y jornadas de lunes a miércoles** → no se actualizan solos
  (el jueves ya están fuera del seguimiento); se lanzan a mano.
- **La FAM bloquea la conexión de casa por la frecuencia** → pausa de 1 s, lectura reducida de las lejanas y
  aviso técnico tras tres pasadas.
- **Una fecha errónea en la lista deja fuera una jornada** → se puede lanzar a mano.
- **Más despliegues en Vercel**, que conserva los antiguos con datos retirados → solo hay commit si algo
  cambia; sigue valiendo la limpieza manual documentada.

## Migration Plan

1. Requisitos: los tres cambios anteriores aplicados, la configuración de energía del portátil hecha y,
   preferiblemente, `publicar-desde-movil` archivado.
2. Subir a `main`, actualizar `C:\publicador` y ejecutar allí, como `publicador`,
   `python -m fam --descubrir --simular-avisos` para revisar lo que haría (la actualización siguiente del
   clon descarta lo escrito en `web/`).
3. Lanzar una jornada desde el móvil para comprobar el script nuevo.
4. Crear la tarea, ejecutarla una vez a mano y revisar el registro. La primera pasada puede enviar avisos.

*Reversión:* deshabilitar la tarea. El lanzamiento manual sigue funcionando.
