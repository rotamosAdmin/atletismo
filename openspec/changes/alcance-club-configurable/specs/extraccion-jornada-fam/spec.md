# Spec Delta

## ADDED Requirements

### Requirement: Alcance de los datos publicados
El sistema MUST permitir configurar, en el fichero de configuración del club, si los datos publicados incluyen solo a los atletas del club propio o a los de todos los clubes, y MUST usar «todos los clubes» cuando no se indique. Con «solo mi club», los atletas de otros clubes MUST NOT aparecer en ningún dato publicado ni guardado en el repositorio.

#### Scenario: Solo mi club
- **WHEN** el alcance es «solo mi club» y se extrae una jornada con atletas de varios clubes
- **THEN** los datos de la jornada y su fichero compartible contienen únicamente a los atletas del club propio

#### Scenario: Todos los clubes
- **WHEN** el alcance es «todos los clubes»
- **THEN** los datos de la jornada contienen a los atletas de todos los clubes

#### Scenario: Alcance sin indicar
- **WHEN** la configuración del club no indica el alcance
- **THEN** se publican los atletas de todos los clubes

#### Scenario: Pruebas sin atletas del club
- **WHEN** el alcance es «solo mi club» y en una prueba o grupo no participa ningún atleta del club
- **THEN** esa prueba o grupo no aparece en los datos publicados

#### Scenario: Estado de la jornada
- **WHEN** el alcance es «solo mi club» y las pruebas del club están finalizadas pero otras pruebas de la jornada no
- **THEN** el estado publicado de la jornada es el de la jornada completa («En curso»), no el de las pruebas del club

#### Scenario: Aviso por correo
- **WHEN** el alcance es «solo mi club» y se publica una jornada con avisos por correo a otros clubes suscritos
- **THEN** los avisos se envían igualmente con los atletas de cada club suscrito

### Requirement: Jornada sin participación del club
Con alcance «solo mi club», si en una jornada no participa ningún atleta del club, el sistema MUST NOT publicar esa jornada y MUST avisarlo en el resultado de la ejecución, sin impedir el resto del proceso.

#### Scenario: El club no participa
- **WHEN** se extrae una jornada en la que no figura ningún atleta del club y el alcance es «solo mi club»
- **THEN** no se escribe ningún dato de esa jornada, la ejecución avisa de que el club no participa y se envían los avisos por correo a los demás clubes suscritos

### Requirement: Configuración del alcance válida
El sistema MUST rechazar un alcance que no sea «solo mi club» ni «todos los clubes», y MUST rechazar «solo mi club» cuando no haya ningún nombre de club configurado, terminando con un error que indique el problema y sin modificar ningún dato.

#### Scenario: Alcance desconocido
- **WHEN** la configuración indica un alcance que no existe
- **THEN** la extracción termina con un error que lo señala y no se modifica ningún dato

#### Scenario: Solo mi club sin nombres
- **WHEN** el alcance es «solo mi club» y la lista de nombres del club está vacía
- **THEN** la extracción termina con un error que indica que faltan los nombres del club y no se modifica ningún dato
