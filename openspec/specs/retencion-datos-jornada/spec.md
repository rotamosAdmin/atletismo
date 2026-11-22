# retencion-datos-jornada Specification

## Purpose
Limitar los datos de atletas, muchos menores de edad, que se conservan en el repositorio y en la web a los de la semana en curso, retirando los anteriores también del historial de git, y evitar datos de personas reales en ejemplos y pruebas.

## Requirements

### Requirement: Solo se conservan las jornadas de la última semana
Al publicar una jornada, el sistema MUST retirar todas las jornadas guardadas cuya fecha sea 7 o más días anterior a la de la jornada publicada. Las jornadas de fecha más reciente o dentro de ese margen MUST conservarse.

#### Scenario: Jornadas del mismo fin de semana
- **WHEN** hay jornadas del 21/11 y del 22/11 y se publica otra del 22/11
- **THEN** se conservan las tres, porque ninguna es 7 o más días anterior

#### Scenario: Llega la semana siguiente
- **WHEN** hay jornadas del 21/11 y del 22/11 y se publica una del 28/11
- **THEN** se retira la del 21/11 (7 días antes) y se conserva la del 22/11 (6 días antes)

#### Scenario: Publicar una jornada antigua
- **WHEN** se vuelve a publicar una jornada del 21/11 teniendo guardada una del 28/11
- **THEN** la del 28/11 se conserva, porque solo se retiran jornadas anteriores a la publicada

### Requirement: Retirada completa de una jornada
Retirar una jornada MUST eliminar sus datos de la web, su fichero compartible y su entrada en la lista de jornadas, de modo que deje de poder consultarse y no aparezca en el selector de jornadas.

#### Scenario: Jornada retirada
- **WHEN** se retira la jornada 13471
- **THEN** su fichero de datos y su fichero compartible no existen y la lista de jornadas ya no la incluye

### Requirement: Sin rastro de las jornadas retiradas en el historial de git
Tras publicar, los datos de las jornadas retiradas MUST NOT poder recuperarse del historial de commits del repositorio, ni del local ni del remoto.

#### Scenario: Buscar en el historial
- **WHEN** se publica una jornada que retira una anterior y se busca en todos los commits el nombre de un atleta que solo figuraba en la retirada
- **THEN** no aparece en ningún commit del repositorio local ni del remoto

#### Scenario: Publicación sin jornadas que retirar
- **WHEN** se publica una jornada y no hay jornadas que retirar
- **THEN** no se reescribe el historial y se hace un commit y un push normales

### Requirement: Reescritura del historial segura
El sistema MUST NOT reescribir el historial si hay cambios locales sin guardar o si el remoto tiene commits que no están en el repositorio local, y MUST indicar el motivo sin modificar nada.

#### Scenario: Cambios locales sin guardar
- **WHEN** se publica con ficheros modificados fuera de `web/` sin guardar en un commit
- **THEN** la publicación se detiene, indica los cambios pendientes y no reescribe nada

#### Scenario: El remoto va por delante
- **WHEN** el remoto contiene commits que el repositorio local no tiene
- **THEN** la publicación se detiene indicando que hay que traerlos primero y no se sube nada

### Requirement: Datos de ejemplo sin personas reales
Los ficheros de prueba, la documentación y las especificaciones del proyecto MUST NOT contener nombres, fechas de nacimiento, dorsales ni licencias de atletas reales, y MUST usar datos ficticios.

#### Scenario: Revisión del repositorio
- **WHEN** se buscan en el repositorio y su historial los nombres de atletas reales de jornadas anteriores
- **THEN** no aparecen en ficheros de prueba, documentación ni especificaciones, y los ejemplos usan nombres ficticios
