# Proposal

## Why

Todas las direcciones de un club van hoy en «Para», así que cada destinatario ve las de los demás. Se quiere
poder indicar cuáles van en copia oculta.

## What Changes

- Cada club de `avisos.json` admite un campo opcional `cco` con direcciones en copia oculta.
- Un club puede tener todas sus direcciones ocultas; en «Para» figura entonces la cuenta remitente.
- La salida de la ejecución distingue las direcciones ocultas.
- Un `avisos.json` sin `cco` funciona como hasta ahora. El correo al servicio técnico no cambia.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `aviso-por-email`: destinatarios en copia oculta.

## Impact

- Código: `fam/avisos.py`, `fam/correo.py`, tests, `avisos.ejemplo.json` y `README.md`.
- Configuración: `avisos.json` se versiona, así que cambiar destinatarios exige subirlo a `main`.
- Orden de aplicación: tercero, después de `hora-datos-e-inicio-prueba`.
