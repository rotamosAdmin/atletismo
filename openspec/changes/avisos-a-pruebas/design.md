# Design

## Context

Los destinatarios de los clubes están en `avisos.json` (versionado: la copia del publicador lo toma de
`main`) y los del servicio técnico en `soporte` de `correo.json` (local). Hay cuatro envíos: el aviso de
jornada a cada club, el aviso de evento especial a cada club, el aviso técnico de horarios y el aviso técnico
de fallos del automático. Ya existen las opciones excluyentes «simular» y «sin avisos».

## Goals / Non-Goals

**Goals:** probar cualquier correo real sin tocar `avisos.json`; que en modo pruebas sea imposible enviar a un
destinatario real por error; poder elegirlo también desde el móvil.

**Non-Goals:** un entorno de pruebas de la web o de git (la publicación sigue siendo real).

## Decisions

### 1. La cuenta de pruebas en `correo.json`
Campo opcional `pruebas`, lista de direcciones, validado como `soporte`. Es local a cada máquina: cada copia
decide su cuenta de pruebas y nada de ello llega al repositorio. Sus valores no se muestran.

### 2. Desvío en un único punto, tras construir el mensaje
`correo.a_pruebas(config, mensaje, etiqueta)` sustituye «Para» por las direcciones de `pruebas`, quita «Bcc»
y antepone al asunto `[PRUEBA · <etiqueta> · N direcciones]`. La etiqueta es el club (o «servicio técnico») y
N el número de destinatarios reales. Los cuatro envíos lo aplican justo antes de enviar, de modo que el
contenido y el adjunto son exactamente los reales. El cuerpo no se toca (con PDF es multiparte).

### 3. Registros aparte
Los avisos con registro usan `.avisos/enviados-pruebas.json` en lugar de `.avisos/enviados.json`. Los fallos
del automático comunicados en pruebas se anotan en `fallos_pruebas` del estado de las pasadas. Así una prueba
nunca marca como enviado un aviso real; para repetirla se borra el registro de pruebas.

### 4. Opción excluyente y válida sin publicar
`--avisos-a-pruebas` entra en el grupo excluyente de `--simular-avisos` y `--sin-avisos`. Como no hay
destinatarios reales, también envía sin `--publicar` (útil para ver el correo sin tocar la web publicada).

### 5. Desplegable en el móvil
`publicar.yml` sustituye las casillas `simular_avisos` y `sin_avisos` por la entrada `avisos` de tipo
`choice` (`produccion`, `pruebas`, `simular`, `ninguno`). `comprobar` valida el valor, y el paso del runner lo
traduce a los parámetros del script, siempre por `env:`.

## Risks / Trade-offs

- **Olvidar `pruebas` en `correo.json`** → no se envía nada y se indica; nunca se envía a los reales.
- **La copia dedicada aún no tiene el script nuevo** → el primer lanzamiento con `pruebas` desde el móvil
  falla por un parámetro desconocido; basta con actualizarla antes (o lanzar una vez en producción).
