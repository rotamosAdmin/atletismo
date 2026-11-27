# Spec Delta

## ADDED Requirements

### Requirement: Versión publicada de la web
Con conexión, la web MUST usar la versión publicada en ese momento, también en un dispositivo que ya la hubiera abierto, sin que la persona tenga que hacer nada. MUST usar la copia guardada solo cuando no haya conexión o la red no responda en unos segundos.

#### Scenario: Cambia la web entre dos visitas
- **WHEN** se publica una versión nueva de la web y alguien que ya la había abierto vuelve a entrar con conexión
- **THEN** ve la versión nueva en esa misma visita

#### Scenario: Red que no responde
- **WHEN** alguien que ya la había abierto entra con una red que no responde
- **THEN** la web aparece con la copia guardada tras unos segundos

## MODIFIED Requirements

### Requirement: Horarios de calentamiento, cámara y pista
Cuando un grupo tenga horarios, la web MUST mostrar junto a él las que tenga de estas horas, en este orden: acceso a calentamiento, cámara de llamadas, acceso a pista e inicio, con la hora de inicio resaltada y sin hueco ni marca por las que falten. MUST mostrarlas una vez por grupo en la vista por hora y, en la vista por atleta, para cada prueba de cada atleta.

#### Scenario: Vista por hora
- **WHEN** se muestra "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** la tarjeta del grupo muestra una sola vez las cuatro horas, con el inicio resaltado, antes de la lista de atletas

#### Scenario: Grupo con acceso e inicio
- **WHEN** se muestra un grupo cuya convocatoria da acceso 09:30 e inicio 10:00
- **THEN** la tarjeta muestra «Cámara» 09:30 e «Inicio» 10:00, con el inicio resaltado, y la hora del grupo es las 10:00

#### Scenario: Falta una hora
- **WHEN** un grupo tiene cámara 10:05, pista 10:10 e inicio 10:30, sin calentamiento
- **THEN** la tarjeta muestra solo esas tres horas

#### Scenario: Vista por atleta
- **WHEN** en la vista por atleta una atleta tiene dos pruebas con horarios
- **THEN** cada una de sus pruebas muestra sus horas

#### Scenario: Fichero compartible
- **WHEN** se abre el fichero único de una jornada con horarios
- **THEN** muestra las mismas horas que la web

#### Scenario: Pantalla estrecha
- **WHEN** se muestran de una a cuatro horas en un móvil de 360 px de ancho
- **THEN** las horas y sus etiquetas se leen completas, sin desplazamiento horizontal

### Requirement: Horarios no disponibles
Cuando un grupo no tenga ninguna hora porque no se ha podido identificar ninguna con fiabilidad, la web MUST mostrar en su lugar «Horarios específicos no disponibles», con un aspecto que lo distinga del resto de la tarjeta. Un grupo con alguna hora MUST NOT mostrar esa marca. Cuando no se haya podido leer el PDF de la FAM, MUST mostrar al inicio de la lista «Error conectando con la Federación, recomendada verificación manual», sin repetir la marca en cada grupo.

#### Scenario: Un grupo sin identificar
- **WHEN** una jornada tiene horarios para todos sus grupos salvo uno que no figura en el PDF
- **THEN** la tarjeta de ese grupo muestra «Horarios específicos no disponibles» y las demás muestran sus horas

#### Scenario: Grupo con horas incompletas
- **WHEN** a un grupo solo le falta la hora de calentamiento
- **THEN** su tarjeta muestra las demás horas y no la marca

#### Scenario: PDF de la FAM no legible
- **WHEN** los datos de la jornada indican que no se han podido leer los horarios
- **THEN** la web muestra «Error conectando con la Federación, recomendada verificación manual» al inicio de la lista, y ningún grupo muestra la marca de horarios no disponibles

#### Scenario: Jornada sin PDF publicado
- **WHEN** la FAM no ha publicado el PDF de la jornada
- **THEN** los grupos se muestran sin horarios y sin ninguna marca ni aviso

#### Scenario: Legibilidad de las marcas
- **WHEN** se muestra cualquiera de las dos marcas, en modo claro u oscuro
- **THEN** su texto se lee con contraste suficiente
