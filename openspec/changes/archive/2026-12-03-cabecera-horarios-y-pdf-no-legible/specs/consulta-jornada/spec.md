# Spec Delta

## MODIFIED Requirements

### Requirement: Horarios no disponibles
Cuando un grupo no tenga ninguna hora porque no se ha podido identificar ninguna con fiabilidad, la web MUST mostrar en su lugar «Horarios específicos no disponibles», con un aspecto que lo distinga del resto de la tarjeta. Un grupo con alguna hora MUST NOT mostrar esa marca. Cuando no se hayan podido leer los horarios de la FAM, MUST mostrar al inicio de la lista «Error verificando horarios de cámara de llamada (…), recomendada verificación manual posterior», con el caso entre paréntesis, sin repetir la marca en cada grupo.

#### Scenario: Un grupo sin identificar
- **WHEN** una jornada tiene horarios para todos sus grupos salvo uno que no figura en el PDF
- **THEN** la tarjeta de ese grupo muestra «Horarios específicos no disponibles» y las demás muestran sus horas

#### Scenario: Grupo con horas incompletas
- **WHEN** a un grupo solo le falta la hora de calentamiento
- **THEN** su tarjeta muestra las demás horas y no la marca

#### Scenario: PDF de la FAM no legible
- **WHEN** los datos de la jornada indican que el PDF de horarios se ha descargado pero no se reconoce su formato
- **THEN** la web muestra «Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior» al inicio de la lista, y ningún grupo muestra la marca de horarios no disponibles

#### Scenario: Formato de documento no reconocido
- **WHEN** los datos de la jornada indican que el enlace de horarios no ha devuelto un PDF
- **THEN** la web muestra «Error verificando horarios de cámara de llamada (formato de documento no reconocido), recomendada verificación manual posterior» al inicio de la lista, y ningún grupo muestra la marca de horarios no disponibles

#### Scenario: PDF de la FAM no accesible
- **WHEN** los datos de la jornada indican que el PDF de horarios no se ha podido descargar
- **THEN** la web muestra «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior» al inicio de la lista, y ningún grupo muestra la marca de horarios no disponibles

#### Scenario: Datos publicados antes del cambio
- **WHEN** los datos de la jornada indican que no se han podido leer los horarios, pero no dicen el caso
- **THEN** la web muestra el mensaje de PDF no accesible

#### Scenario: Jornada sin PDF publicado
- **WHEN** la FAM no ha publicado el PDF de la jornada
- **THEN** los grupos se muestran sin horarios ni marca por grupo, con el mensaje de PDF no accesible al inicio de la lista

#### Scenario: Legibilidad de las marcas
- **WHEN** se muestra cualquiera de las dos marcas, en modo claro u oscuro
- **THEN** su texto se lee con contraste suficiente
