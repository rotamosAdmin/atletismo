# Spec Delta

## MODIFIED Requirements

### Requirement: Filtrado por club
La web MUST permitir elegir un club de entre los participantes de la jornada y MUST mostrar todas las pruebas en las que participa algún atleta de ese club, ordenadas por hora.

#### Scenario: Elegir club
- **WHEN** en la jornada 14036 se elige el club "A.D. Sprint"
- **THEN** se listan, ordenadas por hora, todas las pruebas con atletas de "A.D. Sprint", y en cada una solo esos atletas

#### Scenario: Lista de clubes
- **WHEN** se abre el selector de club
- **THEN** aparecen todos los clubes de la jornada por orden alfabético, tal como figuran en la FAM

La web MUST NOT preseleccionar ningún club por su cuenta, porque puede usarla más de un club. Solo MAY aplicar un club que haya elegido el propio usuario: el indicado en el enlace o el último que eligió en ese mismo dispositivo. La única excepción es una jornada que contiene un solo club: no hay nada que elegir y la web lo muestra directamente.

#### Scenario: Primera carga sin club
- **WHEN** se abre la web en un dispositivo donde nunca se ha elegido club, el enlace no indica ninguno y la jornada contiene varios clubes
- **THEN** el selector muestra "Elige un club…", no se lista ninguna prueba y un mensaje invita a elegir un club o a buscar por nombre o dorsal

#### Scenario: Club recordado
- **WHEN** se abre la web en un dispositivo donde antes se eligió un club y ese club participa en la jornada abierta
- **THEN** el selector muestra ese club y se listan sus pruebas

#### Scenario: Club recordado que no participa
- **WHEN** se abre una jornada con varios clubes en la que no participa el club recordado en ese dispositivo
- **THEN** el selector muestra "Elige un club…", sin elegir otro club en su lugar

#### Scenario: Club indicado en el enlace
- **WHEN** se abre un enlace que indica un club que participa en la jornada
- **THEN** se muestra ese club, aunque el dispositivo recordara otro

#### Scenario: Jornada con un único club
- **WHEN** se abre una jornada cuyos datos contienen un solo club, sin haber elegido club en ese dispositivo ni en el enlace
- **THEN** el selector muestra ese club y se listan sus pruebas, sin pedir que se elija y sin ofrecer la opción "Elige un club…" (que solo aparece cuando hay varios clubes)
