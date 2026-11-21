# historial-resultados Specification

## Purpose
Guardar de forma privada y acumulativa los resultados de los atletas del club en cada jornada, para seguir su evolución entre jornadas y temporadas.

## Requirements

### Requirement: Club propio configurable
El sistema MUST permitir configurar el club propio mediante uno o varios nombres, para cubrir las variantes con que puede figurar en la FAM.

#### Scenario: Variantes del nombre del club
- **WHEN** el club propio está configurado con los nombres "Atletismo Moralzarzal" y "At. Moralzarzal"
- **THEN** se consideran del club los atletas que figuren con cualquiera de esos dos nombres

### Requirement: Registro de resultados de la jornada
Al extraer una jornada con pruebas finalizadas, el sistema MUST añadir al historial una entrada por cada atleta del club y prueba finalizada, con: fecha, jornada, prueba, nombre, fecha de nacimiento, categoría, dorsal, temporada, MI de partida, resultado, puesto e intentos.

#### Scenario: Jornada finalizada
- **WHEN** se extrae una jornada finalizada en la que 12 atletas del club han hecho 15 pruebas en total
- **THEN** el historial recibe 15 entradas nuevas con los datos de cada atleta y prueba

#### Scenario: Atleta no presentado o sin marca
- **WHEN** un atleta del club figura con resultado "DNS", "DNF", "DQ" o "NM"
- **THEN** el historial guarda una entrada con ese texto literal como resultado y el puesto vacío

#### Scenario: Jornada sin resultados
- **WHEN** se extrae una jornada cuyas pruebas solo tienen lista de salida
- **THEN** el historial no se modifica

### Requirement: Sin duplicados al repetir la extracción
Repetir la extracción de una misma jornada MUST NOT duplicar entradas en el historial: las entradas de esa jornada se sustituyen por las nuevas.

#### Scenario: Extracción repetida
- **WHEN** se extrae dos veces la misma jornada finalizada
- **THEN** el historial contiene una sola entrada por atleta y prueba de esa jornada

### Requirement: Identificación estable del atleta
El sistema MUST identificar a cada atleta en el historial por su nombre normalizado (sin acentos, mayúsculas ni espacios sobrantes) junto con su fecha de nacimiento, de forma que sus resultados se agrupen entre jornadas y temporadas aunque cambien su licencia o su dorsal.

#### Scenario: Cambio de temporada
- **WHEN** un atleta aparece en una temporada con dorsal 144 y en la siguiente con dorsal 412 y otra licencia, con el mismo nombre y fecha de nacimiento
- **THEN** sus resultados de ambas temporadas se reconocen como del mismo atleta

#### Scenario: Diferencias de acentos
- **WHEN** el mismo atleta figura como "Tonó Pogaze Geveno" en una jornada y "Tono Pogazé Geveno" en otra, con la misma fecha de nacimiento
- **THEN** sus resultados se reconocen como del mismo atleta, mostrándose con su nombre tal como figura en la FAM

### Requirement: Historial privado
El historial MUST guardarse solo en el repositorio privado y MUST NOT publicarse en la web.

#### Scenario: Publicación de la web
- **WHEN** se publica la web tras una extracción
- **THEN** los ficheros del historial no están accesibles desde la web

### Requirement: Historial legible en una hoja de cálculo
El historial MUST poder abrirse directamente en una hoja de cálculo (Excel o similar) con una fila por atleta y prueba.

#### Scenario: Abrir en Excel
- **WHEN** se abre el fichero del historial en Excel
- **THEN** se ve una tabla con una fila por resultado y las columnas del registro, con acentos correctos
