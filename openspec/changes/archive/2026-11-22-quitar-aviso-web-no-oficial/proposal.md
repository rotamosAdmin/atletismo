# Proposal

## Why

La web no pertenece a ningún club: sirve a cualquier club configurado (`club.json`). Sin embargo, el pie
decía «Web no oficial del club», lo cual era incorrecto, y el README y el `manifest.json` repiten la
fórmula. Hay que dejar de presentarla como «del club» sin dejar de aclarar que no es la web de la FAM.

## What Changes

- Se quita «Web no oficial del club» del pie de `web/index.html`; el pie conserva la procedencia de los
  datos con el enlace a atletismomadrid.com. **Ya hecho** en el commit `fc088ac` (junto con
  `compartir-whatsapp`), también en los ficheros de `web/descargas/`.
- Se retira la fórmula «del club» y «web no oficial» del README (descripción inicial y sección
  «Avisos») y de la descripción de `web/manifest.json`.
- Se actualiza el requisito de identidad visual de `consulta-jornada`: sigue sin usar el logotipo de la
  FAM ni presentarse como web oficial, y sigue indicando de dónde proceden los datos, pero deja de exigir
  el aviso «web no oficial del club».

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
- `consulta-jornada`: el requisito «Identidad visual compatible con la FAM y no oficial» pasa a
  llamarse «Identidad visual compatible con la FAM» y ya no exige el aviso de web no oficial del club.

## Impact

- **Código**: `web/index.html` (hecho), `web/manifest.json` y `README.md`.
- **Ficheros generados**: `web/descargas/*.html` ya se regeneraron en `fc088ac` con el pie nuevo; el
  cambio de `manifest.json` no les afecta (no lo incrustan).
- **Otros cambios abiertos**: `aviso-instalar-pwa/design.md` (línea 75) menciona «web no oficial del
  club»; se ajusta ese texto de planificación.
- **Sin impacto**: extracción, retención, alcance por club, hosting. Los cambios archivados no se tocan.
- **Supuesto**: se mantiene que la web **no es oficial** de la FAM como principio (no usa su logotipo ni
  se presenta como oficial), pero ya no se dice en pantalla.
