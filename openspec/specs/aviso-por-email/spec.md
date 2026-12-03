# aviso-por-email Specification

## Purpose
Enviar por correo a cada club suscrito un PDF con la hora de comienzo de las pruebas en que compiten sus atletas y quiénes van, para que lo reciban sin tener que abrir la web.

## Requirements

### Requirement: Clubes suscritos configurables
El sistema MUST permitir configurar, en un fichero que no se publica en la web, los clubes que quieren recibir el aviso, cada uno con uno o varios nombres (variantes con que puede figurar en la FAM) y una o varias direcciones de correo.

#### Scenario: Club con varias direcciones y nombres
- **WHEN** un club está configurado con los nombres "Atletismo Moralzarzal" y "At. Moralzarzal" y con dos direcciones de correo
- **THEN** se considera de ese club a cualquier atleta que figure con alguno de los dos nombres, y el aviso se envía a las dos direcciones en un único correo

#### Scenario: Fichero de avisos ausente
- **WHEN** se publica una jornada y no existe el fichero de clubes suscritos
- **THEN** la publicación termina con normalidad y no se envía ningún correo

### Requirement: Envío solo si el club compite
Al publicar una jornada, el sistema MUST enviar el aviso únicamente a los clubes suscritos que tengan al menos un atleta en la jornada.

#### Scenario: Club con atletas en la jornada
- **WHEN** se publica una jornada con 12 atletas de un club suscrito
- **THEN** ese club recibe un correo con su PDF

#### Scenario: Club sin atletas en la jornada
- **WHEN** se publica una jornada en la que un club suscrito no tiene ningún atleta
- **THEN** ese club no recibe ningún correo

### Requirement: Contenido del PDF
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por la fecha y la hora del grupo del club, como en la web. Para cada prueba MUST destacar la hora del grupo del club (o la de la prueba si el grupo no tiene) y mostrar la descripción, el grupo y los atletas del club con nombre, dorsal, categoría, calle u orden y MI, ordenados por calle u orden como en la web. MUST indicar «Inicio prueba general: X» si la prueba empieza a otra hora. Cada prueba MUST separarse visiblemente de la anterior de su misma columna. MUST NOT incluir resultados, puestos, licencias, nacimiento ni atletas de otros clubes.

#### Scenario: Pruebas ordenadas por hora
- **WHEN** un club tiene atletas en una prueba a las 10:15 y en otra a las 09:30
- **THEN** en el PDF la prueba de las 09:30 aparece antes que la de las 10:15

#### Scenario: Orden por la hora del grupo, no de la prueba
- **WHEN** un club tiene atletas en la serie 4 de una prueba que empieza a las 16:00, con la serie a las 16:40, y en otra prueba que empieza a las 16:20 con su grupo a las 16:20
- **THEN** en el PDF la prueba del grupo de las 16:20 aparece antes que la de la serie de las 16:40

#### Scenario: Orden por la fecha del grupo
- **WHEN** un club tiene atletas en un grupo del 29/11/2026 a las 10:00 y en otro del 28/11/2026 a las 17:00
- **THEN** en el PDF el grupo del 28/11/2026 aparece antes que el del 29/11/2026

#### Scenario: Atletas de otros clubes
- **WHEN** en una prueba compiten atletas del club suscrito y de otros clubes
- **THEN** el PDF del club solo muestra a los atletas de su club

#### Scenario: Marca personal de cada atleta
- **WHEN** un atleta del club tiene la MI "8.86" en una prueba
- **THEN** el PDF muestra "8.86" junto a ese atleta en esa prueba

#### Scenario: Atleta sin marca personal
- **WHEN** un atleta del club no tiene MI en una prueba
- **THEN** el PDF muestra "Sin MI" junto a ese atleta en esa prueba

#### Scenario: Calle u orden de salida
- **WHEN** un atleta tiene la calle 5 en una serie y otro tiene el orden 3 en un concurso
- **THEN** el PDF muestra "Calle 5" junto al primero y "Orden 3" junto al segundo

#### Scenario: Atletas ordenados como en la web
- **WHEN** en una serie los atletas del club tienen las calles 6 y 2 y los dorsales 101 y 205 respectivamente
- **THEN** en el PDF aparece primero el atleta de la calle 2, aunque su dorsal sea mayor

#### Scenario: Grupo que empieza después que la prueba
- **WHEN** una prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el PDF destaca 16:25 como hora de esa prueba y muestra además «Inicio prueba general: 16:05»

#### Scenario: Grupo que empieza con la prueba
- **WHEN** una prueba y el grupo del club empiezan a las 10:00
- **THEN** el PDF destaca 10:00 y no muestra «Inicio prueba general»

#### Scenario: Separación entre pruebas
- **WHEN** el PDF de un club lleva varias pruebas
- **THEN** entre cada prueba y la siguiente de la misma columna hay una línea horizontal, que no aparece antes de la primera prueba de cada columna

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, fechas de nacimiento y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos

### Requirement: Resumen en el cuerpo del correo
El cuerpo del correo MUST incluir la misma información que el PDF, por prueba y en el mismo orden (por la fecha y la hora del grupo del club), de modo que se pueda entender sin abrir el adjunto, incluidas la MI y la calle u orden de salida de cada atleta. La hora destacada de cada prueba MUST ser la misma que en el PDF. MUST ofrecerla en dos versiones equivalentes dentro del mismo mensaje: texto plano y HTML con formato sencillo (título de la jornada y cada prueba resaltados). MUST NOT incluir ningún dato que el PDF no lleve.

#### Scenario: Correo legible sin abrir el adjunto
- **WHEN** un club recibe el aviso y no abre el PDF
- **THEN** en el cuerpo del correo ve, por cada prueba, la hora del grupo del club, la descripción, el grupo y los atletas del club con su dorsal, su calle u orden y su MI

#### Scenario: Hora del grupo en el correo
- **WHEN** una prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el texto plano y el HTML del correo destacan 16:25 como hora de esa prueba y muestran además «Inicio prueba general: 16:05»

#### Scenario: Versión con formato y versión de texto
- **WHEN** se genera el aviso de un club
- **THEN** el correo contiene una versión en texto plano y otra en HTML con el título de la jornada y cada prueba resaltados, y ambas llevan las mismas pruebas, horas, atletas, calles u órdenes y MI

#### Scenario: Mismos datos que el PDF
- **WHEN** se genera el aviso de un club
- **THEN** el cuerpo del correo y el PDF contienen las mismas pruebas en el mismo orden, con las mismas horas, atletas, calles u órdenes y MI, y ninguno incluye resultados ni licencias

### Requirement: Cada club recibe solo su documento
El sistema MUST enviar un correo independiente por club, con un PDF que contenga únicamente datos de ese club, y MUST NOT revelar a un club las direcciones de correo de otro.

#### Scenario: Dos clubes suscritos en la misma jornada
- **WHEN** compiten dos clubes suscritos
- **THEN** cada uno recibe su propio correo con su propio PDF, y ninguno ve la dirección del otro

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado la fecha de la jornada o alguna hora, horario de calentamiento, cámara o pista, prueba, atleta, calle, orden o MI del club, o si el aviso pasa a llevar o a dejar de llevar el error de lectura de horarios, o cambia su texto.

#### Scenario: Relanzar con resultados
- **WHEN** se ha enviado el aviso de una jornada y se vuelve a publicar la misma jornada con resultados
- **THEN** no se envía ningún correo, porque el contenido del PDF no ha cambiado

#### Scenario: Cambio de fecha
- **WHEN** se ha enviado el aviso de una jornada con fecha 02/12/2026 y, al volver a publicarla, su fecha es 28/11/2026
- **THEN** el club recibe un nuevo correo con la fecha 28/11/2026

#### Scenario: Cambio de hora o de atletas
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la hora de una prueba o se añade un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de calle u orden
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, un atleta del club pasa de la calle 3 a la calle 5
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de marca personal
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la MI de un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Horarios corregidos por la FAM
- **WHEN** se ha enviado el aviso con un grupo sin alguna de sus horas y, al volver a publicar la jornada, la FAM ha corregido su PDF y el grupo ya la tiene
- **THEN** el club recibe un nuevo correo completo con los horarios

#### Scenario: Primer aviso con el PDF no legible
- **WHEN** no se ha enviado ningún aviso de la jornada y el PDF de la FAM se descarga pero no se reconoce su tabla de horarios
- **THEN** el club recibe el aviso con «Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior»

#### Scenario: Primer aviso con un documento que no es un PDF
- **WHEN** no se ha enviado ningún aviso de la jornada y el enlace de horarios responde con una página web en lugar de un PDF
- **THEN** el club recibe el aviso con «Error verificando horarios de cámara de llamada (formato de documento no reconocido), recomendada verificación manual posterior»

#### Scenario: Primer aviso con el PDF no accesible
- **WHEN** no se ha enviado ningún aviso de la jornada y el PDF de la FAM no se puede descargar
- **THEN** el club recibe el aviso con «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior»

#### Scenario: Fallo posterior del PDF
- **WHEN** se ha enviado el aviso con horarios y, al volver a publicar la jornada, el PDF de la FAM no se puede descargar
- **THEN** el club recibe un nuevo aviso con «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior»

#### Scenario: Mismo error repetido
- **WHEN** se ha enviado el aviso con el error de lectura de horarios y se vuelve a publicar la jornada con el mismo error
- **THEN** no se envía ningún correo al club, porque el contenido no ha cambiado

#### Scenario: Del enlace roto a sin enlace
- **WHEN** se ha enviado el aviso con el error porque el PDF no se podía descargar y, al volver a publicar, la jornada ya no enlaza ningún PDF
- **THEN** no se envía ningún correo al club, porque el aviso dice lo mismo

#### Scenario: Cambia el caso del error
- **WHEN** se ha enviado el aviso con el error de PDF no accesible y, al volver a publicar, el PDF se descarga pero no se reconoce su formato
- **THEN** el club recibe un nuevo aviso con el texto de formato del PDF no reconocido

#### Scenario: Aviso enviado con el texto anterior
- **WHEN** se ha enviado el aviso con el texto de error anterior, o sin mensaje porque no había enlace, y se vuelve a publicar la jornada en lista de salida
- **THEN** el club recibe un nuevo aviso con el texto actual

#### Scenario: Error de formato avisado como no accesible
- **WHEN** se ha enviado el aviso con «(PDF no accesible)» porque no se reconocía el formato del PDF y se vuelve a publicar la jornada con el mismo error
- **THEN** el club recibe un nuevo aviso con «(formato del PDF no reconocido)»

#### Scenario: Aviso con horarios enviado antes del cambio de texto
- **WHEN** se ha enviado el aviso con los horarios leídos y se vuelve a publicar la jornada sin cambios
- **THEN** no se envía ningún correo

#### Scenario: El PDF se recupera tras un error
- **WHEN** se ha enviado el aviso con el error de lectura de horarios y, al volver a publicar, el PDF se lee bien
- **THEN** el club recibe un nuevo correo completo con los horarios

### Requirement: Sin aviso si la jornada ya ha empezado
El sistema MUST enviar el aviso solo mientras la jornada está en lista de salida, es decir, sin ninguna prueba finalizada. MUST NOT enviarlo si la jornada está en curso o finalizada.

#### Scenario: Primera publicación de una jornada finalizada
- **WHEN** se publica por primera vez una jornada ya finalizada
- **THEN** no se envía ningún correo

#### Scenario: Jornada en curso
- **WHEN** se publica una jornada con algunas pruebas finalizadas y otras no, y no se había enviado aviso
- **THEN** no se envía ningún correo

### Requirement: Publicar primero, enviar después
El sistema MUST publicar la jornada antes de enviar los avisos, y un fallo al enviar a un club MUST NOT impedir la publicación ni el envío a los demás clubes.

#### Scenario: Fallo del correo con un club
- **WHEN** el envío al primero de dos clubes suscritos falla
- **THEN** la jornada ya está publicada, el segundo club recibe su correo y el fallo se informa con el nombre del club afectado

#### Scenario: Un envío fallido no queda registrado como enviado
- **WHEN** el envío a un club falla
- **THEN** la siguiente publicación de esa jornada vuelve a intentar el envío a ese club

### Requirement: Simulación y desactivación del aviso
El sistema MUST permitir listar a qué clubes y direcciones se enviaría el aviso sin enviar nada, y publicar una jornada sin enviar avisos.

#### Scenario: Simulación
- **WHEN** se publica una jornada con la opción de simular los avisos
- **THEN** se muestra qué clubes y direcciones recibirían correo, no se envía ninguno y el envío no queda registrado como realizado

#### Scenario: Simulación sin publicar
- **WHEN** se lanza la extracción con la opción de simular los avisos y sin la opción de publicar
- **THEN** se muestra qué clubes y direcciones recibirían correo y no se envía ninguno

#### Scenario: Publicar sin avisos
- **WHEN** se publica una jornada con la opción de no enviar avisos
- **THEN** la jornada se publica y no se envía ningún correo

### Requirement: Aviso de clubes que no coinciden
Cuando un club suscrito no coincide con ningún club de la jornada, el sistema MUST informar de ello e indicar los clubes de la jornada con nombres parecidos.

#### Scenario: Variante del nombre no configurada
- **WHEN** un club suscrito figura como "Atletismo Moralzarzal" y en la jornada aparece "A. Moralzarzal" sin estar configurado
- **THEN** se informa de que el club suscrito no tiene atletas en la jornada y se sugiere "A. Moralzarzal" como nombre parecido

### Requirement: Datos privados fuera de la web
Las direcciones de correo de los clubes y las credenciales de envío MUST NOT publicarse en la web, y las credenciales MUST NOT guardarse en el repositorio.

#### Scenario: Comprobación antes de publicar
- **WHEN** el fichero de clubes suscritos aparece dentro de la carpeta publicada
- **THEN** la publicación se detiene con un error antes de enviar nada

### Requirement: Paginación del PDF
El PDF MUST llevar en el pie de todas las páginas el número de página y el total, con la forma "Página X de N", incluso si solo tiene una. En las páginas a partir de la segunda MUST llevar además una cabecera con el nombre de la competición, su fecha y el club, con la forma "<competición> <fecha> Club: <club>".

#### Scenario: PDF de varias páginas
- **WHEN** el PDF de un club ocupa tres páginas
- **THEN** cada página lleva en el pie "Página 1 de 3", "Página 2 de 3" y "Página 3 de 3" respectivamente

#### Scenario: Cabecera con la competición desde la segunda página
- **WHEN** el PDF de la jornada "Reunión FAM 4 Gallur" del 22/11/2026 para el club "Atletismo Moralzarzal" ocupa dos páginas
- **THEN** la segunda página lleva en la cabecera "Reunión FAM 4 Gallur 22/11/2026 Club: Atletismo Moralzarzal" y la primera no lleva cabecera, porque ya muestra el título completo

#### Scenario: PDF de una sola página
- **WHEN** el PDF de un club cabe en una página
- **THEN** lleva en el pie "Página 1 de 1" y no lleva cabecera

### Requirement: Horarios en el aviso
Para cada grupo del club que tenga horarios, el PDF y el cuerpo del correo (en texto plano y en HTML) MUST mostrar las que tenga de estas horas, en este orden: acceso a calentamiento, cámara de llamadas, acceso a pista e inicio, sin hueco ni marca por las que falten y con el mismo contenido en los tres.

#### Scenario: Grupo con horarios
- **WHEN** un club tiene atletas en "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** el PDF, el HTML y el texto del correo muestran esas cuatro horas bajo ese grupo

#### Scenario: Grupo con acceso e inicio
- **WHEN** un club tiene atletas en un grupo cuya convocatoria da acceso 09:30 e inicio 10:00
- **THEN** el PDF, el HTML y el texto del correo muestran «Cámara» 09:30 e «Inicio» 10:00 bajo ese grupo, y 10:00 como hora del grupo

#### Scenario: Falta una hora
- **WHEN** un club tiene atletas en un grupo con cámara 10:05, pista 10:10 e inicio 10:30, sin calentamiento
- **THEN** el PDF, el HTML y el texto del correo muestran solo esas tres horas

#### Scenario: Mismos datos en el PDF y en el correo
- **WHEN** se genera el aviso de un club con horarios
- **THEN** el PDF y las dos versiones del correo llevan las mismas horas en cada grupo

### Requirement: Horarios no disponibles en el aviso
Cuando un grupo del club no tenga ninguna hora, el PDF y el correo MUST mostrar en su lugar «Horarios específicos no disponibles». Un grupo con alguna hora MUST NOT llevar esa marca. Cuando no se hayan podido leer los horarios de la FAM, MUST mostrar al principio «Error verificando horarios de cámara de llamada (…), recomendada verificación manual posterior», con el caso entre paréntesis, sin repetir la marca en cada grupo. Ambas marcas MUST distinguirse sin depender solo del color, para que se vean al imprimir en blanco y negro.

#### Scenario: Grupo del club sin identificar
- **WHEN** el club tiene atletas en un grupo sin ninguna hora y en otros grupos que sí las tienen
- **THEN** el aviso se envía; ese grupo muestra «Horarios específicos no disponibles» y los demás muestran sus horas

#### Scenario: PDF de la FAM no legible
- **WHEN** se envía el aviso de una jornada cuyo PDF de horarios se ha descargado pero está dañado o no tiene una tabla de horarios reconocible
- **THEN** el PDF y el correo llevan al principio «Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior», con el resto de datos del aviso y sin la marca por grupo

#### Scenario: Formato de documento no reconocido
- **WHEN** se envía el aviso de una jornada cuyo enlace de horarios responde con algo que no es un PDF
- **THEN** el PDF y el correo llevan al principio «Error verificando horarios de cámara de llamada (formato de documento no reconocido), recomendada verificación manual posterior», con el resto de datos del aviso y sin la marca por grupo

#### Scenario: PDF de la FAM no accesible
- **WHEN** se envía el aviso de una jornada cuyo PDF de horarios no se ha podido descargar
- **THEN** el PDF y el correo llevan al principio «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior», con el resto de datos del aviso y sin la marca por grupo

#### Scenario: Jornada sin PDF enlazado
- **WHEN** se envía el aviso de una jornada que no enlaza ningún PDF
- **THEN** el PDF y el correo llevan al principio el mensaje de PDF no accesible

#### Scenario: Mensaje completo en el PDF
- **WHEN** el PDF lleva cualquiera de los tres mensajes de error
- **THEN** se lee entero dentro de los márgenes de la página

#### Scenario: Marca legible en blanco y negro
- **WHEN** se imprime el PDF en blanco y negro
- **THEN** la marca se distingue del resto del contenido por su recuadro y su símbolo, no solo por el color

### Requirement: Aviso al servicio técnico si fallan los horarios
Cuando no se pueda leer el PDF de horarios de la FAM, el sistema MUST enviar un correo a las direcciones del servicio técnico, configuradas en un fichero que no se publica, para que se verifique si ha cambiado la integración con la Federación. Una vez por jornada y error, aunque no haya clubes suscritos, sin datos de atletas y sin enviarse en simulación ni al publicar sin avisos. El correo MUST citar el mismo mensaje de error que han recibido los clubes.

#### Scenario: PDF no legible
- **WHEN** se publica una jornada y el PDF de la FAM no se puede leer
- **THEN** el servicio técnico recibe un correo con la jornada, su enlace, el enlace del PDF, el tipo de error y la indicación de verificar si ha cambiado la integración con la Federación

#### Scenario: Mensaje citado según el caso
- **WHEN** el servicio técnico recibe el correo de una jornada cuyo PDF se ha descargado pero no tiene una tabla de horarios reconocible
- **THEN** el correo dice que los clubes han recibido su aviso con «Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior»

#### Scenario: Jornada sin PDF enlazado
- **WHEN** se publica una jornada que no enlaza ningún PDF
- **THEN** el servicio técnico no recibe ningún correo

#### Scenario: Sin datos de atletas
- **WHEN** se envía el correo al servicio técnico
- **THEN** no contiene nombres, dorsales, clubes ni ningún otro dato de atletas

#### Scenario: Mismo error repetido
- **WHEN** se vuelve a publicar la misma jornada con el mismo error ya comunicado
- **THEN** el servicio técnico no recibe otro correo

#### Scenario: Error distinto
- **WHEN** se vuelve a publicar la jornada y el error es distinto del ya comunicado
- **THEN** el servicio técnico recibe un nuevo correo

#### Scenario: Simulación o sin avisos
- **WHEN** se publica con la opción de simular los avisos o con la de no enviarlos
- **THEN** no se envía ningún correo al servicio técnico y la ejecución muestra que se le habría avisado

#### Scenario: Servicio técnico sin configurar o envío fallido
- **WHEN** no hay direcciones de servicio técnico configuradas o el envío falla
- **THEN** la ejecución lo informa y la publicación y los avisos a los clubes continúan, sin registrar el aviso técnico como enviado

### Requirement: Credenciales del correo nunca visibles
El sistema MUST NOT mostrar ni registrar el valor de ningún campo de `correo.json`, en particular la contraseña, en la salida de la ejecución, en mensajes de error, en correos, en la web ni en los datos de prueba. Los errores de configuración MUST nombrar solo los campos afectados, nunca sus valores.

#### Scenario: Configuración incompleta
- **WHEN** a `correo.json` le falta un campo o no es un JSON válido
- **THEN** el mensaje indica qué campos faltan o que el formato no es válido, sin reproducir ningún valor del fichero

#### Scenario: Fallo al enviar
- **WHEN** el servidor de correo rechaza el envío, por ejemplo por credenciales no válidas
- **THEN** la ejecución informa del fallo sin incluir la contraseña ni el contenido de `correo.json`

#### Scenario: Salida normal y simulación
- **WHEN** se publica una jornada, también con la opción de simular los avisos
- **THEN** la salida no contiene ningún valor de `correo.json`

#### Scenario: Fichero de ejemplo
- **WHEN** se inspecciona `correo.ejemplo.json`
- **THEN** solo contiene valores ficticios

### Requirement: Hora de los datos en el aviso
La primera página del PDF y el cuerpo del correo, en texto y en HTML, MUST mostrar «Datos del <día> <mes abreviado>, <hh:mm>» en hora de Madrid, correspondiente a los datos que lleva el aviso.

#### Scenario: Mismo texto en los tres
- **WHEN** se genera el aviso con datos del 26/11/2026 a las 15:45 UTC
- **THEN** el PDF, el texto y el HTML muestran «Datos del 26 nov, 16:45», igual que la web

#### Scenario: Club cuyos atletas no se publican
- **WHEN** solo se publica el club propio y se avisa a otro club
- **THEN** su aviso lleva la hora de la extracción de la que salen sus datos

### Requirement: La hora de los datos no reenvía avisos
Un cambio solo en la hora de los datos MUST NOT considerarse un cambio del aviso.

#### Scenario: Solo cambia la hora
- **WHEN** se ha enviado un aviso y una publicación posterior solo difiere en la hora de los datos
- **THEN** no se envía ningún correo

#### Scenario: Avisos enviados antes de este cambio
- **WHEN** se vuelve a publicar una jornada avisada antes de que el aviso llevara la hora, sin otros cambios
- **THEN** no se envía ningún correo

#### Scenario: Reenvío por otro cambio
- **WHEN** cambia la hora de una prueba del club y se reenvía el aviso
- **THEN** el nuevo aviso lleva la hora de los datos nuevos

### Requirement: Texto del inicio de la prueba en el aviso
Cuando un grupo del club empiece a una hora distinta de la de su prueba, el PDF y el correo MUST indicarlo como «Inicio prueba general: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el PDF, el texto y el HTML muestran «Inicio prueba general: 16:05» además de la hora del grupo

### Requirement: Destinatarios en copia oculta
El sistema MUST permitir indicar, para cada club suscrito, direcciones en copia oculta. Estas MUST recibir el mismo correo que las visibles y MUST NOT aparecer en el mensaje que recibe ningún destinatario. Cada club MUST tener al menos una dirección, visible u oculta.

#### Scenario: Direcciones visibles y ocultas
- **WHEN** un club tiene una dirección visible y dos en copia oculta
- **THEN** se envía un único correo que reciben las tres y en el que solo figura la visible

#### Scenario: Todas ocultas
- **WHEN** un club solo tiene direcciones en copia oculta
- **THEN** todas reciben el correo, en «Para» figura la cuenta remitente y ninguna dirección del club aparece en el mensaje

#### Scenario: Dirección repetida
- **WHEN** una dirección está a la vez entre las visibles y las ocultas, aunque difiera en mayúsculas
- **THEN** recibe el correo una vez y no aparece en el mensaje

#### Scenario: Sin copia oculta
- **WHEN** un club solo tiene direcciones visibles, como hasta ahora
- **THEN** el correo se envía con todas en «Para»

#### Scenario: Club sin direcciones
- **WHEN** un club no tiene ninguna dirección visible ni oculta
- **THEN** la ejecución informa de que la configuración de avisos no es válida y no envía avisos, sin afectar a la publicación

#### Scenario: Simulación
- **WHEN** se simulan los avisos de un club con direcciones ocultas
- **THEN** la salida muestra a qué direcciones se enviaría, indicando cuáles van en copia oculta

### Requirement: Avisos a la cuenta de pruebas
El sistema MUST permitir elegir en cada ejecución que los correos vayan a la cuenta de pruebas configurada en un fichero que no se publica, en lugar de a sus destinatarios reales. Con esa opción, cada correo MUST construirse como el real y enviarse solo a la cuenta de pruebas, sin copia oculta, con el asunto marcado como prueba e indicando a quién iba, y MUST anotarse en un registro de envíos distinto del real. Si la cuenta de pruebas no está configurada, MUST NOT enviarse ningún correo.

#### Scenario: Aviso de jornada a pruebas
- **WHEN** se publica una jornada con avisos a pruebas y un club suscrito tiene atletas
- **THEN** la cuenta de pruebas recibe el aviso de ese club, con su PDF, y ninguna dirección del club aparece entre los destinatarios

#### Scenario: El registro real no cambia
- **WHEN** se envía a pruebas el aviso de una jornada y después se publica en producción
- **THEN** el club recibe su aviso real

#### Scenario: Repetir la prueba
- **WHEN** se lanza dos veces con avisos a pruebas sin cambios en la jornada
- **THEN** la segunda no lo reenvía, salvo que se borre el registro de pruebas

#### Scenario: Avisos técnicos a pruebas
- **WHEN** con avisos a pruebas hay que avisar al servicio técnico
- **THEN** el aviso va a la cuenta de pruebas y no a las direcciones del servicio técnico

#### Scenario: Sin cuenta de pruebas
- **WHEN** se pide avisos a pruebas y `correo.json` no tiene cuenta de pruebas
- **THEN** no se envía ningún correo y la ejecución lo indica

#### Scenario: Pruebas sin publicar
- **WHEN** se lanza la extracción con avisos a pruebas y sin publicar
- **THEN** se envían a la cuenta de pruebas los avisos que corresponderían, sin commit

#### Scenario: Lanzamiento desde el móvil
- **WHEN** se lanza una jornada desde el móvil eligiendo «pruebas» en «Avisos»
- **THEN** se publica y los avisos van a la cuenta de pruebas; la opción por defecto sigue siendo producción

### Requirement: Formato del PDF
El PDF del aviso MUST ser A4 apaisado con las pruebas en dos columnas. Las pruebas MUST seguir el orden del aviso llenando primero la columna izquierda, después la derecha y después la página siguiente. Una prueba MUST NOT partirse entre dos columnas ni entre dos páginas. El título de la jornada y el aviso general de horarios MUST ir a todo el ancho, encima de las columnas. Cada tabla de atletas MUST caber en su columna.

#### Scenario: Hoja apaisada
- **WHEN** se genera el PDF del aviso de un club
- **THEN** sus páginas son A4 apaisadas

#### Scenario: Orden de lectura por columnas
- **WHEN** las pruebas de un club no caben en la columna izquierda de la primera página
- **THEN** la siguiente prueba en orden empieza arriba de la columna derecha de esa página y, cuando esta se llena, la siguiente empieza arriba de la columna izquierda de la página siguiente

#### Scenario: Ninguna prueba partida
- **WHEN** una prueba no cabe entera en lo que queda de su columna
- **THEN** empieza en la siguiente columna o en la página siguiente, y todos sus atletas aparecen en la misma columna que su título

#### Scenario: Título a todo el ancho
- **WHEN** se genera el PDF de un club en una jornada cuyos horarios no se han podido leer
- **THEN** la primera página muestra arriba, a todo el ancho, el título de la jornada y el mensaje de error de horarios entero, y las dos columnas de pruebas empiezan debajo

#### Scenario: Jornada como la 14038
- **WHEN** se genera el PDF de un club con 14 pruebas, casi todas de un atleta, y horarios en todos sus grupos
- **THEN** el PDF ocupa 2 páginas
