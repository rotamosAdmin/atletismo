# Spec Delta

## REMOVED Requirements

### Requirement: Opciones de avisos
**Reason**: las dos casillas excluyentes se sustituyen por una sola opción con cuatro valores.
**Migration**: ver «Opción de avisos».

## ADDED Requirements

### Requirement: Opción de avisos
El sistema MUST ofrecer al lanzar el workflow una única opción «Avisos» con los valores producción (por defecto), pruebas, simular y ninguno, de modo que no se puedan combinar, y MUST rechazar cualquier otro valor.

#### Scenario: Producción
- **WHEN** se lanza con «Avisos» en producción
- **THEN** se publica y se envían los avisos que correspondan, como en una publicación local

#### Scenario: Pruebas
- **WHEN** se elige pruebas
- **THEN** la jornada se publica y cada aviso se envía solo a la cuenta de pruebas configurada en el portátil

#### Scenario: Simular avisos
- **WHEN** se elige simular
- **THEN** la jornada se publica y se muestra a qué clubes y direcciones se enviaría el aviso, sin enviar nada ni anotar nada

#### Scenario: Sin avisos
- **WHEN** se elige ninguno
- **THEN** la jornada se publica sin enviar ningún aviso por correo

#### Scenario: Valor no válido
- **WHEN** la opción llega con un valor distinto de los cuatro
- **THEN** la ejecución falla antes de extraer y no se modifica ningún dato
