# Tasks

## 1. Configuración de Vercel en el repo

- [x] 1.1 En una rama, crear `vercel.json` con carpeta de salida `web`, sin build y las cabeceras `X-Robots-Tag: noindex, nofollow` (todo) y `Cache-Control: no-cache` (`/sw.js`, `/jornadas/*`); verificar que el JSON es válido y que no se toca `netlify.toml`.
- [x] 1.2 Añadir `ignoreCommand` para no desplegar si no cambia `web/`; comparar `web/` contra `$VERCEL_GIT_PREVIOUS_SHA` (último despliegue correcto de la rama) en vez de `HEAD^`, para no saltar pushes de varios commits ni el primer despliegue de una rama; verificar con una simulación local del comando (exit 1 si `web/` cambió desde ese SHA, exit 0 si no, exit 1 —construir— si el SHA falta o no existe; el comando solo debe devolver 0 o 1, porque Vercel trata cualquier otro código como error).
- [x] 1.3 Importar el repo `oianer/atletismo` en Vercel (plan Hobby, repo privado) y verificar que la vista previa de la rama despliega y muestra las jornadas.

## 2. Verificación de la vista previa

- [x] 2.1 Comprobar con `curl -I` las cabeceras de `/`, `/sw.js` y `/jornadas/<id>.json` (noindex en todas; no-cache en `sw.js` y `/jornadas/*`).
- [x] 2.2 Comprobar que una ruta inexistente muestra `404.html` con estado 404 y que `/historial/resultados.csv` y `/avisos.json` dan 404.
- [x] 2.3 Abrir la URL en una ventana privada y verificar que no pide iniciar sesión (si lo pide, desactivar la protección de despliegues para producción) y que el service worker se registra y la web funciona sin conexión tras la primera visita.
- [x] 2.4 Ejecutar `pytest` y verificar que pasan los tests, incluida la comprobación de que `web/` no contiene licencias ni historial.

## 3. Cambio de producción y avisos al usuario

- [x] 3.1 Cambiar el mensaje final de `fam/__main__.py` (hoy «Netlify actualizará la web en un par de minutos.») para que no nombre a Netlify; verificar con `pytest` y ejecutando `python -m fam` con `--help` o una jornada de prueba sin publicar.
- [x] 3.2 Actualizar el README: paso 2 de «Puesta en marcha» (alta en Vercel, sin protección, comprobación de `https://<sitio>.vercel.app/historial/resultados.csv` → 404) y las menciones a Netlify en el diagrama y en la sección de publicación; verificar con `grep -i netlify README.md fam/` que solo quedan menciones intencionadas.
- [x] 3.3 Fusionar en `main` y verificar que Vercel despliega producción y que un commit que toca `web/` despliega y otro que solo toca tests no despliega.

## 4. Baja de Netlify

- [x] 4.1 Con la web ya verificada en producción en Vercel (3.3), borrar el sitio en Netlify (*Site configuration → Danger zone → Delete this site*); verificar que `https://<sitio>.netlify.app/` ya no sirve la web y que el sitio no aparece en el panel de Netlify.
- [x] 4.2 Solo después de 4.1, eliminar `netlify.toml` en un commit aparte; verificar con `git push` que Vercel despliega solo si procede y que `git ls-files netlify.toml` no devuelve nada.
- [x] 4.3 Si la PWA estaba instalada desde la URL de Netlify, desinstalarla e instalarla de nuevo desde la URL de Vercel; verificar que abre la web nueva. (No aplica: la PWA no se había instalado nunca.)

## Workflow follow-up

- Archivar el cambio cuando la web funcione en producción en Vercel y el sitio de Netlify esté borrado.
