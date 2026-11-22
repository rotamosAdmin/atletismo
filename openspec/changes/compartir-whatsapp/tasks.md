# Tasks

## 1. Comprobación previa en dispositivos reales

- [ ] 1.1 Con una página de prueba temporal servida por HTTPS (por ejemplo, una vista previa de Vercel, sin desplegar a producción) que llame a `navigator.canShare` y `navigator.share` con un fichero `.html` de `web/descargas/`, comprobar en un Android con Chrome y en un iPhone con Safari que `canShare` da verdadero, que aparece WhatsApp en la hoja de compartir y que el destinatario recibe el fichero y lo abre; anotar el resultado en `design.md`. Si WhatsApp o el navegador rechazan el `.html`, **parar y revisar el plan** antes de seguir.

## 2. Lógica y botón

- [x] 2.1 Añadir a la lógica pura de `web/app.js` la función `modoBoton(puedeCompartir, tactil)` (devuelve `compartir` solo si ambos son verdaderos y `descargar` en cualquier otro caso) y exportarla en `logica`; verificar con casos en `tests/web.test.js` (las cuatro combinaciones) y `node --test tests/web.test.js` en verde.
- [x] 2.2 Sustituir el bloque del botón en `web/index.html` por un único enlace con los dos iconos SVG en línea (descarga propio y logotipo de WhatsApp de Simple Icons, CC0), el texto y el párrafo de apoyo, y añadir en `web/style.css` las variables `--wa` (`#25D366`) y `--on-wa` (`#0B2E13`) y los estilos de ambos aspectos (descarga en rojo actual, compartir en verde, icono alineado, texto legible); verificar que a 360 px no hay desplazamiento horizontal y que el contraste del texto sobre el verde es de al menos 4,5:1 en modo claro y oscuro.
- [x] 2.3 Implementar en la interfaz de `web/app.js` la precarga del fichero (`fetch` y `File` llamado `jornada-<id>.html`), la elección de modo con `modoBoton` y `canShare`, el compartir con `navigator.share` y la alternativa de descarga con aviso, sin hacer nada ante `AbortError`; poner `download="jornada-<id>.html"` en el enlace; verificar en Chrome de escritorio (siempre «Descargar» y baja `jornada-<id>.html`), con la emulación de móvil de DevTools y una simulación de `canShare` (aspecto verde y llamada a `share`), y forzando un error de `share` (descarga y aviso).
- [x] 2.4 Mantener oculto el bloque en el fichero recibido (`INCRUSTADA`) y comprobar que la precarga no se intenta allí; verificar abriendo un fichero de `web/descargas/` en el navegador (no aparece el botón ni hay peticiones a `descargas/`).

## 3. Documentación y publicación

- [x] 3.1 Actualizar el README (sección «Uso de la web», «Fichero para WhatsApp») para explicar que en el móvil el botón abre la hoja de compartir con el fichero adjunto (elegir WhatsApp) y en ordenador descarga; verificar que el texto coincide con 2.3.
- [ ] 3.2 Ejecutar `python -m pytest` (incluye los tests de Node), volver a extraer y publicar con `--publicar` para regenerar `web/descargas/`, y verificar en un Android y un iPhone reales, sobre `https://atletismofam.vercel.app`, que el botón verde abre la hoja con el fichero adjunto, que WhatsApp lo envía y que quien lo recibe lo abre sin conexión.

## Workflow follow-up

- Archivar el cambio cuando el botón funcione en producción; al archivar, los requisitos se añaden a `openspec/specs/consulta-jornada/spec.md`.
- Conviene aplicarlo después de `alcance-club-configurable`, para que el fichero compartido ya vaya filtrado.
