# Spec Delta

## ADDED Requirements

### Requirement: Horas omitidas por celda dudosa
Una hora cuya celda esté vacía o tenga varios valores MUST omitirse, sin elegir entre ellos, y las demás horas del grupo MUST conservarse. Si no queda ninguna, el grupo MUST quedar sin horarios.

#### Scenario: Celda vacía
- **WHEN** a la fila de un grupo le falta la hora de pista y las demás son válidas
- **THEN** el grupo recibe calentamiento y cámara, sin hora de pista

#### Scenario: Falta la hora de inicio
- **WHEN** la celda de inicio está vacía y las demás horas no son posteriores a la hora que publica la FAM
- **THEN** el grupo recibe esas horas y mantiene como inicio el de la FAM

#### Scenario: Ninguna hora legible
- **WHEN** todas las celdas de hora de un grupo están vacías o tienen varios valores
- **THEN** ese grupo queda sin horarios

## MODIFIED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
El sistema MUST leer el PDF «Reglamento y horario» enlazado en el índice de la jornada y MUST extraer, para cada grupo o serie, las horas de acceso a la zona de calentamiento, de cámara de llamadas y de acceso a pista que su tabla dé. Salvo en las tablas de «Acceso» e «Inicio», la hora de inicio MUST seguir siendo la que publica la FAM en la página de la prueba.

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

#### Scenario: Tabla sin alguna columna
- **WHEN** la tabla tiene las columnas de cámara de llamadas e inicio, pero no las de calentamiento ni pista
- **THEN** cada grupo identificado recibe la hora de cámara y ninguna de calentamiento ni de pista

### Requirement: Horarios validados contra la FAM
El sistema MUST asignar cada fila del PDF al grupo con la misma descripción de prueba y el mismo nombre de grupo. El grupo MUST quedar sin horarios si hay filas distintas para él, si las horas que se mostrarían van hacia atrás (calentamiento, cámara, pista e inicio) o si, salvo en las tablas de «Acceso» e «Inicio», la celda de inicio tiene un único valor que no coincide con el de la FAM.

#### Scenario: Mismo nombre de grupo en pruebas distintas
- **WHEN** "Longitud Femenino" y "Longitud Masculino" tienen un "Grupo A" con horarios distintos en el PDF
- **THEN** cada "Grupo A" recibe los horarios de su propia prueba

#### Scenario: La hora de inicio no coincide
- **WHEN** el PDF de una tabla con calentamiento o pista da inicio 10:00 para un grupo que la FAM publica a las 09:30
- **THEN** ese grupo queda sin horarios

#### Scenario: Horas fuera de orden
- **WHEN** el PDF da para un grupo calentamiento 11:00, cámara 10:05, pista 10:10 e inicio 10:30
- **THEN** ese grupo queda sin horarios

#### Scenario: Grupo sin fila en el PDF
- **WHEN** un grupo de la FAM no tiene ninguna fila equivalente en el PDF
- **THEN** ese grupo queda sin horarios

#### Scenario: Celda con dos valores
- **WHEN** la celda de calentamiento de un grupo contiene "11:00" y "10:00" y las demás dan cámara 10:05, pista 10:10 e inicio 10:30, igual que la FAM
- **THEN** el grupo recibe cámara 10:05 y pista 10:10, sin hora de calentamiento

### Requirement: Horarios de convocatorias con acceso e inicio
Cuando las únicas columnas de hora de la tabla de la convocatoria sean «Acceso» e «Inicio», el sistema MUST asignar cada fila al grupo con la misma descripción de prueba y nombre de grupo y MUST tomar la hora de «Acceso» como la de cámara de llamadas. Si «Inicio» tiene un único valor, la hora de inicio del grupo MUST ser la de la convocatoria; si no, MUST conservarse la de la FAM. El grupo MUST quedar sin horarios si la cámara es posterior al inicio, si hay filas distintas para él o si no queda ninguna hora.

#### Scenario: La FAM publica como inicio la hora de acceso
- **WHEN** la convocatoria da acceso 09:30 e inicio 10:00 al "Grupo A" de "Jabalina (600g) Sub 16 Masculino" y la FAM lo publica a las 09:30
- **THEN** el grupo queda con cámara 09:30 e inicio 10:00

#### Scenario: El inicio ya coincide
- **WHEN** la convocatoria da acceso 11:55 e inicio 12:10 y la FAM publica el grupo a las 12:10
- **THEN** el grupo mantiene el inicio 12:10 y recibe la cámara 11:55

#### Scenario: Hora de la prueba
- **WHEN** la convocatoria da para los grupos de una prueba los inicios 11:50 y 13:05
- **THEN** la hora de la prueba es las 11:50

#### Scenario: Fila dudosa
- **WHEN** el acceso es posterior al inicio, hay filas distintas para el mismo grupo o no hay ninguna fila
- **THEN** el grupo queda sin horarios y conserva la hora publicada por la FAM

#### Scenario: Inicio dudoso
- **WHEN** la celda de inicio está vacía o tiene dos horas, la de acceso dice 09:30 y la FAM publica el grupo a las 10:00
- **THEN** el grupo recibe la cámara 09:30 y conserva como inicio las 10:00

#### Scenario: Acceso dudoso
- **WHEN** la celda de acceso está vacía o tiene dos horas y la de inicio dice 10:00
- **THEN** el grupo queda sin hora de cámara y con inicio 10:00

### Requirement: Informe de los horarios leídos
La ejecución MUST indicar cuántos grupos de la jornada han recibido horarios sobre el total, y MUST listar cada grupo sin horarios con su motivo y cada grupo al que le falte alguna hora de las columnas de su tabla, destacando los que tienen atletas del club propio. MUST informar de las columnas de calentamiento, cámara o pista que no tenga una tabla que no sea de «Acceso» e «Inicio», y de las filas del PDF que no corresponden a ningún grupo.

#### Scenario: Todos identificados
- **WHEN** los 33 grupos de la jornada 14042 reciben sus cuatro horas
- **THEN** la ejecución indica "33 de 33 grupos" y no lista ningún grupo

#### Scenario: Grupo del club sin identificar
- **WHEN** un grupo con atletas del club propio queda sin horarios
- **THEN** la ejecución lo lista con el motivo y lo destaca como grupo del club propio

#### Scenario: Grupo con horas incompletas
- **WHEN** "Longitud Sub 12 Femenino - Grupo F" recibe sus horas salvo la de calentamiento, por una celda ambigua, y tiene atletas del club propio
- **THEN** la ejecución lo lista indicando la hora que falta y el motivo, destacado como grupo del club propio

#### Scenario: Columna ausente
- **WHEN** la tabla tiene calentamiento, cámara e inicio, pero no la columna de pista
- **THEN** la ejecución avisa de que la tabla no tiene la columna de pista

### Requirement: Tolerancia a fallos del PDF de horarios
Si el PDF no se puede descargar o no contiene ninguna tabla con las columnas «Inicio», «Prueba» y la de grupo o serie, el sistema MUST publicar igualmente la jornada sin horarios, dejar constancia en los datos de la jornada de que no se han podido leer e informarlo en la ejecución. Si el índice no enlaza ningún PDF, la jornada MUST publicarse sin horarios y sin esa constancia.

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
- **THEN** la jornada se publica sin horarios y sus datos no indican ningún error
