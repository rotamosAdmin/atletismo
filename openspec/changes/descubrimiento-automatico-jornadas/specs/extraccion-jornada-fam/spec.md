# Spec Delta

## MODIFIED Requirements

### Requirement: Lanzamiento a partir de la URL de la jornada
En el lanzamiento bajo demanda, el sistema MUST aceptar como única entrada la URL del índice de una jornada (`.../resultadosDirecto/<id>/index.html`) y MUST poder lanzarse con un único comando desde un ordenador con conexión a la web de la FAM, publicando el resultado sin más pasos manuales. El modo automático MAY obtener esas URL de la portada de la FAM.

#### Scenario: Lanzamiento con URL válida
- **WHEN** se lanza la extracción con la URL `https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html`
- **THEN** se generan los datos de la jornada 14036 y quedan disponibles para la web de consulta

#### Scenario: Publicación
- **WHEN** se lanza la extracción indicando que se publique
- **THEN** se retiran las jornadas de más de una semana, se hace un único commit con los datos de la web, solo si hay cambios, y se sube al repositorio para que la web se actualice, sin dejar rastro de las jornadas retiradas en el historial

#### Scenario: URL no válida
- **WHEN** se lanza la extracción con una URL que no corresponde a un índice de resultados en directo de la FAM
- **THEN** la extracción termina con un error que indica que la URL no es válida y no se modifica ningún dato existente

#### Scenario: Modo automático
- **WHEN** se lanza el modo automático
- **THEN** no hace falta indicar ninguna URL
