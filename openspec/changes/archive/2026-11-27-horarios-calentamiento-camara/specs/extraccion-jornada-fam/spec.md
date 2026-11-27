# Spec Delta

## ADDED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
El sistema MUST leer el PDF «Reglamento y horario» enlazado en el índice de la jornada y MUST extraer, para cada grupo o serie, la hora de acceso a la zona de calentamiento, la de cámara de llamadas y la de acceso a pista. La hora de inicio MUST seguir siendo la que publica la FAM en la página de la prueba.

#### Scenario: Serie de una carrera
- **WHEN** el PDF contiene la fila "15:24 | 15:54 | 15:59 | 16:04 | 800m Femenino | Serie 2"
- **THEN** los datos de la "Serie 2" de "800m Femenino" incluyen calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04

#### Scenario: Varias pruebas comparten el mismo horario
- **WHEN** el PDF agrupa en una sola celda de horas "18:15 | 18:20 | 18:25 | 18:55 | Grupo B" las pruebas "Peso (3kg) Sub 18 Femenino", "Peso (3kg) Sub 16 Femenino", "Peso (4kg) Sub 16 Masculino" y "Peso (5kg) Sub 18 Masculino"
- **THEN** el "Grupo B" de cada una de esas cuatro pruebas incluye calentamiento 18:15, cámara 18:20 y pista 18:25, y su "Grupo A" conserva los suyos

#### Scenario: Tabla que continúa en otra página
- **WHEN** las series de una carrera continúan en la página siguiente del PDF sin repetir la cabecera de la tabla
- **THEN** los horarios de esas series se extraen igual que los de la primera página

#### Scenario: Versión corregida del PDF
- **WHEN** la FAM publica una nueva versión del PDF y el índice pasa a enlazarla
- **THEN** la siguiente extracción de la jornada usa los horarios de la versión enlazada en ese momento

### Requirement: Horarios validados contra la FAM
El sistema MUST asignar cada fila del PDF al grupo con la misma descripción de prueba y el mismo nombre de grupo, y MUST aceptar sus horarios solo si su hora de inicio coincide con la del grupo y las horas no van hacia atrás (calentamiento, cámara, pista e inicio). En cualquier otro caso el grupo MUST quedar sin horarios, sin elegir entre valores dudosos.

#### Scenario: Mismo nombre de grupo en pruebas distintas
- **WHEN** "Longitud Femenino" y "Longitud Masculino" tienen un "Grupo A" con horarios distintos en el PDF
- **THEN** cada "Grupo A" recibe los horarios de su propia prueba

#### Scenario: La hora de inicio no coincide
- **WHEN** el PDF da inicio 10:00 para un grupo que la FAM publica a las 09:30
- **THEN** ese grupo queda sin horarios

#### Scenario: Celda con dos valores
- **WHEN** la celda de calentamiento de un grupo contiene "11:00" y "10:00"
- **THEN** ese grupo queda sin horarios y no se elige ninguno de los dos valores

#### Scenario: Horas fuera de orden
- **WHEN** el PDF da para un grupo calentamiento 11:00, cámara 10:05, pista 10:10 e inicio 10:30
- **THEN** ese grupo queda sin horarios

#### Scenario: Grupo sin fila en el PDF
- **WHEN** un grupo de la FAM no tiene ninguna fila equivalente en el PDF
- **THEN** ese grupo queda sin horarios

### Requirement: Informe de los horarios leídos
La ejecución MUST indicar cuántos grupos de la jornada han recibido horarios sobre el total, y MUST listar cada grupo sin horarios con su motivo, destacando los que tienen atletas del club propio. MUST informar también de las filas del PDF que no corresponden a ningún grupo.

#### Scenario: Todos identificados
- **WHEN** los 33 grupos de la jornada 14042 reciben horarios
- **THEN** la ejecución indica "33 de 33 grupos" y no lista ningún grupo

#### Scenario: Grupo del club sin identificar
- **WHEN** "Longitud Sub 12 Femenino - Grupo F" queda sin horarios por una celda ambigua y tiene atletas del club propio
- **THEN** la ejecución lo lista con el motivo y lo destaca como grupo del club propio

### Requirement: Tolerancia a fallos del PDF de horarios
Si el PDF no se puede descargar o su plantilla no tiene las cuatro columnas de hora (calentamiento, cámara, pista e inicio), el sistema MUST publicar igualmente la jornada sin horarios, dejar constancia en los datos de la jornada de que no se han podido leer e informarlo en la ejecución. Si el índice no enlaza ningún PDF, la jornada MUST publicarse sin horarios y sin esa constancia.

#### Scenario: Descarga fallida
- **WHEN** el PDF enlazado responde con un error 404
- **THEN** la jornada se publica sin horarios, sus datos indican que no se han podido leer y la ejecución informa del error

#### Scenario: Plantilla de otro organizador
- **WHEN** el PDF solo tiene las columnas "Acceso" e "Inicio"
- **THEN** se trata como un PDF no legible: ningún grupo recibe horarios y los datos de la jornada lo indican

#### Scenario: Jornada sin PDF enlazado
- **WHEN** el índice de la jornada no contiene el enlace «Reglamento y horario»
- **THEN** la jornada se publica sin horarios y sus datos no indican ningún error
