# Tasks

## 1. Lógica del plazo (pura y probada)

- [ ] 1.1 Añadir a la lógica pura de `web/app.js` la función `tocaPreguntar(guardado, ahora)` (falso si `guardado` es `instalada` o una fecha de hace menos de 10 días; verdadero si está vacío, es ilegible, es una fecha futura o ya pasaron 10 días) y exportarla en `logica`; verificar con casos en `tests/web.test.js` (0, 3, 9, 10 y 11 días, `instalada`, vacío, basura y fecha futura) y `node --test tests/web.test.js` en verde.

## 2. Aviso en la web

- [ ] 2.1 Añadir en `web/index.html` y `web/style.css` la franja del aviso (texto, botones «Instalar» y «Ahora no», oculta por defecto, `role="region"` con `aria-label`, colores y modo oscuro existentes); verificar que a 360 px no hay desplazamiento horizontal y que con la franja oculta la página se ve exactamente como antes.
- [ ] 2.2 Implementar en la interfaz de `web/app.js` la captura de `beforeinstallprompt` (con `preventDefault()`), el botón «Instalar» (`prompt()` y `userChoice`), «Ahora no», `appinstalled` y el guardado del estado en `localStorage` con la clave `instalar` (fecha del rechazo o `instalada`); verificar en Chrome de escritorio: primera visita muestra el aviso, «Ahora no» lo oculta, recargar no lo vuelve a mostrar y poner la fecha guardada 10 días atrás en DevTools lo vuelve a mostrar.
- [ ] 2.3 Implementar las exclusiones: no mostrar en `INCRUSTADA`, en modo app (`display-mode: standalone` o `navigator.standalone`), sin `beforeinstallprompt` en navegadores que no son iOS, ni cuando el almacenamiento no funciona (comprobar escribiendo y leyendo una clave); verificar abriendo un fichero de `web/descargas/` (no aparece), la app ya instalada (no aparece) y bloqueando el almacenamiento en DevTools (no aparece).
- [ ] 2.4 Implementar la variante iOS/iPadOS en Safari (aviso informativo «Compartir → Añadir a pantalla de inicio» con botón «Entendido» que aplaza 10 días); verificar con la emulación de iPhone de DevTools o un iPhone real que se muestra el texto y que «Entendido» lo oculta y lo aplaza.

## 3. Documentación y publicación

- [ ] 3.1 Documentar en el README (sección de la web / PWA) que la web ofrece instalarse, cuándo vuelve a preguntar (10 días) y que en iPhone son instrucciones; verificar que el texto coincide con el comportamiento de 2.2 y 2.4.
- [ ] 3.2 Ejecutar `pytest` (incluye los tests de Node y la comprobación de que `web/` no contiene licencias ni historial) y verificar que pasan; publicar en `main` y comprobar que Vercel despliega (el commit toca `web/`) y que el aviso aparece en `https://atletismofam.vercel.app` en una ventana privada.

## Workflow follow-up

- Archivar el cambio cuando el aviso funcione en producción; al archivar, el requisito se añade a `openspec/specs/consulta-jornada/spec.md`.
