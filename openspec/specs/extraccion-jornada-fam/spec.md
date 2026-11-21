# extraccion-jornada-fam Specification

## Purpose
Convertir una jornada publicada en la web de resultados en directo de la Federación de Atletismo de Madrid en datos estructurados (pruebas, grupos, atletas, marcas y resultados) a partir de su URL.

## Requirements

### Requirement: Lanzamiento a partir de la URL de la jornada
El sistema MUST aceptar como única entrada la URL del índice de una jornada (`.../resultadosDirecto/<id>/index.html`) y MUST poder lanzarse bajo demanda con un único comando desde un ordenador con conexión a la web de la FAM, publicando el resultado sin más pasos manuales.

#### Scenario: Lanzamiento con URL válida
- **WHEN** se lanza la extracción con la URL `https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html`
- **THEN** se generan los datos de la jornada 14036 y quedan disponibles para la web de consulta

#### Scenario: Publicación
- **WHEN** se lanza la extracción indicando que se publique
- **THEN** se hace un único commit con los datos de la web y el historial, solo si hay cambios, y se sube al repositorio para que la web se actualice

#### Scenario: URL no válida
- **WHEN** se lanza la extracción con una URL que no corresponde a un índice de resultados en directo de la FAM
- **THEN** la extracción termina con un error que indica que la URL no es válida y no se modifica ningún dato existente

### Requirement: Datos generales de la jornada
El sistema MUST extraer el nombre de la jornada, el lugar y la fecha.

#### Scenario: Cabecera de la jornada
- **WHEN** se extrae la jornada 14036
- **THEN** los datos incluyen el nombre "Jornada de Menores 6 Gallur", el lugar "Madrid-Gallur" y la fecha 22/11/2026

### Requirement: Listado de pruebas
El sistema MUST extraer todas las pruebas del índice con su hora de inicio, su descripción (prueba, categoría y sexo) y su estado (p. ej. "Lista de Salida" o "Finalizado").

#### Scenario: Prueba con lista de salida
- **WHEN** el índice contiene la fila "10:15 22/11/2026 | Altura Sub 14 Femenino | Lista de Salida"
- **THEN** los datos incluyen esa prueba con hora 10:15, fecha 22/11/2026, descripción "Altura Sub 14 Femenino" y estado "Lista de Salida"

### Requirement: Grupos o series de cada prueba
El sistema MUST extraer, para cada prueba, todos sus grupos o series con su nombre y su hora de inicio. "Grupo" y "Serie" son el mismo concepto y se tratan igual, conservando el nombre tal como lo publica la FAM.

#### Scenario: Prueba con varios grupos
- **WHEN** la prueba "Longitud Sub 10 Masculino" tiene los grupos A a F
- **THEN** los datos incluyen los seis grupos, cada uno con su propia fecha y hora de inicio (p. ej. "Grupo A - 22/11/2026 10:30")

#### Scenario: Carrera con series
- **WHEN** la prueba "500m Sub 10 Femenino" tiene las series "Serie 1" a "Serie 4"
- **THEN** los datos incluyen las cuatro series como grupos de la prueba, con los nombres "Serie 1" a "Serie 4" y su hora (p. ej. "Serie 3 - 21/11/2026 10:57")

### Requirement: Atletas de cada grupo
El sistema MUST extraer, para cada atleta de un grupo: orden o calle, dorsal, nombre, categoría, fecha de nacimiento, club y marca mínima personal (MI) si la tiene.

#### Scenario: Atleta con MI
- **WHEN** el grupo A contiene la fila "Orden 9 | Dorsal 144 | Tonó Pogaze Geveno | S10 05/10/2017 | A.D. Sprint | MI 2.95"
- **THEN** los datos incluyen ese atleta con orden 9, dorsal 144, nombre "Tonó Pogaze Geveno", categoría S10, fecha de nacimiento 05/10/2017, club "A.D. Sprint" y MI 2.95

#### Scenario: Atleta sin MI
- **WHEN** un atleta no tiene marca en la columna MI
- **THEN** el atleta se incluye con la MI vacía, sin error

### Requirement: Resultados de pruebas finalizadas
Cuando una prueba esté finalizada, el sistema MUST extraer además, para cada atleta, su resultado, su puesto y, si existen, sus intentos.

#### Scenario: Prueba finalizada
- **WHEN** en una prueba finalizada la atleta "Vorope Poboti Reselel Di Gamira" tiene resultado 3.43, puesto 1 e intentos 3.40 y 3.43
- **THEN** los datos de esa atleta incluyen resultado 3.43, puesto 1 e intentos [3.40, 3.43]

#### Scenario: Atleta no presentado
- **WHEN** en una prueba finalizada el atleta "Lorun Sotuzigo Pogaze" figura con resultado "DNS" y sin puesto
- **THEN** los datos de ese atleta incluyen resultado "DNS" tal cual y el puesto vacío

#### Scenario: Otros resultados sin marca
- **WHEN** un atleta figura con resultado "DNF", "DQ" o "NM"
- **THEN** los datos conservan ese texto literal como resultado y el puesto vacío, sin tratarlo como una marca

#### Scenario: Reextracción tras la jornada
- **WHEN** se vuelve a lanzar la extracción con la misma URL una vez finalizada la jornada
- **THEN** los datos de la jornada se actualizan con los resultados, sustituyendo a la versión anterior

### Requirement: Reparación de caracteres rotos evidentes
Cuando un texto publicado por la FAM contenga caracteres rotos (`�`), el sistema MUST repararlos solo en los casos evidentes: un par `��` entre dos vocales se sustituye por "ñ". El resto MUST conservarse tal cual. Cada reparación MUST quedar indicada en el resultado de la ejecución.

#### Scenario: Ñ rota entre vocales
- **WHEN** la FAM publica la atleta "Marina Sanchez Carre��o"
- **THEN** los datos incluyen el nombre "Marina Sanchez Carreño" y la ejecución informa de la reparación

#### Scenario: Caso no evidente
- **WHEN** la FAM publica un nombre como "Mar��a", donde el carácter roto no está entre dos vocales
- **THEN** el nombre se conserva sin modificar

### Requirement: Tolerancia a pruebas no reconocidas
Si una prueba tiene una estructura que el sistema no sabe interpretar, el sistema MUST seguir procesando el resto de la jornada y MUST informar de qué pruebas no se han podido leer.

#### Scenario: Prueba con estructura desconocida
- **WHEN** una de las pruebas de la jornada no puede interpretarse
- **THEN** el resto de pruebas se extraen correctamente y el resultado de la ejecución lista la prueba omitida

### Requirement: La licencia federativa no se publica
El número de licencia que aparece junto al nombre del atleta MUST NOT incluirse en los datos publicados en la web.

#### Scenario: Datos publicados sin licencia
- **WHEN** se generan los datos públicos de una jornada
- **THEN** ningún atleta incluye su número de licencia
