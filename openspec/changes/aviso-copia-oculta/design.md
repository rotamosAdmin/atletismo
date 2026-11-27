# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Hoy `cargar_avisos` (`fam/avisos.py`) exige `nombres` y
`emails`, y `construir_mensaje` (`fam/correo.py`) pone todas las direcciones en `To`. El envío usa
`smtplib.SMTP.send_message`.

## Goals / Non-Goals

**Goals:**
- Que una dirección oculta no pueda aparecer en el mensaje transmitido.

**Non-Goals:**
- Copia visible aparte (`Cc`).
- Copia oculta en el correo al servicio técnico.
- Reenviar avisos ya enviados al añadir un destinatario.

## Decisions

### 1. Campo `cco` junto a `emails`
```json
{ "nombres": ["Atletismo Moralzarzal"],
  "emails": ["visible@ejemplo.es"],
  "cco":    ["oculta@ejemplo.es"] }
```
Ambos son listas de textos no vacíos; cualquiera puede faltar o estar vacío si el otro tiene alguna
dirección. Una dirección presente en los dos se trata como oculta (lo prudente: nunca mostrar una que se ha
marcado como oculta). Alternativa descartada: una lista de objetos `{email, oculto}`, que obligaría a
reescribir la configuración existente.

### 2. Cabecera `Bcc` estándar
El mensaje lleva `Bcc` y `send_message` incluye esas direcciones en el sobre y retira la cabecera antes de
transmitir (comportamiento documentado de la biblioteca estándar). El test debe comprobarlo sobre el
`send_message` real, sustituyendo solo `sendmail`, no sobre un doble que reciba el mensaje entero.

### 3. «Para» cuando todo es oculto
`To` es el remitente de `correo.json`, que ya figura en `From`; se evita un mensaje sin destinatario
visible, que los filtros de correo penalizan. Consecuencia: la cuenta dedicada recibe copia de esos avisos.
El remitente no se imprime en la salida.

## Risks / Trade-offs

- **Las direcciones ocultas se ven en el registro de la ejecución** → solo accede a él quien administra el
  proyecto, igual que ya ocurre con las visibles.
- **Un destinatario añadido después no recibe un aviso ya enviado** → comportamiento actual; se documenta
  cómo forzar el reenvío borrando la entrada en `.avisos/enviados.json` de la copia desde la que se publica.
