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
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por la hora de la prueba. Para cada prueba MUST mostrar la hora de comienzo de la prueba, el grupo del club y la hora de ese grupo, y los atletas del club con nombre, dorsal y categoría. MUST NOT incluir MI, resultados, licencias ni atletas de otros clubes.

#### Scenario: Pruebas ordenadas por hora
- **WHEN** un club tiene atletas en una prueba a las 10:15 y en otra a las 09:30
- **THEN** en el PDF la prueba de las 09:30 aparece antes que la de las 10:15

#### Scenario: Atletas de otros clubes
- **WHEN** en una prueba compiten atletas del club suscrito y de otros clubes
- **THEN** el PDF del club solo muestra a los atletas de su club

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, MI y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos

### Requirement: Resumen en el cuerpo del correo
El cuerpo del correo MUST incluir la misma información que el PDF, por prueba y ordenada por hora, de modo que se pueda entender sin abrir el adjunto. MUST ofrecerla en dos versiones equivalentes dentro del mismo mensaje: texto plano y HTML con formato sencillo (título de la jornada y cada prueba resaltados). MUST NOT incluir ningún dato que el PDF no lleve.

#### Scenario: Correo legible sin abrir el adjunto
- **WHEN** un club recibe el aviso y no abre el PDF
- **THEN** en el cuerpo del correo ve, por cada prueba, la hora, la descripción, el grupo con su hora y los atletas del club con su dorsal

#### Scenario: Versión con formato y versión de texto
- **WHEN** se genera el aviso de un club
- **THEN** el correo contiene una versión en texto plano y otra en HTML con el título de la jornada y cada prueba resaltados, y ambas llevan las mismas pruebas, horas y atletas

#### Scenario: Mismos datos que el PDF
- **WHEN** se genera el aviso de un club
- **THEN** el cuerpo del correo y el PDF contienen las mismas pruebas, horas y atletas, y ninguno incluye MI, resultados ni licencias

### Requirement: Cada club recibe solo su documento
El sistema MUST enviar un correo independiente por club, con un PDF que contenga únicamente datos de ese club, y MUST NOT revelar a un club las direcciones de correo de otro.

#### Scenario: Dos clubes suscritos en la misma jornada
- **WHEN** compiten dos clubes suscritos
- **THEN** cada uno recibe su propio correo con su propio PDF, y ninguno ve la dirección del otro

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado alguna hora, prueba o atleta del club.

#### Scenario: Relanzar con resultados
- **WHEN** se ha enviado el aviso de una jornada y se vuelve a publicar la misma jornada con resultados
- **THEN** no se envía ningún correo, porque el contenido del PDF no ha cambiado

#### Scenario: Cambio de hora o de atletas
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la hora de una prueba o se añade un atleta del club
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
