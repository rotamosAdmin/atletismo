# Spec Delta

## MODIFIED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
Cuando un grupo tenga horarios, la web MUST mostrarlos junto a él: acceso a calentamiento, cámara de llamadas, acceso a pista e inicio o, si su convocatoria solo da esas dos, acceso e inicio, con la hora de inicio resaltada. MUST mostrarlos una vez por grupo en la vista por hora y, en la vista por atleta, para cada prueba de cada atleta.

#### Scenario: Vista por hora
- **WHEN** se muestra "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** la tarjeta del grupo muestra una sola vez las cuatro horas, con el inicio resaltado, antes de la lista de atletas

#### Scenario: Grupo con acceso e inicio
- **WHEN** se muestra un grupo con acceso 09:30 e inicio 10:00
- **THEN** la tarjeta muestra «Acceso» 09:30 e «Inicio» 10:00, con el inicio resaltado, y la hora del grupo es las 10:00

#### Scenario: Vista por atleta
- **WHEN** en la vista por atleta una atleta tiene dos pruebas con horarios
- **THEN** cada una de sus pruebas muestra sus horas

#### Scenario: Fichero compartible
- **WHEN** se abre el fichero único de una jornada con horarios
- **THEN** muestra las mismas horas que la web

#### Scenario: Pantalla estrecha
- **WHEN** se muestran los horarios en un móvil de 360 px de ancho
- **THEN** las horas y sus etiquetas se leen completas, sin desplazamiento horizontal
