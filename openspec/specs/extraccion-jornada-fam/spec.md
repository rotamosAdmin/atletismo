# extraccion-jornada-fam Specification

## Purpose
Convertir una jornada publicada en la web de resultados en directo de la Federación de Atletismo de Madrid en datos estructurados (pruebas, grupos, atletas, marcas y resultados) a partir de su URL.

## Requirements

### Requirement: Lanzamiento a partir de la URL de la jornada
En el lanzamiento bajo demanda, el sistema MUST aceptar como única entrada la URL del índice de una jornada (`.../resultadosDirecto/<id>/index.html`) y MUST poder lanzarse con un único comando desde un ordenador con conexión a la web de la FAM, publicando el resultado sin más pasos manuales. El modo automático MAY obtener esas URL de la portada de la FAM.

#### Scenario: Lanzamiento con URL válida
- **WHEN** se lanza la extracción con la URL `https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html`
- **THEN** se generan los datos de la jornada 14036 y quedan disponibles para la web de consulta

#### Scenario: Publicación
- **WHEN** se lanza la extracción indicando que se publique
- **THEN** se retiran las jornadas de más de una semana, se hace un único commit con los datos de la web, solo si hay cambios, y se sube al repositorio para que la web se actualice, sin dejar rastro de las jornadas retiradas en el historial

#### Scenario: URL no válida
- **WHEN** se lanza la extracción con una URL que no corresponde a un índice de resultados en directo de la FAM
- **THEN** la extracción termina con un error que indica que la URL no es válida y no se modifica ningún dato existente

#### Scenario: Modo automático
- **WHEN** se lanza el modo automático
- **THEN** no hace falta indicar ninguna URL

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
Cuando las únicas columnas de hora de la tabla sean «Acceso» e «Inicio», el sistema MUST asignar cada fila al grupo con la misma descripción de prueba y nombre y tomar «Acceso» como la hora de cámara de llamadas. El inicio del grupo MUST ser el de la convocatoria si tiene un único valor, y el de la FAM si no. El grupo MUST quedar sin horarios si la cámara es posterior al inicio, hay filas distintas para él o no queda ninguna hora.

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

### Requirement: Informe de fechas y horas sustituidas
La ejecución MUST indicar cuándo la fecha de la convocatoria difiere de la de las páginas de la FAM, y MUST listar cada grupo cuya hora de inicio se haya sustituido, con la hora anterior y la nueva, destacando los que tienen atletas del club propio.

#### Scenario: Fecha distinta
- **WHEN** la convocatoria indica el 28/11/2026 y las páginas el 02/12/2026
- **THEN** la ejecución avisa mostrando las dos fechas

#### Scenario: Hora sustituida de un grupo del club
- **WHEN** el inicio de un grupo con atletas del club propio pasa de 09:30 a 10:00
- **THEN** la ejecución lo destaca con la prueba, el grupo y las dos horas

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

### Requirement: Hora de los datos publicados
La hora de los datos de una jornada MUST ser la de la extracción que cambió por última vez sus datos publicados. Si una extracción obtiene los mismos datos que los guardados, MUST conservar la hora anterior.

#### Scenario: Relanzar sin cambios
- **WHEN** se publica a las 18:00 una jornada guardada a las 16:45 y la FAM no ha cambiado nada
- **THEN** la jornada conserva las 16:45 y la publicación termina sin commit, indicando que no hay cambios

#### Scenario: Relanzar con cambios
- **WHEN** se publica a las 18:00 una jornada guardada a las 16:45 y un atleta publicado ha cambiado de calle
- **THEN** la hora de los datos pasa a ser las 18:00

#### Scenario: Cambia solo la presentación
- **WHEN** se publica sin cambios en los datos después de modificar el código de la web
- **THEN** se actualiza el fichero compartible y la hora de los datos se conserva
