# publicacion-remota Specification

## Purpose

Permite publicar una jornada desde el móvil, sin ordenador a mano, lanzando un workflow manual que se
ejecuta en el portátil de casa (la FAM solo responde a conexiones residenciales), sin abrir ningún
puerto y sin que un lanzamiento descuidado publique nada que no sea la jornada pedida.

## Requirements

### Requirement: Publicación lanzada desde el móvil
El sistema MUST permitir lanzar la publicación de una jornada con un disparo manual desde la app GitHub Mobile, indicando solo el id de la jornada. La ejecución MUST ser equivalente a lanzar `python -m fam <url> --publicar` con la URL de esa jornada.

#### Scenario: Lanzamiento desde la app
- **WHEN** se lanza el workflow «Publicar jornada» desde el móvil indicando el id `14041`
- **THEN** se extrae la jornada 14041 de la FAM y se publica como lo haría `--publicar` en local, con su retirada de jornadas antiguas y sus avisos

#### Scenario: El resultado es visible desde el móvil
- **WHEN** termina la ejecución
- **THEN** el registro de la ejecución muestra el resumen del comando (pruebas, atletas, avisos `AVISO:` y errores) y su resultado, correcto o fallido

### Requirement: Entrada validada
El sistema MUST aceptar como id de jornada únicamente dígitos y MUST rechazar cualquier otro valor antes de ejecutar nada. La URL de la FAM MUST construirse a partir del id validado, nunca a partir de texto libre.

#### Scenario: Id con caracteres no permitidos
- **WHEN** se lanza el workflow con un id que contiene letras, espacios, barras o símbolos
- **THEN** la ejecución falla antes de contactar con la FAM y no se modifica ningún dato

#### Scenario: Id vacío
- **WHEN** se lanza el workflow sin id
- **THEN** la ejecución falla indicando que falta el id

### Requirement: Un solo lanzamiento a la vez
El sistema MUST rechazar, haciéndolo fallar, un lanzamiento si hay otra ejecución del mismo workflow en curso o en cola, en lugar de dejarlo esperando su turno.

#### Scenario: Segundo lanzamiento durante uno en curso
- **WHEN** se lanza el workflow mientras otra ejecución del mismo workflow no ha terminado
- **THEN** el segundo lanzamiento falla indicando que ya hay una publicación en curso, y no extrae ni publica nada

#### Scenario: Lanzamiento tras terminar el anterior
- **WHEN** se lanza el workflow cuando la ejecución anterior ya ha terminado, con éxito o con error
- **THEN** el nuevo lanzamiento se ejecuta con normalidad

### Requirement: Publicación solo desde el estado publicado
El sistema MUST ejecutar la publicación desde una copia del repositorio dedicada a ello, actualizada al estado de la rama principal del remoto al empezar cada ejecución, y MUST NOT usar la copia en la que se desarrolla ni publicar commits locales que no estén ya en el remoto.

#### Scenario: Copia de trabajo con cambios en curso
- **WHEN** la copia de desarrollo tiene cambios sin guardar, commits sin subir o está en otra rama, y se lanza la publicación desde el móvil
- **THEN** la publicación usa el código de la rama principal del remoto y no sube nada de la copia de desarrollo

#### Scenario: Estado local de la copia dedicada
- **WHEN** empieza una ejecución en la copia dedicada
- **THEN** se actualiza el código a la rama principal del remoto sin perder la configuración de envío de correo ni el registro de avisos ya enviados, que no se versionan

### Requirement: Un único lugar de publicación
El sistema MUST conservar el registro de avisos ya enviados en un único lugar, la copia dedicada, de modo que publicar desde el móvil no reenvíe avisos a clubes que ya los recibieron.

#### Scenario: Jornada ya avisada
- **WHEN** se publica desde el móvil una jornada cuyo aviso ya se envió a un club
- **THEN** a ese club no se le vuelve a enviar el aviso salvo que cambie lo que se le comunicaría

#### Scenario: Primera publicación tras la puesta en marcha
- **WHEN** se publica por primera vez desde la copia dedicada
- **THEN** el registro de avisos enviados ya contiene lo enviado hasta entonces, y no se reenvía ningún aviso antiguo

### Requirement: Sin exposición de red ni de credenciales
El sistema MUST NOT requerir abrir ningún puerto de entrada en la red de casa. Las credenciales de envío de correo MUST NOT aparecer en el repositorio ni en el registro de las ejecuciones, y las direcciones de los clubes MUST NOT aparecer en el repositorio ni en la web; solo pueden aparecer en el registro de la ejecución, visible únicamente para quien tiene acceso al repositorio privado.

#### Scenario: Conexiones del portátil
- **WHEN** el portátil está preparado para recibir lanzamientos
- **THEN** solo realiza conexiones de salida y no acepta conexiones entrantes por este motivo

#### Scenario: Registro de la ejecución
- **WHEN** se consulta el registro de una ejecución
- **THEN** no aparecen contraseñas ni claves, y las direcciones de los clubes aparecen, como mucho, en las líneas de aviso o de simulación

### Requirement: Cada publicación sigue comprobada
El sistema MUST seguir ejecutando las comprobaciones del repositorio (tests y que `web/` no contiene licencias) tras cada publicación hecha desde el móvil, igual que tras una publicación local.

#### Scenario: Push de una publicación desde el móvil
- **WHEN** una publicación desde el móvil sube su commit al remoto
- **THEN** el workflow de tests se ejecuta sobre ese commit

### Requirement: Lanzamiento con el portátil no disponible
El sistema MUST dejar el lanzamiento pendiente, sin perderlo ni publicar nada, si el portátil no está disponible, y MUST ejecutarlo cuando vuelva a estarlo.

#### Scenario: Portátil apagado o suspendido
- **WHEN** se lanza el workflow y el portátil no está disponible
- **THEN** la ejecución queda en cola y no se publica nada hasta que el portátil esté disponible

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
