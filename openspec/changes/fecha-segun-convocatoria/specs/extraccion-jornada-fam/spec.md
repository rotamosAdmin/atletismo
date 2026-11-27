# Spec Delta

## ADDED Requirements

### Requirement: Fecha según la convocatoria
Cuando la convocatoria («Reglamento y horario») indique en su primera página un único día («DÍA: dd/mm/aaaa»), el sistema MUST usar esa fecha como la de la jornada, sus pruebas y sus grupos, aunque las páginas de la FAM publiquen otra. Si la convocatoria no indica un único día, MUST usar las fechas de las páginas.

#### Scenario: La página y la convocatoria no coinciden
- **WHEN** las páginas de una jornada indican el 02/12/2026 y su convocatoria «DÍA: 28/11/2026»
- **THEN** la jornada, sus pruebas y sus grupos quedan con fecha 28/11/2026

#### Scenario: Escrito sin tilde
- **WHEN** la convocatoria indica «DIA: 28/11/2026»
- **THEN** se toma la fecha 28/11/2026

#### Scenario: Convocatoria con tabla no reconocida
- **WHEN** la convocatoria indica su día pero su tabla de horarios no se puede interpretar
- **THEN** la fecha se toma igualmente de la convocatoria

#### Scenario: Convocatoria sin un único día
- **WHEN** la convocatoria no tiene la línea del día o indica más de una fecha
- **THEN** la jornada conserva las fechas de las páginas de la FAM

#### Scenario: Retención con la fecha corregida
- **WHEN** se publica una jornada cuya fecha se ha tomado de la convocatoria
- **THEN** las jornadas que se retiran se calculan a partir de esa fecha

### Requirement: Conservación de la fecha de la convocatoria
Si en una extracción no se puede obtener la fecha de la convocatoria, el sistema MUST conservar la que obtuvo de ella en una extracción anterior ya guardada de la misma jornada, e informarlo. Si no hay ninguna, MUST usar la de las páginas de la FAM.

#### Scenario: Fallo posterior de la descarga
- **WHEN** una jornada guardada tomó de la convocatoria el 28/11/2026 y en una extracción posterior el PDF responde con un error 404
- **THEN** la jornada sigue con fecha 28/11/2026 y la ejecución lo indica

#### Scenario: La convocatoria cambia de fecha
- **WHEN** una jornada guardada tomó de la convocatoria una fecha y la versión actual del PDF indica otra
- **THEN** la jornada pasa a la fecha de la versión actual

#### Scenario: Sin fecha anterior
- **WHEN** la convocatoria no se puede leer y no hay ninguna fecha anterior tomada de ella
- **THEN** la jornada usa la fecha de las páginas de la FAM

### Requirement: Horarios de convocatorias con acceso e inicio
Cuando la tabla de la convocatoria tenga solo las columnas de hora «Acceso» e «Inicio», el sistema MUST asignar cada fila al grupo con la misma descripción de prueba y nombre de grupo. Si cada hora tiene un único valor y el acceso no es posterior al inicio, el grupo MUST recibir la hora de acceso y su hora de inicio MUST ser la de la convocatoria.

#### Scenario: La FAM publica como inicio la hora de acceso
- **WHEN** la convocatoria da acceso 09:30 e inicio 10:00 al "Grupo A" de "Jabalina (600g) Sub 16 Masculino" y la FAM lo publica a las 09:30
- **THEN** el grupo queda con acceso 09:30 e inicio 10:00

#### Scenario: El inicio ya coincide
- **WHEN** la convocatoria da acceso 11:55 e inicio 12:10 y la FAM publica el grupo a las 12:10
- **THEN** el grupo mantiene el inicio 12:10 y recibe el acceso 11:55

#### Scenario: Hora de la prueba
- **WHEN** la convocatoria da para los grupos de una prueba los inicios 11:50 y 13:05
- **THEN** la hora de la prueba es las 11:50

#### Scenario: Fila dudosa
- **WHEN** una celda tiene dos horas, falta una hora, el acceso es posterior al inicio, hay filas distintas para el mismo grupo o no hay ninguna fila
- **THEN** el grupo queda sin horarios y conserva la hora publicada por la FAM

### Requirement: Informe de fechas y horas sustituidas
La ejecución MUST indicar cuándo la fecha de la convocatoria difiere de la de las páginas de la FAM, y MUST listar cada grupo cuya hora de inicio se haya sustituido, con la hora anterior y la nueva, destacando los que tienen atletas del club propio.

#### Scenario: Fecha distinta
- **WHEN** la convocatoria indica el 28/11/2026 y las páginas el 02/12/2026
- **THEN** la ejecución avisa mostrando las dos fechas

#### Scenario: Hora sustituida de un grupo del club
- **WHEN** el inicio de un grupo con atletas del club propio pasa de 09:30 a 10:00
- **THEN** la ejecución lo destaca con la prueba, el grupo y las dos horas

## MODIFIED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
El sistema MUST leer el PDF «Reglamento y horario» enlazado en el índice de la jornada y MUST extraer, para cada grupo o serie, la hora de acceso a la zona de calentamiento, la de cámara de llamadas y la de acceso a pista. Con esa tabla de cuatro horas, la hora de inicio MUST seguir siendo la que publica la FAM en la página de la prueba.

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
En las tablas de cuatro horas, el sistema MUST asignar cada fila del PDF al grupo con la misma descripción de prueba y el mismo nombre de grupo, y MUST aceptar sus horarios solo si su hora de inicio coincide con la del grupo y las horas no van hacia atrás (calentamiento, cámara, pista e inicio). En cualquier otro caso el grupo MUST quedar sin horarios, sin elegir entre valores dudosos.

#### Scenario: Mismo nombre de grupo en pruebas distintas
- **WHEN** "Longitud Femenino" y "Longitud Masculino" tienen un "Grupo A" con horarios distintos en el PDF
- **THEN** cada "Grupo A" recibe los horarios de su propia prueba

#### Scenario: La hora de inicio no coincide
- **WHEN** el PDF de cuatro horas da inicio 10:00 para un grupo que la FAM publica a las 09:30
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

### Requirement: Tolerancia a fallos del PDF de horarios
Si el PDF no se puede descargar o su tabla no tiene ni las cuatro columnas de hora (calentamiento, cámara, pista e inicio) ni las de «Acceso» e «Inicio», el sistema MUST publicar igualmente la jornada sin horarios, dejar constancia en los datos de la jornada de que no se han podido leer e informarlo en la ejecución. Si el índice no enlaza ningún PDF, la jornada MUST publicarse sin horarios y sin esa constancia.

#### Scenario: Descarga fallida
- **WHEN** el PDF enlazado responde con un error 404
- **THEN** la jornada se publica sin horarios, sus datos indican que no se han podido leer y la ejecución informa del error

#### Scenario: Plantilla de otro organizador
- **WHEN** la tabla del PDF no tiene ninguno de los dos juegos de columnas reconocidos, por ejemplo solo "Inicio"
- **THEN** se trata como un PDF no legible: ningún grupo recibe horarios y los datos de la jornada lo indican

#### Scenario: Jornada sin PDF enlazado
- **WHEN** el índice de la jornada no contiene el enlace «Reglamento y horario»
- **THEN** la jornada se publica sin horarios y sus datos no indican ningún error
