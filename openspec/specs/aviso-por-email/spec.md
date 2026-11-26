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
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por hora. Para cada prueba MUST mostrar su hora, el grupo del club con su hora y los atletas del club con nombre, dorsal, categoría, calle u orden y MI, ordenados por calle u orden como en la web. MUST indicar la hora de la prueba si difiere de la del grupo. MUST NOT incluir resultados, puestos, licencias, nacimiento ni atletas de otros clubes.

#### Scenario: Pruebas ordenadas por hora
- **WHEN** un club tiene atletas en una prueba a las 10:15 y en otra a las 09:30
- **THEN** en el PDF la prueba de las 09:30 aparece antes que la de las 10:15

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
- **THEN** el PDF indica que la prueba empieza a las 16:05 además de la hora del grupo

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, fechas de nacimiento y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos

### Requirement: Resumen en el cuerpo del correo
El cuerpo del correo MUST incluir la misma información que el PDF, por prueba y ordenada por hora, de modo que se pueda entender sin abrir el adjunto, incluidas la MI y la calle u orden de salida de cada atleta. MUST ofrecerla en dos versiones equivalentes dentro del mismo mensaje: texto plano y HTML con formato sencillo (título de la jornada y cada prueba resaltados). MUST NOT incluir ningún dato que el PDF no lleve.

#### Scenario: Correo legible sin abrir el adjunto
- **WHEN** un club recibe el aviso y no abre el PDF
- **THEN** en el cuerpo del correo ve, por cada prueba, la hora, la descripción, el grupo con su hora y los atletas del club con su dorsal, su calle u orden y su MI

#### Scenario: Versión con formato y versión de texto
- **WHEN** se genera el aviso de un club
- **THEN** el correo contiene una versión en texto plano y otra en HTML con el título de la jornada y cada prueba resaltados, y ambas llevan las mismas pruebas, horas, atletas, calles u órdenes y MI

#### Scenario: Mismos datos que el PDF
- **WHEN** se genera el aviso de un club
- **THEN** el cuerpo del correo y el PDF contienen las mismas pruebas, horas, atletas, calles u órdenes y MI, y ninguno incluye resultados ni licencias

### Requirement: Cada club recibe solo su documento
El sistema MUST enviar un correo independiente por club, con un PDF que contenga únicamente datos de ese club, y MUST NOT revelar a un club las direcciones de correo de otro.

#### Scenario: Dos clubes suscritos en la misma jornada
- **WHEN** compiten dos clubes suscritos
- **THEN** cada uno recibe su propio correo con su propio PDF, y ninguno ve la dirección del otro

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado alguna hora, prueba, atleta, calle, orden o MI del club.

#### Scenario: Relanzar con resultados
- **WHEN** se ha enviado el aviso de una jornada y se vuelve a publicar la misma jornada con resultados
- **THEN** no se envía ningún correo, porque el contenido del PDF no ha cambiado

#### Scenario: Cambio de hora o de atletas
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la hora de una prueba o se añade un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de calle u orden
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, un atleta del club pasa de la calle 3 a la calle 5
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de marca personal
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la MI de un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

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
