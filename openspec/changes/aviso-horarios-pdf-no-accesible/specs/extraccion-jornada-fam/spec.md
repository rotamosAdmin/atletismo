# Spec Delta

## MODIFIED Requirements

### Requirement: Tolerancia a fallos del PDF de horarios
Si el PDF no se puede descargar o no contiene ninguna tabla con las columnas «Inicio», «Prueba» y la de grupo o serie, el sistema MUST publicar igualmente la jornada sin horarios, dejar constancia en los datos de la jornada de que no se han podido leer e informarlo en la ejecución. Si el índice no enlaza ningún PDF, la jornada MUST publicarse sin horarios y con esa misma constancia.

#### Scenario: Descarga fallida
- **WHEN** el PDF enlazado responde con un error 404
- **THEN** la jornada se publica sin horarios, sus datos indican que no se han podido leer y la ejecución informa del error

#### Scenario: Plantilla de otro organizador
- **WHEN** la tabla del PDF no tiene columna «Inicio» o no tiene la de grupo o serie
- **THEN** se trata como un PDF no legible: ningún grupo recibe horarios y los datos de la jornada lo indican

#### Scenario: Tabla con solo inicio
- **WHEN** la única columna de hora de la tabla es «Inicio» y coincide con la que publica la FAM
- **THEN** el grupo recibe como único horario la hora de inicio

#### Scenario: Jornada sin PDF enlazado
- **WHEN** el índice de la jornada no contiene el enlace «Reglamento y horario»
- **THEN** la jornada se publica sin horarios, sus datos indican que no se han podido leer y la ejecución informa de que no hay enlace
