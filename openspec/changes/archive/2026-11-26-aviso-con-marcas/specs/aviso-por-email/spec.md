# Spec Delta

## MODIFIED Requirements

### Requirement: Contenido del PDF
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por hora. Para cada prueba MUST mostrar su hora, el grupo del club con su hora y los atletas del club con nombre, dorsal, categoría, calle u orden y MI, ordenados por calle u orden como en la web. MUST indicar la hora de la prueba si difiere de la del grupo. MUST NOT incluir resultados, puestos, licencias, nacimiento ni atletas de otros clubes.

#### Scenario: Pruebas ordenadas por hora
- **WHEN** un club tiene atletas en una prueba a las 10:15 y en otra a las 09:30
- **THEN** en el PDF la prueba de las 09:30 aparece antes que la de las 10:15

#### Scenario: Atletas de otros clubes
- **WHEN** en una prueba compiten atletas del club suscrito y de otros clubes
- **THEN** el PDF del club solo muestra a los atletas de su club

#### Scenario: Marca personal de cada atleta
- **WHEN** un atleta del club tiene la MI "8.86" en una prueba
- **THEN** el PDF muestra "8.86" junto a ese atleta en esa prueba

#### Scenario: Atleta sin marca personal
- **WHEN** un atleta del club no tiene MI en una prueba
- **THEN** el PDF muestra "Sin MI" junto a ese atleta en esa prueba

#### Scenario: Calle u orden de salida
- **WHEN** un atleta tiene la calle 5 en una serie y otro tiene el orden 3 en un concurso
- **THEN** el PDF muestra "Calle 5" junto al primero y "Orden 3" junto al segundo

#### Scenario: Atletas ordenados como en la web
- **WHEN** en una serie los atletas del club tienen las calles 6 y 2 y los dorsales 101 y 205 respectivamente
- **THEN** en el PDF aparece primero el atleta de la calle 2, aunque su dorsal sea mayor

#### Scenario: Grupo que empieza después que la prueba
- **WHEN** una prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el PDF indica que la prueba empieza a las 16:05 además de la hora del grupo

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, fechas de nacimiento y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos

### Requirement: Resumen en el cuerpo del correo
El cuerpo del correo MUST incluir la misma información que el PDF, por prueba y ordenada por hora, de modo que se pueda entender sin abrir el adjunto, incluidas la MI y la calle u orden de salida de cada atleta. MUST ofrecerla en dos versiones equivalentes dentro del mismo mensaje: texto plano y HTML con formato sencillo (título de la jornada y cada prueba resaltados). MUST NOT incluir ningún dato que el PDF no lleve.

#### Scenario: Correo legible sin abrir el adjunto
- **WHEN** un club recibe el aviso y no abre el PDF
- **THEN** en el cuerpo del correo ve, por cada prueba, la hora, la descripción, el grupo con su hora y los atletas del club con su dorsal, su calle u orden y su MI

#### Scenario: Versión con formato y versión de texto
- **WHEN** se genera el aviso de un club
- **THEN** el correo contiene una versión en texto plano y otra en HTML con el título de la jornada y cada prueba resaltados, y ambas llevan las mismas pruebas, horas, atletas, calles u órdenes y MI

#### Scenario: Mismos datos que el PDF
- **WHEN** se genera el aviso de un club
- **THEN** el cuerpo del correo y el PDF contienen las mismas pruebas, horas, atletas, calles u órdenes y MI, y ninguno incluye resultados ni licencias

### Requirement: Un solo aviso por jornada y club
El sistema MUST NOT reenviar el aviso a un club si el contenido de su PDF no ha cambiado desde el último envío para esa jornada, y MUST volver a enviarlo si ha cambiado alguna hora, prueba, atleta, calle, orden o MI del club.

#### Scenario: Relanzar con resultados
- **WHEN** se ha enviado el aviso de una jornada y se vuelve a publicar la misma jornada con resultados
- **THEN** no se envía ningún correo, porque el contenido del PDF no ha cambiado

#### Scenario: Cambio de hora o de atletas
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la hora de una prueba o se añade un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de calle u orden
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, un atleta del club pasa de la calle 3 a la calle 5
- **THEN** el club recibe un nuevo correo con el PDF actualizado

#### Scenario: Cambio de marca personal
- **WHEN** se ha enviado el aviso de una jornada y, al volver a publicarla, cambia la MI de un atleta del club
- **THEN** el club recibe un nuevo correo con el PDF actualizado

## ADDED Requirements

### Requirement: Paginación del PDF
El PDF MUST llevar en el pie de todas las páginas el número de página y el total, con la forma "Página X de N", incluso si solo tiene una. En las páginas a partir de la segunda MUST llevar además una cabecera con el nombre de la competición, su fecha y el club, con la forma "<competición> <fecha> Club: <club>".

#### Scenario: PDF de varias páginas
- **WHEN** el PDF de un club ocupa tres páginas
- **THEN** cada página lleva en el pie "Página 1 de 3", "Página 2 de 3" y "Página 3 de 3" respectivamente

#### Scenario: Cabecera con la competición desde la segunda página
- **WHEN** el PDF de la jornada "Reunión FAM 4 Gallur" del 22/11/2026 para el club "Atletismo Moralzarzal" ocupa dos páginas
- **THEN** la segunda página lleva en la cabecera "Reunión FAM 4 Gallur 22/11/2026 Club: Atletismo Moralzarzal" y la primera no lleva cabecera, porque ya muestra el título completo

#### Scenario: PDF de una sola página
- **WHEN** el PDF de un club cabe en una página
- **THEN** lleva en el pie "Página 1 de 1" y no lleva cabecera
