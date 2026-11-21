# Proposal

## Why

La entrenadora del club es una persona mayor a la que no siempre le resulta cómodo usar la web. Lo que necesita saber es a qué hora empieza cada prueba y qué niños del club van a competir. Esa información ya está en la web, pero obliga a abrirla, elegir el club y moverse por ella. Recibirla por correo, en un PDF que se lee e imprime sin más, evita ese paso. Otros clubes pueden tener la misma necesidad.

## What Changes

- Nuevo fichero `avisos.json`, fuera de `web/`, con los clubes que quieren recibir el aviso y las direcciones de correo de cada uno.
- Al publicar una jornada con `python -m fam <url> --publicar`, para cada club configurado que tenga atletas en la jornada se genera un PDF solo con sus atletas, ordenado por hora, y se envía por correo a sus direcciones.
- El PDF muestra, por prueba, la hora de comienzo de la prueba, el grupo y su hora, y los atletas del club con dorsal y categoría. No incluye la MI ni resultados.
- El cuerpo del correo repite la misma información en texto plano, de modo que se entienda sin abrir el PDF, por ejemplo desde el móvil.
- Se envía un único correo por club y jornada, antes de que empiece. Al relanzar con resultados no se reenvía nada, porque el PDF no cambia. Si cambia una hora o los atletas del club, sí se reenvía.
- Solo se envía mientras la jornada está en lista de salida. Si ya está en curso o finalizada, no se envía nada.
- La publicación y el envío son pasos separados: primero se publica y después se envía. Un fallo de correo con un club no impide publicar ni enviar a los demás.
- Opción `--simular-avisos`, que lista a quién se enviaría sin enviar nada, y `--sin-avisos` para publicar sin enviar.
- Si una entrada de `avisos.json` no coincide con ningún club de la jornada, se informa de los nombres parecidos para detectar variantes del nombre.

Fuera de alcance: correos con resultados, un PDF por atleta, envío automático programado y lanzar el envío desde GitHub Actions (la FAM bloquea esos servidores).

## Capabilities

### New Capabilities
- `aviso-por-email`: envío a cada club suscrito de un PDF con las pruebas de sus atletas ordenadas por hora, al publicar una jornada, sin repetir envíos cuando el contenido no cambia.

### Modified Capabilities
<!-- Ninguna: el aviso se añade sin cambiar los requisitos de extracción, consulta ni historial. -->

## Impact

- Código nuevo en `fam/`: lectura de `avisos.json`, generación del PDF, envío por correo, registro local de envíos y la integración en `python -m fam --publicar`.
- Dependencia nueva: `fpdf2` (Python puro). El envío usa `smtplib` de la biblioteca estándar.
- Ficheros nuevos fuera de `web/`: `avisos.json` (versionado en el repo privado, con direcciones de correo de terceros), un fichero de credenciales de correo (nunca versionado) y el registro de envíos (local, no versionado). Hay que ampliar `.gitignore` y la comprobación de privacidad de `web/` para vigilar que `avisos.json` no se publique.
- Datos personales: el PDF lleva el nombre, dorsal y categoría de menores del propio club, información que la FAM ya publica en la jornada. Cada club solo recibe sus atletas. Las direcciones de correo son datos de terceros y no deben salir del repositorio privado.
- Depende de que exista el cambio `planning-jornada-fam` (lector, `--publicar` y `club.json`), todavía sin archivar.
