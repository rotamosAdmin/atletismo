# Design

## Context

La publicación vive en `fam/__main__.py` (`publicar`): comprueba privacidad, hace `git add web historial`,
un commit y `git push`; Vercel despliega desde `main` y solo si el commit cambia `web/`. La extracción
escribe `web/jornadas/<id>.json`, `web/descargas/<id>.html` y actualiza `web/jornadas/index.json`
(cada entrada lleva `fecha` en dd/mm/aaaa) en `fam/salida.py`. El historial lo genera `fam/historial.py`.
Motivación y requisitos: `proposal.md` y `specs/`.

Estado actual comprobado: las cuatro jornadas del repo (13471, 14035, 14036, 14041) son del 21 y 22 de
noviembre de 2026, es decir, de la misma semana; **no hay jornadas de semanas anteriores** en el
repo ni en su historial. Lo que ya sobra es `historial/resultados.csv`, los HTML reales de la FAM en
`tests/fixtures/` y los nombres reales de atletas en tests, README y especificaciones. El repo es
privado y tiene 27 commits, un remoto (`origin`) y la rama `migrar-hosting-vercel`, ya fusionada.

## Goals / Non-Goals

**Goals:**
- Que tras cada `--publicar` solo queden, en el repo, su historial y la web, las jornadas de la última
  semana, sin pasos manuales.
- No perder trabajo ni dejar el repo a medias si algo falla al reescribir el historial.
- Eliminar el historial de resultados con todo lo que depende de él.

**Non-Goals:**
- Filtrar por club lo que se extrae o se publica (cambio aparte).
- Cifrar o proteger con acceso la web pública, o cambiar de hosting.
- Quitar `avisos.json` del repo (son direcciones de correo de clubes, no datos de atletas).
- Conservar copia de los resultados retirados: se pierden a propósito.

## Decisions

**1. La ventana se calcula por fecha de la jornada, no por orden de publicación.**
Al publicar la jornada con fecha `D` se retiran las guardadas con fecha `D - 7 días` o anterior; las
más recientes o dentro del margen se conservan. Así sábado y domingo del mismo fin de semana
coexisten, y volver a publicar una jornada antigua no borra la actual. Se lee la fecha del índice
`web/jornadas/index.json`. Alternativa descartada: «solo la última publicada», que perdería la jornada
del sábado al publicar la del domingo.

**2. Retirar = borrar ficheros y entrada del índice (`salida.py`) antes del commit.**
Una función de `salida.py` calcula qué jornadas retirar y las borra de `web/jornadas`, `web/descargas` y
del índice. Solo se ejecuta con `--publicar`: una extracción local sin publicar no borra nada.

**3. Reescribir el historial en una copia temporal y subir solo si sale bien.**
Borrar ficheros no limpia los commits anteriores. Con jornadas retiradas, `publicar` hace:
1. comprobaciones: sin cambios sin guardar fuera de `web/`, `git fetch`, y el remoto no tiene commits
   que el local no tenga (si no, se detiene sin tocar nada);
2. commit normal de `web/` (con las jornadas retiradas ya borradas);
3. clon temporal del repo (`git clone --no-local`) donde se ejecuta
   `git filter-repo --invert-paths --path <fichero>…` con los ficheros de cada jornada retirada, que los
   elimina de todos los commits;
4. desde el repo real: `git fetch <clon> main` y
   `git push --force-with-lease=main:<sha-remoto-anterior> origin FETCH_HEAD:refs/heads/main`;
5. solo si el push sale bien: `git reset --hard FETCH_HEAD`, `git reflog expire --expire=now --all` y
   `git gc --prune=now`, para que el repo local tampoco conserve los datos antiguos.

Si falla cualquier paso anterior al push, el repo real solo tiene un commit normal más y se puede
reintentar. El push se hace desde el repo real para reutilizar su configuración de credenciales
(el README fija la cuenta con `credential.https://github.com.helper` local). `--force-with-lease` con el
SHA esperado evita pisar un push ajeno. Sin jornadas que retirar, todo es un commit y un push normales.
Alternativas descartadas: borrar solo los ficheros (deja los datos en los commits), crear una única
rama huérfana en cada publicación (destruye todo el historial de código), y reescribir el repo real en
el sitio (si el push falla queda el repo local reescrito y el remoto sin reescribir, y la comprobación
de «remoto por delante» lo bloquearía).

**4. `git filter-repo` como herramienta externa, comprobada antes de tocar nada.**
Es la herramienta recomendada por git frente a `filter-branch`. No se añade a `requirements.txt` (no es
dependencia de ejecución de la web ni de los tests) sino al README (`pip install git-filter-repo`).
`publicar` la busca antes de empezar y, si falta, se detiene indicando cómo instalarla.

**5. Purga inicial única, fuera del código.**
Se hace una vez a mano, con el mismo `git filter-repo` sobre una copia, y no forma parte de `--publicar`:
elimina `historial/` de todos los commits, retira de todo el historial los HTML de `tests/fixtures/` y
sustituye por datos ficticios los nombres reales de atletas que aparezcan en el historial (tests,
README, especificaciones). Antes de reescribir se hace una copia del repo fuera de la carpeta del
proyecto (`git bundle`) que se borra al terminar. Después se borran la rama
`migrar-hosting-vercel` local y remota y se fuerza el push.

**6. Datos de ejemplo ficticios generados desde los reales.**
Los HTML de `tests/fixtures/` se regeneran sustituyendo cada nombre, fecha de nacimiento, dorsal y
licencia por valores ficticios que mantengan la estructura y los casos que prueban los tests (MI,
DNS, series, `ñ` rota, etc.). La tabla de equivalencias (real → ficticio) se calcula con el propio
lector sobre los ficheros originales, se usa para actualizar tests, README y especificaciones, y **no se
guarda en el repo**.

**7. El historial de resultados se elimina entero.**
Se borran `fam/historial.py`, `tests/test_historial.py`, `historial/`, la llamada y la línea de resumen
de `__main__.py`, y las referencias del README, de `.github/workflows/tests.yml` y de la
comprobación de privacidad (`problemas_privacidad` deja de buscar `id_atleta` o ficheros `.csv`, y
mantiene la de licencias y la de ficheros privados). `publicar` pasa a hacer `git add web`.
`club.json` y `fam/club.py` se conservan: siguen avisando de nombres de club parecidos.

## Risks / Trade-offs

- [Otro ordenador con una copia del repo queda con el historial antiguo y puede volver a subirlo] →
  tras cada reescritura hay que volver a clonar ahí (o `git fetch && git reset --hard origin/main`);
  se indica en el README y la comprobación de «remoto por delante» lo detecta en la siguiente publicación.
- [GitHub conserva commits huérfanos accesibles por su identificador, y en cachés, hasta recolectarlos] →
  tras la purga inicial se solicita a GitHub Support la recolección y la eliminación de las vistas en
  caché; no se puede automatizar ni garantizar en cada publicación semanal. Es un límite aceptado.
- [Vercel conserva los despliegues anteriores, con datos ya retirados, accesibles por su URL propia] →
  se borran a mano los despliegues antiguos tras la purga inicial, se acorta la retención si el plan
  Hobby lo permite y se documenta en el README repetir el borrado cuando se retire una jornada.
- [Una publicación a medias deja un commit local sin subir] → es inofensivo; el siguiente
  `--publicar` lo incluye. La reescritura solo se aplica al repo real cuando el push ya ha salido bien.
- [El rango de 7 días conserva la jornada del domingo anterior hasta la siguiente publicación] →
  aceptado: es la semana más cercana y no cambia nada en la web de la jornada en curso.
- [Ramas o etiquetas adicionales con datos antiguos quedan sin reescribir] → el proyecto solo usa `main`;
  la purga inicial borra la rama que queda y el README indica no mantener otras con datos.

## Migration Plan

1. Implementar y probar la retención y la eliminación del historial con tests (en repos temporales,
   sin tocar el real ni el remoto).
2. Purga inicial con copia previa: reescritura, push forzado, borrado de ramas, y comprobación de que
   no quedan nombres reales ni `historial/` en ningún commit local ni remoto.
3. Solicitar a GitHub la recolección y borrar los despliegues antiguos de Vercel.
4. Reanudar el uso normal. Reversión: no es posible tras la purga (es el objetivo); la copia previa
   (`git bundle`) es el único camino de vuelta y se destruye cuando se compruebe la purga.

## Open Questions

- ¿Permite el plan Hobby de Vercel acortar la retención de despliegues? Se averigua en los ajustes del
  proyecto al hacer la tarea correspondiente; si no, se queda el borrado manual documentado.
