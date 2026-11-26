# Spec Delta

## ADDED Requirements

### Requirement: Horarios en el aviso
Para cada grupo del club que tenga horarios, el PDF y el cuerpo del correo (en texto plano y en HTML) MUST mostrar acceso a calentamiento, cámara de llamadas, acceso a pista e inicio, con el mismo contenido en los tres.

#### Scenario: Grupo con horarios
- **WHEN** un club tiene atletas en "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** el PDF, el HTML y el texto del correo muestran esas cuatro horas bajo ese grupo

#### Scenario: Mismos datos en el PDF y en el correo
- **WHEN** se genera el aviso de un club con horarios
- **THEN** el PDF y las dos versiones del correo llevan las mismas horas en cada grupo

### Requirement: Horarios no disponibles en el aviso
Cuando un grupo del club no tenga horarios, el PDF y el correo MUST mostrar en su lugar «Horarios específicos no disponibles». Cuando no se haya podido leer el PDF de la FAM, MUST mostrar al principio «Error conectando con la Federación, recomendada verificación manual», sin repetir la marca en cada grupo. Ambas marcas MUST distinguirse sin depender solo del color, para que se vean al imprimir en blanco y negro.

#### Scenario: Grupo del club sin identificar
- **WHEN** el club tiene atletas en "Longitud Sub 12 Femenino - Grupo F", que no tiene horarios, y en otros grupos que sí los tienen
- **THEN** el aviso se envía; ese grupo muestra «Horarios específicos no disponibles» y los demás muestran sus horas

#### Scenario: PDF de la FAM no legible
- **WHEN** se envía el aviso de una jornada cuyos horarios no se han podido leer
- **THEN** el PDF y el correo llevan al principio «Error conectando con la Federación, recomendada verificación manual», con el resto de datos del aviso y sin la marca por grupo

#### Scenario: Marca legible en blanco y negro
- **WHEN** se imprime el PDF en blanco y negro
- **THEN** la marca se distingue del resto del contenido por su recuadro y su símbolo, no solo por el color

### Requirement: Aviso al servicio técnico si fallan los horarios
Cuando no se pueda leer el PDF de horarios de la FAM, el sistema MUST enviar un correo a las direcciones del servicio técnico, configuradas en un fichero que no se publica, para que se verifique si ha cambiado la integración con la Federación. Una vez por jornada y error, aunque no haya clubes suscritos, sin datos de atletas y sin enviarse en simulación ni al publicar sin avisos.

#### Scenario: PDF no legible
- **WHEN** se publica una jornada y el PDF de la FAM no se puede leer
- **THEN** el servicio técnico recibe un correo con la jornada, su enlace, el enlace del PDF, el tipo de error y la indicación de verificar si ha cambiado la integración con la Federación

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

## MODIFIED Requirements

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado alguna hora, horario de calentamiento, cámara o pista, prueba, atleta, calle, orden o MI del club, o si el aviso pasa a llevar o a dejar de llevar el error de lectura de horarios.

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

#### Scenario: Horarios corregidos por la FAM
- **WHEN** se ha enviado el aviso con un grupo sin horarios y, al volver a publicar la jornada, la FAM ha corregido su PDF y el grupo ya los tiene
- **THEN** el club recibe un nuevo correo completo con los horarios

#### Scenario: Primer aviso con el PDF no legible
- **WHEN** no se ha enviado ningún aviso de la jornada y el PDF de la FAM no se puede leer
- **THEN** el club recibe el aviso con «Error conectando con la Federación, recomendada verificación manual»

#### Scenario: Fallo posterior del PDF
- **WHEN** se ha enviado el aviso con horarios y, al volver a publicar la jornada, el PDF de la FAM no se puede leer
- **THEN** el club recibe un nuevo aviso con «Error conectando con la Federación, recomendada verificación manual»

#### Scenario: Mismo error repetido
- **WHEN** se ha enviado el aviso con el error de lectura de horarios y se vuelve a publicar la jornada con el mismo error
- **THEN** no se envía ningún correo al club, porque el contenido no ha cambiado

#### Scenario: El PDF se recupera tras un error
- **WHEN** se ha enviado el aviso con el error de lectura de horarios y, al volver a publicar, el PDF se lee bien
- **THEN** el club recibe un nuevo correo completo con los horarios
