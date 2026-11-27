# Proposal

## Why

Hoy publicar una jornada exige estar delante del ordenador: `python -m fam <url> --publicar`. Pero el
momento que más importa, publicar los resultados **al terminar la jornada**, coincide con estar en la
pista, lejos de casa y solo con el móvil.

La extracción no puede hacerse en los runners de GitHub: la web de la FAM responde 403 a las IPs de
centro de datos. Hace falta que se ejecute desde una conexión residencial. El portátil de casa, que
está siempre en casa, enchufado y sin salir, cumple esa condición. Falta poder dispararlo desde el
móvil sin abrir ningún puerto en casa.

## What Changes

- Un workflow de GitHub Actions nuevo, **Publicar jornada**, con disparo manual (`workflow_dispatch`),
  que se lanza desde la app GitHub Mobile y ejecuta `python -m fam <url> --publicar`.
- Un **runner autoalojado** en el portátil, instalado como servicio con un usuario de Windows
  limitado. Solo hace conexiones de salida a GitHub: no se abre ningún puerto.
- Entradas del workflow: el **id** de la jornada (solo dígitos; el workflow construye la URL) y dos
  casillas excluyentes, **simular avisos** (`--simular-avisos`) y **sin avisos** (`--sin-avisos`).
- Un **clon dedicado** a publicar en el portátil, siempre alineado con `origin/main` al empezar cada
  ejecución, separado de la carpeta de trabajo. Aloja `correo.json` y `.avisos/`, que no se versionan.
- **Un segundo lanzamiento mientras hay otro en curso o en cola falla** en vez de esperar su turno.
- Push con una **deploy key** de escritura limitada a este repo, de modo que cada publicación siga
  disparando el workflow Tests (un push con `GITHUB_TOKEN` no lo dispararía).
- Documentar en el README la puesta en marcha del portátil y el uso desde el móvil, y poner al día el
  comentario de cabecera de `tests.yml` y el diagrama del README, que dicen que se publica "en local".

Sin cambios en `fam/`: el comando es el mismo, solo cambia quién y desde dónde lo lanza.

## Capabilities

### New Capabilities
- `publicacion-remota`: lanzar la publicación de una jornada desde el móvil mediante un workflow
  manual que se ejecuta en el portátil de casa, con entrada validada, opciones de avisos, rechazo de
  lanzamientos simultáneos y un único lugar de publicación.

### Modified Capabilities
<!-- Ninguna: el comportamiento de `--publicar`, de los avisos y de la retención no cambia. Los
     requisitos de `aviso-por-email` (un solo aviso por jornada y club, simular y desactivar) y de
     `retencion-datos-jornada` se siguen cumpliendo y se reverifican en las tareas. -->

## Impact

- **Código/config**: `.github/workflows/publicar.yml` (nuevo), `.github/workflows/tests.yml`
  (solo el comentario de cabecera), `README.md`. Sin cambios en `fam/`.
- **Sistemas**: servicio del runner en el portátil con una cuenta limitada, clon `C:\publicador` (ruta
  orientativa), deploy key de escritura en el repo `oianer/atletismo`.
- **Seguridad**: quien tenga permiso de escritura en el repo puede ejecutar código en el portátil
  editando un workflow. Se mitiga con repo privado, 2FA, bloqueo biométrico en el móvil, usuario
  limitado y deploy key de ámbito mínimo.
- **Operativa**: el portátil debe estar en casa, enchufado y sin suspender (Modern Standby no es
  fiable para el runner); si está fuera o dormido el job queda en cola hasta que vuelva.
- **Avisos**: el estado de `.avisos/enviados.json` pasa a vivir solo en el clon dedicado (se migra una
  vez); publicar a mano desde otra copia volvería a reenviar los avisos.
- **Sin impacto**: la web, la extracción, el historial, la retención de una semana, Vercel y el
  workflow Tests (salvo su comentario).
