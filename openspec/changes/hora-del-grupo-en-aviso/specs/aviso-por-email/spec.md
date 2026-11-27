# Spec Delta

## MODIFIED Requirements

### Requirement: Contenido del PDF
El PDF de un club MUST incluir solo las pruebas en las que participan atletas de ese club, ordenadas por la fecha y la hora del grupo del club, como en la web. Para cada prueba MUST destacar la hora del grupo del club (o la de la prueba si el grupo no tiene) y mostrar la descripción, el grupo y los atletas del club con nombre, dorsal, categoría, calle u orden y MI, ordenados por calle u orden como en la web. MUST indicar «Inicio prueba general: X» si la prueba empieza a otra hora. Cada prueba MUST separarse visiblemente de la anterior. MUST NOT incluir resultados, puestos, licencias, nacimiento ni atletas de otros clubes.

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
- **THEN** entre cada prueba y la siguiente hay una línea horizontal, que no aparece antes de la primera prueba de cada página, y ninguna prueba se parte entre dos páginas

#### Scenario: Datos que no se incluyen
- **WHEN** se genera el PDF de un club en una jornada con licencias, fechas de nacimiento y resultados disponibles
- **THEN** el PDF no contiene ninguno de esos datos

### Requirement: Resumen en el cuerpo del correo
El cuerpo del correo MUST incluir la misma información que el PDF, por prueba y en el mismo orden (por la fecha y la hora del grupo del club), de modo que se pueda entender sin abrir el adjunto, incluidas la MI y la calle u orden de salida de cada atleta. La hora destacada de cada prueba MUST ser la misma que en el PDF. MUST ofrecerla en dos versiones equivalentes dentro del mismo mensaje: texto plano y HTML con formato sencillo (título de la jornada y cada prueba resaltados). MUST NOT incluir ningún dato que el PDF no lleve.

#### Scenario: Correo legible sin abrir el adjunto
- **WHEN** un club recibe el aviso y no abre el PDF
- **THEN** en el cuerpo del correo ve, por cada prueba, la hora del grupo del club, la descripción, el grupo y los atletas del club con su dorsal, su calle u orden y su MI

#### Scenario: Hora del grupo en el correo
- **WHEN** una prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el texto plano y el HTML del correo destacan 16:25 como hora de esa prueba y muestran además «Inicio prueba general: 16:05»

#### Scenario: Versión con formato y versión de texto
- **WHEN** se genera el aviso de un club
- **THEN** el correo contiene una versión en texto plano y otra en HTML con el título de la jornada y cada prueba resaltados, y ambas llevan las mismas pruebas, horas, atletas, calles u órdenes y MI

#### Scenario: Mismos datos que el PDF
- **WHEN** se genera el aviso de un club
- **THEN** el cuerpo del correo y el PDF contienen las mismas pruebas en el mismo orden, con las mismas horas, atletas, calles u órdenes y MI, y ninguno incluye resultados ni licencias

### Requirement: Texto del inicio de la prueba en el aviso
Cuando un grupo del club empiece a una hora distinta de la de su prueba, el PDF y el correo MUST indicarlo como «Inicio prueba general: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo del club a las 16:25
- **THEN** el PDF, el texto y el HTML muestran «Inicio prueba general: 16:05» además de la hora del grupo
