# Spec Delta

## ADDED Requirements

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
Cuando un grupo del club empiece a una hora distinta de la de su prueba, el PDF y el correo MUST indicarlo como «Inicio prueba: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el PDF, el texto y el HTML muestran «Inicio prueba: 16:05» además de la hora del grupo
