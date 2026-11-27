# Spec Delta

## ADDED Requirements

### Requirement: Hora de los datos publicados
La hora de los datos de una jornada MUST ser la de la extracción que cambió por última vez sus datos publicados. Si una extracción obtiene los mismos datos que los guardados, MUST conservar la hora anterior.

#### Scenario: Relanzar sin cambios
- **WHEN** se publica a las 18:00 una jornada guardada a las 16:45 y la FAM no ha cambiado nada
- **THEN** la jornada conserva las 16:45 y la publicación termina sin commit, indicando que no hay cambios

#### Scenario: Relanzar con cambios
- **WHEN** se publica a las 18:00 una jornada guardada a las 16:45 y un atleta publicado ha cambiado de calle
- **THEN** la hora de los datos pasa a ser las 18:00

#### Scenario: Cambia solo la presentación
- **WHEN** se publica sin cambios en los datos después de modificar el código de la web
- **THEN** se actualiza el fichero compartible y la hora de los datos se conserva
