# Spec Delta

## ADDED Requirements

### Requirement: Formato del PDF
El PDF del aviso MUST ser A4 apaisado con las pruebas en dos columnas. Las pruebas MUST seguir el orden del aviso llenando primero la columna izquierda, después la derecha y después la página siguiente. Una prueba MUST NOT partirse entre dos columnas ni entre dos páginas. El título de la jornada y el aviso general de horarios MUST ir a todo el ancho, encima de las columnas. Cada tabla de atletas MUST caber en su columna.

#### Scenario: Hoja apaisada
- **WHEN** se genera el PDF del aviso de un club
- **THEN** sus páginas son A4 apaisadas

#### Scenario: Orden de lectura por columnas
- **WHEN** las pruebas de un club no caben en la columna izquierda de la primera página
- **THEN** la siguiente prueba en orden empieza arriba de la columna derecha de esa página y, cuando esta se llena, la siguiente empieza arriba de la columna izquierda de la página siguiente

#### Scenario: Ninguna prueba partida
- **WHEN** una prueba no cabe entera en lo que queda de su columna
- **THEN** empieza en la siguiente columna o en la página siguiente, y todos sus atletas aparecen en la misma columna que su título

#### Scenario: Título a todo el ancho
- **WHEN** se genera el PDF de un club en una jornada cuyos horarios no se han podido leer
- **THEN** la primera página muestra arriba, a todo el ancho, el título de la jornada y el mensaje de error de horarios entero, y las dos columnas de pruebas empiezan debajo

#### Scenario: Jornada como la 14038
- **WHEN** se genera el PDF de un club con 14 pruebas, casi todas de un atleta, y horarios en todos sus grupos
- **THEN** el PDF ocupa 2 páginas

## MODIFIED Requirements

### Requirement: Contenido del PDF
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por la fecha y la hora del grupo del club, como en la web. Para cada prueba MUST destacar la hora del grupo del club (o la de la prueba si el grupo no tiene) y mostrar la descripción, el grupo y los atletas del club con nombre, dorsal, categoría, calle u orden y MI, ordenados por calle u orden como en la web. MUST indicar «Inicio prueba general: X» si la prueba empieza a otra hora. Cada prueba MUST separarse visiblemente de la anterior de su misma columna. MUST NOT incluir resultados, puestos, licencias, nacimiento ni atletas de otros clubes.

#### Scenario: Pruebas ordenadas por hora
- **WHEN** un club tiene atletas en una prueba a las 10:15 y en otra a las 09:30
- **THEN** en el PDF la prueba de las 09:30 aparece antes que la de las 10:15

#### Scenario: Orden por la hora del grupo, no de la prueba
- **WHEN** un club tiene atletas en la serie 4 de una prueba que empieza a las 16:00, con la serie a las 16:40, y en otra prueba que empieza a las 16:20 con su grupo a las 16:20
- **THEN** en el PDF la prueba del grupo de las 16:20 aparece antes que la de la serie de las 16:40

#### Scenario: Orden por la fecha del grupo
- **WHEN** un club tiene atletas en un grupo del 29/11/2026 a las 10:00 y en otro del 28/11/2026 a las 17:00
- **THEN** en el PDF el grupo del 28/11/2026 aparece antes que el del 29/11/2026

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
- **THEN** el PDF destaca 16:25 como hora de esa prueba y muestra además «Inicio prueba general: 16:05»

#### Scenario: Grupo que empieza con la prueba
- **WHEN** una prueba y el grupo del club empiezan a las 10:00
- **THEN** el PDF destaca 10:00 y no muestra «Inicio prueba general»

#### Scenario: Separación entre pruebas
- **WHEN** el PDF de un club lleva varias pruebas
- **THEN** entre cada prueba y la siguiente de la misma columna hay una línea horizontal, que no aparece antes de la primera prueba de cada columna

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, fechas de nacimiento y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos
