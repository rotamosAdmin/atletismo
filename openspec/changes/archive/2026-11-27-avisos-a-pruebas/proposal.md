# Avisos a la cuenta de pruebas

## Why

Para probar los avisos hoy hay que cambiar las direcciones de `avisos.json`, que está versionado. Subirlo a
`main` hace que la copia del publicador envíe los avisos reales a la cuenta de pruebas, y luego hay que
acordarse de deshacerlo y de borrar las anotaciones de envío. Hace falta poder elegir en cada ejecución si los
correos van a los destinatarios reales o a una cuenta de pruebas, sin tocar la lista de clubes.

## What Changes

- Campo opcional `pruebas` en `correo.json` (no versionado): direcciones de la cuenta de pruebas.
- Opción de avisos «a pruebas» en `python -m fam` (`--avisos-a-pruebas`), en `scripts/publicador.ps1`
  (`-AvisosAPruebas`) y en el lanzamiento desde el móvil, excluyente con simular y sin avisos.
- Con ella, cada correo (avisos de jornada, de evento especial y técnicos) se construye igual que el real,
  pero se envía solo a `pruebas`, sin copia oculta, con el asunto marcado y anotado en un registro aparte.
- El lanzamiento desde el móvil pasa de dos casillas a un desplegable «Avisos»: `produccion` (por defecto),
  `pruebas`, `simular` o `ninguno`.
- Sin `pruebas` en `correo.json`, la opción no envía nada y lo indica: nunca se cae a los destinatarios reales.

## Capabilities

### New Capabilities

### Modified Capabilities

- `aviso-por-email`: destino de los avisos elegible entre producción y cuenta de pruebas.
- `publicacion-remota`: las opciones de avisos pasan a ser un desplegable con la nueva opción pruebas.

## Impact

- Código: `fam/correo.py`, `fam/avisos.py`, `fam/__main__.py`, `fam/pasada.py`, `scripts/publicador.ps1`,
  `.github/workflows/publicar.yml`, `correo.ejemplo.json`, tests y `README.md`.
- Portátil: añadir `pruebas` al `correo.json` de `C:\publicador` para usar la opción allí.
- El workflow ejecuta la versión del script que tiene la copia dedicada: la opción `pruebas` desde el móvil
  funciona a partir del lanzamiento siguiente a la actualización de esa copia.
