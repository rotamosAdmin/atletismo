# Spec Delta

## ADDED Requirements

### Requirement: Club propio configurable
El sistema MUST permitir configurar el club propio mediante uno o varios nombres, para cubrir las variantes con que puede figurar en la FAM, y MUST avisar cuando en una jornada figure un club de nombre parecido al configurado pero que no coincide.

#### Scenario: Variantes del nombre del club
- **WHEN** el club propio está configurado con los nombres "Atletismo Moralzarzal" y "At. Moralzarzal"
- **THEN** se consideran del club los atletas que figuren con cualquiera de esos dos nombres

#### Scenario: Nombre parecido sin configurar
- **WHEN** la jornada contiene el club "A. Moralzarzal", que no coincide con ninguno de los nombres configurados pero se parece
- **THEN** la ejecución avisa de que ese club se parece al configurado

## MODIFIED Requirements

### Requirement: Lanzamiento a partir de la URL de la jornada
El sistema MUST aceptar como única entrada la URL del índice de una jornada (`.../resultadosDirecto/<id>/index.html`) y MUST poder lanzarse bajo demanda con un único comando desde un ordenador con conexión a la web de la FAM, publicando el resultado sin más pasos manuales.

#### Scenario: Lanzamiento con URL válida
- **WHEN** se lanza la extracción con la URL `https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html`
- **THEN** se generan los datos de la jornada 14036 y quedan disponibles para la web de consulta

#### Scenario: Publicación
- **WHEN** se lanza la extracción indicando que se publique
- **THEN** se retiran las jornadas de más de una semana, se hace un único commit con los datos de la web, solo si hay cambios, y se sube al repositorio para que la web se actualice, sin dejar rastro de las jornadas retiradas en el historial

#### Scenario: URL no válida
- **WHEN** se lanza la extracción con una URL que no corresponde a un índice de resultados en directo de la FAM
- **THEN** la extracción termina con un error que indica que la URL no es válida y no se modifica ningún dato existente
