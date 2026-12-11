# publicacion-automatica Specification

## Purpose

Encontrar en la web de la FAM las jornadas publicadas y mantenerlas actualizadas en la web y en los avisos sin
que nadie tenga que lanzarlas una a una.

## Requirements

### Requirement: Descubrimiento de las jornadas
El modo automático MUST obtener las jornadas de la sección «Result. en Directo» de la portada de la FAM, considerando solo los enlaces a un índice de resultados en directo.

#### Scenario: Jornada nueva en la lista
- **WHEN** la portada lista una jornada en seguimiento que aún no está guardada
- **THEN** se extrae y publica en esa pasada sin indicar su id

#### Scenario: Otros enlaces
- **WHEN** la sección o el resto de la portada contienen enlaces a otras páginas o documentos
- **THEN** se ignoran

### Requirement: Eventos con formato especial
Un enlace de la lista a otra página de la carpeta de resultados en directo de un evento (p. ej. `…/14069/index.php`) MUST tratarse como un evento con formato especial: MUST NOT leerse sus datos, y si está en seguimiento la web MUST mostrarlo en la lista de jornadas con su nombre, lugar y fecha, un aviso de que no se puede mostrar y el enlace a la FAM, y cada club suscrito MUST recibir un único correo con ese aviso. Sigue las mismas reglas de seguimiento, horizonte y retención que las jornadas.

#### Scenario: Evento especial en la lista
- **WHEN** la portada lista «I Cross Ciudad de Alcorcón» del 28/11 con un enlace a `…/14069/index.php`
- **THEN** la web lo muestra con el aviso y el enlace a la FAM, sin pruebas ni atletas, y cada club suscrito recibe un correo con el mismo aviso

#### Scenario: Pasadas siguientes
- **WHEN** el evento sigue en la lista sin cambios
- **THEN** no hay commit ni se repite el correo

#### Scenario: Publicación fallida
- **WHEN** falla el commit o el push de la pasada
- **THEN** no se envía el correo del evento hasta que se publique

### Requirement: Jornadas en seguimiento
El modo automático MUST seguir las jornadas con fecha de ayer o posterior y MUST NOT publicar las anteriores, aunque sigan en la lista. Cuando la jornada se haya leído, MUST usar su fecha y no la de la lista.

#### Scenario: Jornada pasada en la lista
- **WHEN** hoy es 27/11 y la lista aún muestra una jornada del 21/11
- **THEN** no se publica

#### Scenario: Resultados del día anterior
- **WHEN** hoy es 29/11 y hay una jornada del 28/11
- **THEN** se sigue actualizando

#### Scenario: Fecha distinta en la lista
- **WHEN** la fecha de la lista no coincide con la de la jornada leída
- **THEN** se usa la de la jornada y la ejecución avisa

### Requirement: Horario de las pasadas programadas
Una pasada programada MUST actuar solo de jueves a domingo entre las 08:00 y las 22:59, hora de Madrid, prevista cada hora de 08:00 a 22:00. Fuera de ese horario MUST NOT leer, publicar ni enviar nada.

#### Scenario: Lista publicada entre semana
- **WHEN** la FAM publica una jornada un martes
- **THEN** se publica y se envían sus avisos en la pasada del jueves a las 08:00

#### Scenario: Pasada atrasada de madrugada
- **WHEN** el portátil recupera a las 02:00 una pasada perdida
- **THEN** no se lee, publica ni envía nada

#### Scenario: Lanzamiento manual
- **WHEN** se lanza una jornada a mano un lunes o de noche
- **THEN** se ejecuta como hasta ahora

### Requirement: Frecuencia de lectura
Las pasadas programadas MUST leer en cada pasada las jornadas sin finalizar de ayer, hoy y mañana. Las demás en seguimiento MUST leerse como mucho unas 3 veces al día, y una nunca leída MUST leerse en la primera pasada que la encuentre.

#### Scenario: Jornada de mañana
- **WHEN** es viernes y la jornada es el sábado
- **THEN** se lee en cada pasada

#### Scenario: Jornada lejana
- **WHEN** es jueves, la jornada es el domingo y se leyó hace una hora
- **THEN** no se vuelve a leer en esta pasada

#### Scenario: Jornada recién publicada
- **WHEN** aparece en la lista una jornada del domingo que nunca se ha leído
- **THEN** se lee en esa pasada

### Requirement: Una publicación y un aviso por cambio
Cada pasada MUST publicar como mucho una vez, con todas las jornadas que hayan cambiado, y enviar los avisos después de publicar y solo a quien le haya cambiado el contenido. El fallo de una jornada MUST NOT impedir las demás.

#### Scenario: Varias jornadas cambian
- **WHEN** en una pasada cambian dos jornadas
- **THEN** se hace un único commit y push con las dos y después se envían sus avisos

#### Scenario: Nada cambia
- **WHEN** en una pasada ninguna jornada ha cambiado
- **THEN** no hay commit, ni despliegue, ni correos

#### Scenario: Publicación fallida
- **WHEN** la publicación de una pasada falla
- **THEN** no se envía ningún aviso y la siguiente pasada vuelve a intentarlo

### Requirement: Sin retirar jornadas en seguimiento
El modo automático MUST NOT publicar una jornada cuya fecha sea 7 o más días posterior a la de otra en seguimiento que esté publicada o se vaya a publicar. La publicará cuando esa deje de estar en seguimiento.

#### Scenario: Dos fines de semana en la lista
- **WHEN** el 27/11 la lista contiene jornadas del 28/11 y del 05/12
- **THEN** se publica la del 28/11 y la del 05/12 queda aplazada, indicándolo en la ejecución

#### Scenario: La anterior deja el seguimiento
- **WHEN** el 03/12 sigue en la lista la jornada del 05/12
- **THEN** se publica y se retiran las anteriores según la regla de retención

#### Scenario: Jornada sin atletas del club
- **WHEN** la única jornada anterior no tiene datos que publicar
- **THEN** no aplaza ninguna jornada posterior

### Requirement: Fallos pasajeros
Si una lectura empeora lo disponible (el PDF de horarios deja de leerse o desaparece, falta una prueba ya publicada, o una jornada nueva llega con errores de lectura), el modo automático MUST NOT publicar ni avisar de esa jornada y MUST reintentarla en la siguiente pasada. A la tercera pasada seguida así, MUST publicarla tal como llegue.

#### Scenario: Fallo de una sola pasada
- **WHEN** el PDF de una jornada publicada con horarios falla en una pasada y se lee en la siguiente
- **THEN** la web y los avisos no reflejan el fallo

#### Scenario: Fallo persistente
- **WHEN** el PDF enlazado responde con un error 404 en tres pasadas seguidas
- **THEN** la jornada se publica con «Error conectando con la Federación, recomendada verificación manual», con sus avisos

#### Scenario: Prueba sin atletas todavía
- **WHEN** una jornada nueva tiene una prueba que aún no tiene atletas publicados
- **THEN** no se considera un error y la jornada se publica

#### Scenario: Jornada sin listas de salida todavía
- **WHEN** ninguna prueba de una jornada tiene aún atletas publicados
- **THEN** no se considera un fallo ni se avisa al servicio técnico, no se publica y se vuelve a leer en la siguiente pasada

### Requirement: Aviso de fallos del automático
El sistema MUST avisar por correo al servicio técnico cuando falle la actualización del código o la publicación, cuando no se reconozca la lista de la portada, o cuando la portada o una jornada no puedan leerse en tres pasadas seguidas. Una vez por fallo mientras persista y sin datos de atletas.

#### Scenario: Cambia la portada
- **WHEN** la portada ya no contiene la sección «Result. en Directo»
- **THEN** el servicio técnico recibe un correo y no se modifica ninguna jornada

#### Scenario: Lista vacía
- **WHEN** la sección existe pero no lista ninguna jornada
- **THEN** no se considera un fallo

#### Scenario: Fallo repetido y recuperación
- **WHEN** el mismo fallo continúa en las pasadas siguientes
- **THEN** no se envían más correos, y si desaparece y vuelve a producirse se avisa de nuevo

### Requirement: Una sola publicación a la vez en la copia dedicada
Una pasada programada y un lanzamiento desde el móvil MUST NOT ejecutarse a la vez. La pasada programada MUST omitirse si hay una publicación en curso, y el lanzamiento desde el móvil MUST esperar hasta 10 minutos y fallar si sigue ocupada.

#### Scenario: Lanzamiento durante una pasada
- **WHEN** se lanza una jornada desde el móvil mientras corre una pasada
- **THEN** espera a que termine y se ejecuta después

#### Scenario: Pasada durante un lanzamiento
- **WHEN** llega la hora de una pasada mientras corre un lanzamiento desde el móvil
- **THEN** la pasada se omite sin considerarse un fallo

#### Scenario: Ejecución interrumpida
- **WHEN** una ejecución termina de forma abrupta
- **THEN** la siguiente puede ejecutarse sin intervención manual

### Requirement: Registro de las pasadas
Cada pasada programada MUST dejar en el portátil un registro de lo leído, publicado, aplazado y enviado y de sus errores, conservado 14 días y sin credenciales.

#### Scenario: Consultar qué ha pasado
- **WHEN** se consulta el registro del día
- **THEN** muestra cada pasada con su resultado

### Requirement: Prueba del modo automático
El sistema MUST permitir ejecutar el modo automático a mano sin publicar ni enviar nada, mostrando qué jornadas seguiría y cuáles aplazaría.

#### Scenario: Simulación
- **WHEN** se lanza el modo automático con simulación de avisos y sin publicar
- **THEN** muestra las jornadas y los avisos que corresponderían, sin commit, sin correos y sin alterar el estado de las pasadas
