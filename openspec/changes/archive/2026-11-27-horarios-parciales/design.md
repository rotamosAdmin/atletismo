# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- `leer_pdf` solo admite dos juegos completos de columnas (`_campos` en `fam/horarios.py`) y `_motivo`
  rechaza la fila entera si una celda no tiene exactamente un valor.
- La tabla se localiza por las palabras «Prueba» e «Inicio» en la misma línea.
- `horario` es hoy `{calentamiento, camara, pista}` o `{acceso}`. `fam/salida.py`, `fam/avisos.py`,
  `fam/aviso_pdf.py` y `web/app.js` deciden por su presencia y exigen las claves de una de las dos formas.
- La jornada 14268 está publicada con la forma `{acceso}`.
- La convocatoria de la 14268 titula la columna «Acceso» y no menciona la cámara de llamadas: que es esa
  hora lo indica quien usa la web.

## Goals / Non-Goals

**Goals:**
- Mostrar toda hora legible sin relajar las comprobaciones que impiden mostrar una equivocada.
- Una sola forma de horario para todas las convocatorias.

**Non-Goals:**
- Leer tablas sin columna «Inicio», «Prueba» o de grupo.
- Combinar filas distintas de un mismo grupo, o rescatar horas de una fila fuera de orden.
- Cambiar la lectura de la fecha, la regla de retención o el aviso al servicio técnico.

## Decisions

### 1. Tabla legible
`leer_pdf` exige `inicio`, `prueba` y `serie`, y admite cualquier subconjunto de `calentamiento`, `camara` y
`pista`. Cada fila lleva las columnas de hora de su tabla. Es de «Acceso» e «Inicio» la que tiene `acceso` y
ninguna de esas tres; solo en ella «Acceso» significa cámara y manda su inicio. En cualquier otra, una
columna titulada «Acceso» se ignora, como hoy.

*Alternativa descartada:* que manden las horas del PDF en toda tabla sin calentamiento ni pista. Una tabla
completa con las cabeceras mal reconocidas sustituiría horas de la FAM.

### 2. Aceptación por celda, comprobaciones por fila
Cada celda con exactamente un valor aporta su hora. Después se comprueba, sobre las horas resultantes más el
inicio que se vaya a mostrar, el orden; y, fuera de las tablas de acceso, la coincidencia del inicio cuando
la celda tiene un único valor. Si falla, el grupo se queda sin nada: no se sabe qué hora es la errónea.
Con el inicio vacío o doble no hay coincidencia que comprobar y solo queda el orden frente a la hora de la
FAM (en una tabla con `inicio` como única columna no queda ninguna hora y el grupo no tiene horarios).

### 3. Una sola forma de horario
`horario` pasa a ser el subconjunto presente de `{calentamiento, camara, pista}`, que puede estar vacío
cuando la única hora es el inicio. «Tiene horarios» significa que la clave existe, no que el diccionario
tenga contenido: en Python se comprueba `is not None`. `horas_horario` y `horasDe` recorren las claves
presentes y añaden el inicio al final.

`horasDe` sigue leyendo `acceso` como cámara para los JSON ya publicados, sin obligar a relanzarlos.

### 4. Informe
`asignar` añade `incompletos` (grupo, horas que faltan, motivo y si es del club propio) y
`columnas_ausentes`. La línea de órdenes los muestra como los grupos sin horarios. Es lo que delata una
cabecera que haya dejado de reconocerse, que ahora ya no invalida el PDF.

### 5. Estilo de la tira
Una columna por hora presente (`grid-auto-flow: column`), en lugar de una clase por número de horas,
conservando las dos filas en pantallas de menos de 340 px cuando hay cuatro.

### 6. Red primero en el service worker (hecho, `435689f`)
La estructura se pide a la red y la copia guardada se usa si falla, responde con error o tarda más de 3 s.
Al activarse sobre una versión anterior, recarga una vez las páginas abiertas añadiendo `?v=<versión>`
(ir a la misma dirección con `#…` no recarga). Sustituye a «caché primero», que mostraba el código anterior
con los datos nuevos.

## Risks / Trade-offs

- **Una cabecera no reconocida hace desaparecer una hora en silencio para las familias** → la ejecución avisa
  de las columnas ausentes y de los grupos incompletos.
- **Sin hora de inicio en la convocatoria no se puede contrastar la fila con la FAM** → se exige el orden y
  el grupo sale como incompleto en la ejecución.
- **«Acceso» puede no ser la cámara en otro organizador** → decisión de quien usa la web; se aplica solo a
  tablas con esas dos columnas.
- **Con una red muy lenta la web tarda unos segundos más en abrir** (medido: unos 6 s si no responde nada).

## Migration Plan

1. Archivar `fecha-segun-convocatoria`, implementar este cambio, pasar los tests y subir a `main`.
2. Relanzar la 14268 con «Simular avisos», revisar la salida y volver a lanzarla sin casillas: el club recibe
   el aviso con «Cámara».

*Reversión:* revertir el commit y relanzar las jornadas publicadas después, porque el código anterior no
muestra un horario incompleto.
