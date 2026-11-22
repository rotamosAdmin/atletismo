# Spec Delta

## ADDED Requirements

### Requirement: Invitación a instalar la web como aplicación
La web MUST ofrecer instalarla como aplicación la primera vez que alguien la abre desde un navegador que lo permita, con un aviso no bloqueante que ofrezca instalar o posponer, sin impedir consultar la jornada.

#### Scenario: Primera visita en un navegador que permite instalar
- **WHEN** alguien abre la web por primera vez en Chrome o Edge, sin tenerla instalada
- **THEN** ve un aviso que le ofrece instalarla como aplicación, con las opciones «Instalar» y «Ahora no», y puede seguir usando la web con el aviso visible

#### Scenario: Acepta instalar
- **WHEN** pulsa «Instalar» en el aviso
- **THEN** el navegador muestra su diálogo de instalación y el aviso desaparece

#### Scenario: iPhone o iPad
- **WHEN** alguien abre la web por primera vez en Safari de iPhone o iPad
- **THEN** el aviso explica cómo instalarla («Compartir» y «Añadir a pantalla de inicio») y ofrece cerrarlo

### Requirement: Aplazamiento de la invitación
Si la persona rechaza la invitación, la web MUST NOT volver a mostrarla hasta que hayan pasado 10 días desde el rechazo, y MUST mostrarla de nuevo pasado ese plazo.

#### Scenario: Rechaza y vuelve pronto
- **WHEN** pulsa «Ahora no» y vuelve a abrir la web 3 días después
- **THEN** no ve el aviso

#### Scenario: Vuelve pasados diez días
- **WHEN** pulsa «Ahora no» y vuelve a abrir la web 10 días después
- **THEN** ve de nuevo el aviso de instalación

#### Scenario: Cierra el diálogo del navegador
- **WHEN** pulsa «Instalar» pero cancela el diálogo de instalación del navegador
- **THEN** se trata como un rechazo y no se le vuelve a preguntar hasta pasados 10 días

#### Scenario: Rechaza otra vez
- **WHEN** vuelve a ver el aviso tras los 10 días y pulsa «Ahora no»
- **THEN** pasa otro plazo de 10 días antes de volver a mostrarlo

### Requirement: Fin de la invitación tras instalar
Una vez instalada la web como aplicación en un dispositivo, la web MUST NOT volver a ofrecer instalarla en ese dispositivo.

#### Scenario: Instalada
- **WHEN** la persona instala la aplicación y más tarde abre la web desde el navegador
- **THEN** no ve el aviso de instalación

### Requirement: Dónde no se ofrece la instalación
La web MUST NOT mostrar la invitación cuando se abre ya como aplicación instalada, ni en el fichero único compartible de una jornada, ni en navegadores que no permiten instalarla, ni cuando no puede recordar la decisión de la persona.

#### Scenario: Abierta como aplicación
- **WHEN** se abre la web desde el icono de la aplicación instalada
- **THEN** no se muestra la invitación

#### Scenario: Fichero compartido por WhatsApp
- **WHEN** se abre el fichero único de una jornada recibido por WhatsApp
- **THEN** no se muestra la invitación

#### Scenario: Navegador sin instalación
- **WHEN** se abre la web en un navegador que no permite instalar aplicaciones web
- **THEN** no se muestra la invitación

#### Scenario: Sin almacenamiento
- **WHEN** el navegador no permite guardar datos (por ejemplo, ventana privada con el almacenamiento bloqueado)
- **THEN** no se muestra la invitación, para no insistir en cada visita

### Requirement: La decisión se guarda solo en el dispositivo
La web MUST guardar la decisión sobre la invitación y su fecha únicamente en el navegador del propio dispositivo, y MUST NOT enviarlas a ningún servidor ni asociarlas a la persona.

#### Scenario: Datos de la decisión
- **WHEN** la persona pulsa «Ahora no»
- **THEN** solo se guarda en su navegador que ha pospuesto la invitación y cuándo, sin ninguna petición de red adicional
