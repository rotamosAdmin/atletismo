# Spec Delta

## ADDED Requirements

### Requirement: Botón de compartir o descargar según el dispositivo
La web MUST ofrecer el fichero de la jornada con un botón cuyo texto, icono y color dependan del dispositivo: «Compartir por WhatsApp», con el icono de WhatsApp y en verde WhatsApp, en un dispositivo móvil que permita compartir ficheros desde el navegador, y «Descargar», con un icono de descarga y en el color de acento de la web, en cualquier otro.

#### Scenario: Móvil que permite compartir
- **WHEN** se abre una jornada en un móvil cuyo navegador permite compartir ficheros
- **THEN** el botón verde muestra el icono de WhatsApp y el texto «Compartir por WhatsApp»

#### Scenario: Ordenador
- **WHEN** se abre una jornada en un ordenador
- **THEN** el botón, del color de acento de la web, muestra un icono de descarga y el texto «Descargar»

#### Scenario: Móvil que no permite compartir ficheros
- **WHEN** se abre una jornada en un móvil cuyo navegador no permite compartir ficheros
- **THEN** el botón, del color de acento de la web, muestra el icono de descarga y el texto «Descargar»

#### Scenario: Legibilidad del botón verde
- **WHEN** se muestra el botón «Compartir por WhatsApp», en modo claro u oscuro
- **THEN** su texto y su icono se leen con contraste suficiente sobre el verde

#### Scenario: Fichero recibido por WhatsApp
- **WHEN** se abre el fichero único de una jornada recibido por WhatsApp
- **THEN** no se muestra el botón de compartir ni de descargar

### Requirement: Compartir el fichero desde el móvil
Al pulsar «Compartir por WhatsApp», la web MUST abrir la hoja de compartir del dispositivo con el fichero único de la jornada ya adjunto, para poder enviarlo por WhatsApp sin descargarlo antes. Si la persona cancela, no MUST ocurrir nada más, y si compartir falla, la web MUST descargar el fichero e indicarlo.

#### Scenario: Compartir
- **WHEN** se pulsa «Compartir por WhatsApp» en un móvil que lo permite
- **THEN** se abre la hoja de compartir del dispositivo con el fichero de la jornada adjunto, donde aparece WhatsApp entre los destinos

#### Scenario: Cancelar
- **WHEN** se abre la hoja de compartir y la persona la cierra sin elegir destino
- **THEN** la web no descarga nada ni muestra ningún error

#### Scenario: Fallo al compartir
- **WHEN** el dispositivo no puede compartir el fichero en el momento de pulsar el botón
- **THEN** el fichero se descarga y la web indica que se ha descargado para enviarlo manualmente

### Requirement: Nombre claro del fichero de la jornada
El fichero que se comparte o se descarga MUST tener un nombre reconocible por quien lo recibe, que incluya el identificador de la jornada.

#### Scenario: Nombre del fichero
- **WHEN** se comparte o se descarga el fichero de la jornada 14036
- **THEN** el fichero se llama «jornada-14036.html»
