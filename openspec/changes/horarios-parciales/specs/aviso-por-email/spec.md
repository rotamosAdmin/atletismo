# Spec Delta

## MODIFIED Requirements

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
Cuando un grupo del club no tenga ninguna hora, el PDF y el correo MUST mostrar en su lugar «Horarios específicos no disponibles». Un grupo con alguna hora MUST NOT llevar esa marca. Cuando no se haya podido leer el PDF de la FAM, MUST mostrar al principio «Error conectando con la Federación, recomendada verificación manual», sin repetir la marca en cada grupo. Ambas marcas MUST distinguirse sin depender solo del color, para que se vean al imprimir en blanco y negro.

#### Scenario: Grupo del club sin identificar
- **WHEN** el club tiene atletas en un grupo sin ninguna hora y en otros grupos que sí las tienen
- **THEN** el aviso se envía; ese grupo muestra «Horarios específicos no disponibles» y los demás muestran sus horas

#### Scenario: PDF de la FAM no legible
- **WHEN** se envía el aviso de una jornada cuyos horarios no se han podido leer
- **THEN** el PDF y el correo llevan al principio «Error conectando con la Federación, recomendada verificación manual», con el resto de datos del aviso y sin la marca por grupo

#### Scenario: Marca legible en blanco y negro
- **WHEN** se imprime el PDF en blanco y negro
- **THEN** la marca se distingue del resto del contenido por su recuadro y su símbolo, no solo por el color

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado la fecha de la jornada o alguna hora, horario de calentamiento, cámara o pista, prueba, atleta, calle, orden o MI del club, o si el aviso pasa a llevar o a dejar de llevar el error de lectura de horarios.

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
