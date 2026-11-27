# Spec Delta

## ADDED Requirements

### Requirement: Hora de los datos visible
La web y el fichero compartible MUST mostrar en la cabecera de la jornada «Datos del <día> <mes abreviado>, <hh:mm>» con la hora de los datos, en hora de Madrid.

#### Scenario: Cabecera
- **WHEN** se abre una jornada en lista de salida con datos del 26/11/2026 a las 15:45 UTC
- **THEN** la cabecera muestra «Lista de salida · Datos del 26 nov, 16:45»

#### Scenario: Dispositivo en otra zona horaria
- **WHEN** esa jornada se abre en un dispositivo configurado en otra zona horaria
- **THEN** la cabecera sigue mostrando las 16:45

### Requirement: Texto del inicio de la prueba
Cuando un grupo empiece a una hora distinta de la de su prueba, la web MUST indicarlo en la vista por hora como «Inicio prueba: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo a las 16:25
- **THEN** la tarjeta del grupo muestra «Inicio prueba: 16:05»

#### Scenario: Misma hora
- **WHEN** el grupo empieza a la hora de la prueba
- **THEN** no se muestra «Inicio prueba»
