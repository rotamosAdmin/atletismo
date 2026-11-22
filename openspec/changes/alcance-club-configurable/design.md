# Design

## Context

`club.json` tiene hoy una sola clave, `nombres`, que `fam/club.py` (`Club`) carga y compara sin
distinguir mayúsculas, acentos ni puntuación (`es_propio`). La extracción (`fam/__main__.py`) lee la
jornada completa, y `fam/salida.py` la convierte en datos públicos (`datos_publicos`, que copia solo
los campos publicables y calcula el estado con `estado_jornada` sobre todas las pruebas) y la escribe en
`web/jornadas/<id>.json`; `fam/descarga.py` genera el fichero compartible desde esos mismos datos
públicos. El aviso por correo (`fam/avisos.py`) trabaja con la jornada completa en memoria, después de
publicar. La web (`web/app.js`) elige club con un selector y, por el requisito vigente, no preselecciona
ninguno.
Motivación y requisitos: `proposal.md` y `specs/`.

## Goals / Non-Goals

**Goals:**
- Que con alcance «solo mi club» ningún dato de otros clubes llegue al JSON, al fichero compartible
  ni al repo, porque el filtro se aplica antes de escribir.
- Mantener `club.json` compatible: sin la clave nueva, nada cambia.

**Non-Goals:**
- Soportar varios clubes propios con alcances distintos, o filtros por categoría o atleta.
- Ocultar la jornada de otros clubes en el aviso por correo (no se publica y no cambia).
- Cambiar qué campos de cada atleta se publican (la fecha de nacimiento se discute aparte).

## Decisions

**1. Clave `alcance` en `club.json`, con dos valores.**
`"alcance": "club"` (solo atletas del club propio) o `"alcance": "todos"`; sin la clave vale `"todos"`,
para no cambiar el comportamiento de quien no lo configure. El `club.json` del repo se pasa a
`"club"`. Alternativa descartada: un fichero nuevo; el club y su alcance son la misma configuración y
`club.json` ya se carga y documenta. Alternativa descartada: `"club"` por defecto, que cambiaría en
silencio lo que se publica al actualizar.

**2. El filtro se aplica al preparar los datos públicos, no en la web.**
Una función de `salida.py` devuelve una copia de la jornada con solo los atletas cuyo club cumple
`Club.es_propio`, eliminando los grupos sin atletas y las pruebas sin grupos. Se llama desde
`datos_publicos`, de modo que el JSON, el fichero compartible y el índice salen filtrados por
construcción, y la jornada completa sigue intacta para los avisos por correo. Alternativa descartada:
filtrar solo en la interfaz, que dejaría los datos de otros clubes en los ficheros públicos y en git.

**3. El estado de la jornada se calcula antes de filtrar.**
`estado_jornada` se evalúa sobre la jornada completa, porque con solo las pruebas del club podría
salir «Finalizada» mientras otras pruebas siguen en curso. El resumen de la ejecución muestra cuántos
atletas y pruebas se han publicado frente a los leídos.

**4. Sin participación del club, no se escribe la jornada.**
Si tras filtrar no queda ninguna prueba, la extracción no escribe el JSON, el fichero compartible ni
la entrada del índice, e informa con un `AVISO`. No es un error: el código de salida es 0 y el resto del
proceso (publicar, avisos por correo) continúa, porque otros clubes suscritos sí pueden participar. Si
la jornada ya estaba publicada con un alcance anterior, sus ficheros no se tocan aquí; los retira la
retención semanal.

**5. Validación al cargar la configuración.**
`Club.cargar` rechaza un `alcance` que no sea `club` ni `todos` y, como ya ocurre, una lista de nombres
vacía (relevante para `club`). El error se lanza antes de leer la jornada de la FAM, así no se pierde
tiempo ni se modifica nada.

**6. Una jornada con un solo club se muestra directamente en la web.**
En `abrirJornada` de `web/app.js`, la búsqueda del club inicial añade como última opción el único club
de la jornada cuando `clubesDe(filas)` devuelve uno. Con varios clubes nada cambia, y el requisito de no
preseleccionar por cuenta propia sigue en pie. Es una consecuencia natural del alcance «solo mi club»,
donde de otro modo habría que elegir la única opción en cada dispositivo.

## Risks / Trade-offs

- [Un nombre de club escrito de otra forma en la FAM (`At. Moralzarzal`) no coincide y sus atletas
  desaparecen de la web] → ya hay `AVISO` de nombres parecidos; con alcance `club` se destaca en el
  resumen cuántos atletas se han publicado y se documenta revisar ese aviso antes de publicar.
- [Las jornadas ya publicadas siguen con todos los clubes hasta volver a extraerlas, y sus versiones
  completas siguen en el historial de git] → se vuelven a extraer las jornadas de la semana y la purga
  inicial de `retencion-datos-semanales` elimina esas versiones del historial; este cambio debe
  aplicarse antes que esa purga.
- [Cambiar el alcance de `club` a `todos` publica de nuevo a todos los clubes] → es la decisión
  explícita de quien edita `club.json`; se documenta en el README.
- [Usuarios que comparten el enlace con otro club ya no encuentran a sus atletas] → es el efecto
  buscado del alcance `club`; si hay que servir a varios clubes se usa `todos`.

## Migration Plan

1. Implementar y probar con tests (alcance por defecto, `club` y `todos`, estado de la jornada, club
   sin participación, configuración inválida, selección del único club en la web).
2. Cambiar `club.json` a `"alcance": "club"` y volver a extraer y publicar las jornadas de la
   semana (ya con filtro); verificar que la web y el fichero compartible solo muestran el club propio.
3. Ejecutar la purga inicial de `retencion-datos-semanales` (tarea 5.1), que debe incluir las
   versiones completas de `web/jornadas/` y `web/descargas/` anteriores a este cambio.
Reversión: volver a `"todos"` en `club.json` y volver a extraer las jornadas.
