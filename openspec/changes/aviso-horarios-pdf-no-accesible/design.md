# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- La extracción distingue `ok`, `error` (con su tipo: enlace, descarga, pdf, plantilla) y `no_publicado`.
  A la web y a los avisos solo llegan `ok` y `error`.
- `no_publicado` se usa también cuando el descargador inyectado no sabe bajar PDF, aunque haya enlace
  (solo ocurre en tests).
- La huella que evita reenvíos se calcula sobre el contenido del aviso, que lleva el estado (`error`) pero
  no el texto: cambiar solo la frase no reenviaría nada.
- El mensaje nuevo mide 175,9 mm en Helvetica 10 y en la marca del PDF caben 171,5 mm en una línea.
- La frase está repetida en `fam/avisos.py` y `web/app.js`.

## Goals / Non-Goals

**Goals:**
- Un solo mensaje, con una definición por lenguaje.
- Reenviar solo los avisos cuyo mensaje de horarios cambia.

**Non-Goals:**
- Buscar el PDF por otra vía cuando el enlace está roto.
- Cambiar la marca por grupo «Horarios específicos no disponibles» o el correo al servicio técnico.

## Decisions

### 1. La extracción conserva los dos estados; la publicación los une
`no_publicado` y `error` se publican como `error`, en un único sitio que usan los datos de la web y el
contenido del aviso. El aviso técnico sigue mirando el estado de la extracción, así que no cambia.

*Alternativa descartada:* que la extracción devuelva `error` sin enlace; obligaría a distinguirlo de nuevo
para no avisar al servicio técnico.

### 2. «Sin leer» deja de llamarse `no_publicado`
Con enlace pero sin forma de bajar el PDF, la extracción devuelve un estado propio que no se publica.
`no_publicado` pasa a significar solo «sin enlace».

### 3. El texto forma parte del contenido del aviso
Cuando hay error, el contenido incluye la frase, y de ahí la toman el correo y el PDF. Así la huella cambia
con el texto, solo en los avisos que lo llevan.

*Alternativa descartada:* renombrar el estado publicado para forzar el reenvío; obligaría a la web a
reconocer los dos valores y no serviría en un próximo cambio de texto.

### 4. Marca del PDF en varias líneas
La marca ajusta el texto en las líneas que necesite, con el «(!)» y el recuadro a la misma altura.

*Alternativa descartada:* reducir la letra; empeora la lectura impresa.

### 5. La web sigue leyendo `error`
Solo cambia la frase. No hace falta subir la versión de caché: con conexión se usa siempre lo publicado.

## Risks / Trade-offs

- **El mensaje habla de un PDF no accesible aunque se haya descargado y no se entienda** → elegido: un único
  mensaje para cualquier fallo.
- **Las jornadas que la FAM publica antes que su PDF muestran el mensaje** → es lo pedido; desaparece al
  publicar de nuevo con el PDF.
- **Las jornadas sin enlace ya avisadas reenvían el aviso y cambian su hora de datos** → una sola vez.
- **Los ficheros compartibles ya generados mantienen el texto anterior** → se regeneran al volver a publicar.
