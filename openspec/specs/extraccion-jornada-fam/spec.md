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
- **THEN** se retiran las jornadas de más de una semana, se hace un único commit con los datos de la web, solo si hay cambios, y se sube al repositorio para que la web se actualice, sin dejar rastro de las jornadas retiradas en el historial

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

### Requirement: Alcance de los datos publicados
El sistema MUST permitir configurar, en el fichero de configuración del club, si los datos publicados incluyen solo a los atletas del club propio o a los de todos los clubes, y MUST usar «todos los clubes» cuando no se indique. Con «solo mi club», los atletas de otros clubes MUST NOT aparecer en ningún dato publicado ni guardado en el repositorio.

#### Scenario: Solo mi club
- **WHEN** el alcance es «solo mi club» y se extrae una jornada con atletas de varios clubes
- **THEN** los datos de la jornada y su fichero compartible contienen únicamente a los atletas del club propio

#### Scenario: Todos los clubes
- **WHEN** el alcance es «todos los clubes»
- **THEN** los datos de la jornada contienen a los atletas de todos los clubes

#### Scenario: Alcance sin indicar
- **WHEN** la configuración del club no indica el alcance
- **THEN** se publican los atletas de todos los clubes

#### Scenario: Pruebas sin atletas del club
- **WHEN** el alcance es «solo mi club» y en una prueba o grupo no participa ningún atleta del club
- **THEN** esa prueba o grupo no aparece en los datos publicados

#### Scenario: Estado de la jornada
- **WHEN** el alcance es «solo mi club» y las pruebas del club están finalizadas pero otras pruebas de la jornada no
- **THEN** el estado publicado de la jornada es el de la jornada completa («En curso»), no el de las pruebas del club

#### Scenario: Aviso por correo
- **WHEN** el alcance es «solo mi club» y se publica una jornada con avisos por correo a otros clubes suscritos
- **THEN** los avisos se envían igualmente con los atletas de cada club suscrito

### Requirement: Jornada sin participación del club
Con alcance «solo mi club», si en una jornada no participa ningún atleta del club, el sistema MUST NOT publicar esa jornada y MUST avisarlo en el resultado de la ejecución, sin impedir el resto del proceso.

#### Scenario: El club no participa
- **WHEN** se extrae una jornada en la que no figura ningún atleta del club y el alcance es «solo mi club»
- **THEN** no se escribe ningún dato de esa jornada, la ejecución avisa de que el club no participa y se envían los avisos por correo a los demás clubes suscritos

### Requirement: Configuración del alcance válida
El sistema MUST rechazar un alcance que no sea «solo mi club» ni «todos los clubes», y MUST rechazar «solo mi club» cuando no haya ningún nombre de club configurado, terminando con un error que indique el problema y sin modificar ningún dato.

#### Scenario: Alcance desconocido
- **WHEN** la configuración indica un alcance que no existe
- **THEN** la extracción termina con un error que lo señala y no se modifica ningún dato

#### Scenario: Solo mi club sin nombres
- **WHEN** el alcance es «solo mi club» y la lista de nombres del club está vacía
- **THEN** la extracción termina con un error que indica que faltan los nombres del club y no se modifica ningún dato

### Requirement: Club propio configurable
El sistema MUST permitir configurar el club propio mediante uno o varios nombres, para cubrir las variantes con que puede figurar en la FAM, y MUST avisar cuando en una jornada figure un club de nombre parecido al configurado pero que no coincide.

#### Scenario: Variantes del nombre del club
- **WHEN** el club propio está configurado con los nombres "Atletismo Moralzarzal" y "At. Moralzarzal"
- **THEN** se consideran del club los atletas que figuren con cualquiera de esos dos nombres

#### Scenario: Nombre parecido sin configurar
- **WHEN** la jornada contiene el club "A. Moralzarzal", que no coincide con ninguno de los nombres configurados pero se parece
- **THEN** la ejecución avisa de que ese club se parece al configurado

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
