# Spec Delta

## ADDED Requirements

### Requirement: Cabecera de la tabla de horarios
El sistema MUST reconocer una tabla de horarios por su cabecera, con las columnas «Prueba» y la de grupo o serie, aunque las etiquetas de sus columnas ocupen una o varias líneas dentro de su celda. Una tabla reconocida que no tenga la columna «Inicio» MUST seguir tratándose como una plantilla no reconocida.

#### Scenario: Etiquetas en una sola línea
- **WHEN** la cabecera dice «Acceso de Zona de calentamiento | Cámara de Llamadas | Acceso a Pista | Inicio | Prueba | Serie», con «Inicio», «Prueba» y «Serie» en la misma línea, como en la convocatoria de la jornada 14042
- **THEN** se leen los horarios de calentamiento, cámara, pista e inicio de cada serie o grupo

#### Scenario: Etiquetas en dos líneas
- **WHEN** la cabecera dice «Calentamiento | Cámara Llamadas | Acceso pista | Inicio prueba | Prueba | Serie», con «Inicio prueba», «Cámara Llamadas» y «Acceso pista» en dos líneas y «Inicio» más arriba que «Prueba», como en la convocatoria de la jornada 14058
- **THEN** se leen los horarios de calentamiento, cámara, pista e inicio de las 44 filas de sus tablas de carreras, longitud, peso y altura

#### Scenario: Varias tablas con la cabecera en dos líneas
- **WHEN** una página tiene las tablas de longitud, peso y altura, cada una con su cabecera en dos líneas
- **THEN** cada fila se lee con las columnas de su propia tabla

#### Scenario: Cabecera reconocida sin columna «Inicio»
- **WHEN** una tabla tiene las columnas «Prueba» y «Serie» pero ninguna «Inicio»
- **THEN** se trata como un PDF de formato no reconocido y ningún grupo recibe horarios

## MODIFIED Requirements

### Requirement: Tolerancia a fallos del PDF de horarios
Si el PDF no se puede descargar o no contiene ninguna tabla con las columnas «Inicio», «Prueba» y la de grupo o serie, el sistema MUST publicar igualmente la jornada sin horarios, dejar constancia en los datos de la jornada de que no se han podido leer e informarlo en la ejecución. Si el índice no enlaza ningún PDF, la jornada MUST publicarse sin horarios y con esa misma constancia. La constancia MUST indicar el caso (PDF no accesible, documento o PDF de formato no reconocido) sin detalle técnico.

#### Scenario: Descarga fallida
- **WHEN** el PDF enlazado responde con un error 404
- **THEN** la jornada se publica sin horarios, sus datos indican que el PDF no es accesible y la ejecución informa del error

#### Scenario: Petición rechazada por la FAM
- **WHEN** el enlace del PDF responde con un error 403 o la petición agota el tiempo de espera
- **THEN** la jornada se publica sin horarios y sus datos indican que el PDF no es accesible

#### Scenario: Plantilla de otro organizador
- **WHEN** la tabla del PDF no tiene columna «Inicio» o no tiene la de grupo o serie
- **THEN** ningún grupo recibe horarios y los datos de la jornada indican que el formato del PDF no se reconoce

#### Scenario: PDF dañado
- **WHEN** el fichero descargado empieza como un PDF pero no se puede abrir
- **THEN** la jornada se publica sin horarios y sus datos indican que el formato del PDF no se reconoce

#### Scenario: Respuesta que no es un PDF
- **WHEN** el enlace responde correctamente pero con una página web, por ejemplo un `.php`, en lugar de un PDF
- **THEN** la jornada se publica sin horarios, sus datos indican que el formato del documento no se reconoce y la ejecución informa de que la respuesta no es un PDF

#### Scenario: Tabla con solo inicio
- **WHEN** la única columna de hora de la tabla es «Inicio» y coincide con la que publica la FAM
- **THEN** el grupo recibe como único horario la hora de inicio

#### Scenario: Jornada sin PDF enlazado
- **WHEN** el índice de la jornada no contiene el enlace «Reglamento y horario»
- **THEN** la jornada se publica sin horarios, sus datos indican que el PDF no es accesible y la ejecución informa de que no hay enlace

#### Scenario: Datos publicados sin detalle técnico
- **WHEN** se inspeccionan los datos publicados de una jornada cuyos horarios no se han podido leer
- **THEN** indican cuál de los tres casos ha impedido leerlos, sin el tipo ni el mensaje del error
