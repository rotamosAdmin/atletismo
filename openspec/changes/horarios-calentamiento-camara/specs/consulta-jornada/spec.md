# Spec Delta

## ADDED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
Cuando un grupo tenga horarios, la web MUST mostrarlos junto a él: acceso a calentamiento, cámara de llamadas, acceso a pista e inicio, con la hora de inicio resaltada. MUST mostrarlos una vez por grupo en la vista por hora y, en la vista por atleta, para cada prueba de cada atleta.

#### Scenario: Vista por hora
- **WHEN** se muestra "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** la tarjeta del grupo muestra una sola vez las cuatro horas, con el inicio resaltado, antes de la lista de atletas

#### Scenario: Vista por atleta
- **WHEN** en la vista por atleta una atleta tiene dos pruebas con horarios
- **THEN** cada una de sus pruebas muestra sus cuatro horas

#### Scenario: Fichero compartible
- **WHEN** se abre el fichero único de una jornada con horarios
- **THEN** muestra las mismas horas que la web

#### Scenario: Pantalla estrecha
- **WHEN** se muestran los horarios en un móvil de 360 px de ancho
- **THEN** las cuatro horas y sus etiquetas se leen completas, sin desplazamiento horizontal

### Requirement: Horarios no disponibles
Cuando un grupo no tenga horarios porque no se han podido identificar, la web MUST mostrar en su lugar «Horarios específicos no disponibles», con un aspecto que lo distinga del resto de la tarjeta. Cuando no se haya podido leer el PDF de la FAM, MUST mostrar al inicio de la lista «Error conectando con la Federación, recomendada verificación manual», sin repetir la marca en cada grupo.

#### Scenario: Un grupo sin identificar
- **WHEN** una jornada tiene horarios para todos sus grupos salvo "Longitud Sub 12 Femenino - Grupo F"
- **THEN** la tarjeta de ese grupo muestra «Horarios específicos no disponibles» y las demás muestran sus horas

#### Scenario: PDF de la FAM no legible
- **WHEN** los datos de la jornada indican que no se han podido leer los horarios
- **THEN** la web muestra «Error conectando con la Federación, recomendada verificación manual» al inicio de la lista, y ningún grupo muestra la marca de horarios no disponibles

#### Scenario: Jornada sin PDF publicado
- **WHEN** la FAM no ha publicado el PDF de la jornada
- **THEN** los grupos se muestran sin horarios y sin ninguna marca ni aviso

#### Scenario: Legibilidad de las marcas
- **WHEN** se muestra cualquiera de las dos marcas, en modo claro u oscuro
- **THEN** su texto se lee con contraste suficiente
