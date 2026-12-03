# Spec Delta

## MODIFIED Requirements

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
