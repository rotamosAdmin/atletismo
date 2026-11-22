# Proposal

## Why

Netlify cobra 15 créditos por cada despliegue a producción y el plan gratuito da unos 300 al mes
(~20 despliegues). En el periodo actual ya se han gastado 150 créditos en 10 despliegues; el tráfico
(750 peticiones, 0,1 créditos de ancho de banda) es irrelevante. Como cada `python -m fam <url> --publicar`
con cambios hace `git push` y, por tanto, un despliegue, la web se quedará sin créditos en plena
temporada de jornadas.

Vercel (plan Hobby) no cobra por despliegue: permite 100 despliegues al día y 100 GB de ancho de banda
al mes, muy por encima del uso real. Cloudflare Pages se descarta por los bloqueos de la liga.

## What Changes

- Alojar la web estática (`web/`) en Vercel en lugar de Netlify, conectando el repo privado de GitHub:
  cada `push` a `main` sigue publicando la web.
- Sustituir `netlify.toml` por `vercel.json` con la misma configuración: carpeta publicada `web`, sin
  comando de build y las mismas cabeceras (`X-Robots-Tag: noindex, nofollow` en todo; `no-cache` en
  `/sw.js` y `/jornadas/*`).
- Evitar despliegues inútiles: que los commits que no tocan `web/` (tests, specs, historial) no
  desplieguen.
- Actualizar el README (pasos de puesta en marcha y comprobación) y el mensaje final de
  `python -m fam --publicar`, que menciona Netlify.
- Borrar el sitio de Netlify una vez verificada la web en Vercel. No hay enlaces compartidos que
  mantener, así que no se deja redirección.

Sin cambios de comportamiento: la web, la extracción, el historial y los avisos por correo funcionan
igual.

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
<!-- Ninguna: ningún requisito de las specs menciona el proveedor de hosting. Los requisitos que
     afectan a lo publicado (`consulta-jornada` > "Datos publicados limitados", `historial-resultados` >
     "Historial privado", `aviso-por-email` > comprobación de lo publicado) se mantienen y se
     reverifican en las tareas. Por eso el cambio usa `skip_specs: true`. -->

## Impact

- **Código/config**: `netlify.toml` (se elimina), `vercel.json` (nuevo), `fam/__main__.py` (mensaje de
  `--publicar`), `README.md`.
- **Sistemas**: nuevo proyecto en Vercel enlazado al repo `oianer/atletismo`; borrado del sitio de Netlify.
- **Usuarios**: la URL pública cambia de `<sitio>.netlify.app` a `<sitio>.vercel.app` y la antigua deja
  de funcionar (aún no se había compartido). El service worker y la PWA instalada están ligados al
  origen, así que, si se había instalado desde la URL antigua, hay que instalarla de nuevo desde la nueva.
- **Límites a vigilar**: uso solo personal o no comercial en Vercel Hobby; Vercel puede cambiar los
  límites del plan.
- **Sin impacto**: extracción FAM (sigue en local), historial privado, avisos por correo, workflow de tests.
