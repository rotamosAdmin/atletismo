# Design

## Context

La web es 100 % estática: `web/` se publica tal cual, sin build (`netlify.toml`: `publish = "web"`,
`command = ""`). El flujo de publicación es local: `python -m fam <url> --publicar` hace
`git add web historial`, commit y `git push` (`fam/__main__.py`), y el hosting despliega al detectar el
push. La extracción no puede ejecutarse en GitHub Actions porque la FAM bloquea esas IP, así que el
hosting solo debe servir ficheros. Motivación y límites de Vercel: ver `proposal.md`.

Configuración que hay que conservar de `netlify.toml`:

```
/*          X-Robots-Tag: noindex, nofollow
/sw.js      Cache-Control: no-cache
/jornadas/* Cache-Control: no-cache
```

Además, `web/404.html` se sirve como página 404 propia (redirige a la portada) y
`historial/resultados.csv` debe dar 404 en la web porque vive fuera de `web/`. La web no tiene
protección de acceso: es pública para quien tenga la URL (README, «Avisos»).

## Goals / Non-Goals

**Goals:**
- Mantener el flujo actual: un `push` a `main` publica la web, sin pasos manuales nuevos.
- Equivalencia exacta de cabeceras, 404 propio y contenido publicado.
- No gastar despliegues en commits que no cambian la web.

**Non-Goals:**
- Dominio propio (no se usa hoy).
- Mover la extracción a la nube o cambiar el flujo de `--publicar`.
- Añadir dependencias al proyecto (CLI de Vercel, `package.json`).

## Decisions

**1. Despliegue por integración Git de Vercel, no por CLI desde `--publicar`.**
Es lo que hoy hace Netlify, no añade dependencias ni credenciales locales y `--publicar` queda como
está (commit + push). Alternativa: `vercel deploy --prod` dentro de `--publicar`; evita esperar al push
pero exige instalar la CLI y tener sesión en cada ordenador desde el que se publique, y duplicaría la
publicación respecto a la integración Git.

**2. Configuración en `vercel.json` dentro del repo.**
Carpeta de salida `web`, sin framework ni comando de build, más las cabeceras de arriba. Así la
configuración viaja con el repo, como `netlify.toml`. Los ficheros estáticos ya se sirven en Vercel con
revalidación por defecto; se mantienen igualmente las cabeceras `no-cache` explícitas para que el
comportamiento de `sw.js` y `/jornadas/*` no dependa de valores por defecto del proveedor.

**3. Saltar el despliegue cuando no cambia `web/`.**
Usar `ignoreCommand` en `vercel.json` (p. ej. comparar `HEAD^` con `HEAD` solo sobre `web/`). Los
commits de tests, specs o solo `historial/` no generan despliegue. Alternativa: no hacerlo; con 100
despliegues al día no es necesario por límites, pero evita despliegues redundantes y deja el historial
de despliegues limpio. Se verifica en la primera prueba (ver tareas) porque depende de que el clon de
Vercel disponga de `HEAD^`.

**4. Borrar el sitio de Netlify sin dejar redirección.**
La URL de `netlify.app` aún no se ha compartido con nadie, así que no hay enlaces que mantener. Borrar
el sitio es lo más limpio: elimina el riesgo de despliegues y consumo de créditos y no deja contenido
obsoleto publicado. Alternativa descartada: dejar una página de redirección a la URL de Vercel (costaría
un despliegue de 15 créditos y solo serviría para enlaces que no existen). Se borra solo después de
verificar la web en producción en Vercel, porque el borrado no se puede deshacer.

## Risks / Trade-offs

- [El service worker y la PWA instalada son del origen antiguo] → Si se había instalado la PWA desde la
  URL de Netlify, instalarla de nuevo desde la de Vercel. El `sw.js` no necesita cambios.
- [`ignoreCommand` salta un despliegue que sí hacía falta] → Se limita a comparar `web/`; el comando
  `--publicar` solo hace commit si cambian `web` o `historial`, y la web siempre cuelga de `web/`.
  Verificar con un commit de prueba que toca `web/` y otro que no.
- [Vercel cambia los límites de Hobby o aplica la restricción de uso no comercial] → El uso es un
  planning de club sin ingresos; si cambiara, la web es estática y portable a otro hosting con solo
  reescribir `vercel.json`.
- [Cabeceras o 404 distintos a Netlify] → Se comprueban con `curl -I` y abriendo una ruta inexistente
  antes de dar de baja Netlify.
- [Netlify sigue conectado cuando se quita `netlify.toml` y publica la raíz del repo, con `historial/` y
  correos de `avisos.json`] → Borrar el sitio de Netlify antes de retirar el fichero (pasos 4 y 5 del
  plan); si por algún motivo se conserva, comprobar que
  `https://<sitio>.netlify.app/historial/resultados.csv` da 404 tras cada cambio.
- [Vercel Authentication/«Deployment Protection» pidiendo login en la URL de producción] → Comprobar
  abriendo la URL en una ventana privada; si pide login, desactivarla para producción (la web es
  pública por diseño).

## Migration Plan

**El orden importa:** `netlify.toml` es lo que limita Netlify a `web/`. Sin él, y con el repo aún
conectado, Netlify publicaría la raíz del repo (incluidos `historial/` y `avisos.json`). Por eso
`netlify.toml` no se retira hasta que Netlify haya dejado de construir.

1. Crear `vercel.json` en una rama (sin tocar `netlify.toml`); importar el repo en Vercel y revisar la
   URL de la vista previa de esa rama.
2. Verificar cabeceras, 404, `/historial/resultados.csv` (404), service worker y que `web/` no contiene
   licencias ni historial (el workflow de tests ya lo comprueba).
3. Fusionar en `main`; Vercel despliega producción. Probar con un commit que toque `web/` (o un
   `python -m fam <url> --publicar` real) y comprobar la web en la URL de producción.
4. Borrar el sitio de Netlify y comprobar que la URL antigua ya no responde con la web.
5. Solo entonces, en otro commit, retirar `netlify.toml`.

Reversión: hasta el paso 4 basta con no usar la URL de Vercel (Netlify sigue activo con `netlify.toml`).
Después, el borrado de Netlify no se deshace: habría que volver a importar el repo en Netlify (con
`netlify.toml`, recuperable del historial de git) o seguir en Vercel.
