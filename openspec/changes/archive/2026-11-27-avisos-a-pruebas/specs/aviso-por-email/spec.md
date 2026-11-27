# Spec Delta

## ADDED Requirements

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
