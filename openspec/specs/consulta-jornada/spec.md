# consulta-jornada Specification

## Purpose
Permitir a entrenadores y familias consultar desde el móvil, en qué pruebas, grupos y horas compiten los atletas de un club en una jornada, con su marca de partida y, al terminar, su resultado, incluso sin conexión.

## Requirements

### Requirement: Selección de jornada
La web MUST mostrar las jornadas disponibles, la más reciente primero, y MUST permitir abrir cualquiera de ellas.

#### Scenario: Varias jornadas extraídas
- **WHEN** se han extraído las jornadas 14035 y 14036
- **THEN** la web muestra ambas con su nombre y fecha, con la 14036 en primer lugar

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

### Requirement: Detalle por prueba y atleta
Para cada prueba mostrada, la web MUST indicar la descripción de la prueba, el grupo o serie y su hora, y para cada atleta su nombre, dorsal, categoría, orden o calle y su MI si la tiene.

#### Scenario: Atleta en una prueba
- **WHEN** se muestra "Longitud Sub 10 Masculino" para "A.D. Sprint"
- **THEN** aparece "Grupo A - 10:30" y el atleta "Tonó Pogaze Geveno", dorsal 144, S10, orden 9, MI 2.95

#### Scenario: Carrera por series
- **WHEN** se muestra "500m Sub 10 Femenino" para "Atletismo Moralzarzal"
- **THEN** cada atleta aparece bajo su serie con el nombre que publica la FAM (p. ej. "Serie 3 - 10:57")

### Requirement: Búsqueda por nombre o dorsal
La web MUST permitir buscar atletas por parte de su nombre, sin distinguir mayúsculas ni acentos, o por su dorsal, y MUST mostrar todas las pruebas de los atletas encontrados.

#### Scenario: Búsqueda por nombre sin acentos
- **WHEN** se busca "tono pogaze"
- **THEN** aparece "Tonó Pogaze Geveno" con todas sus pruebas, grupos y horas de la jornada

#### Scenario: Búsqueda por dorsal
- **WHEN** se busca "144"
- **THEN** aparece el atleta con dorsal 144 y sus pruebas

#### Scenario: Sin coincidencias
- **WHEN** se busca un texto que no coincide con ningún atleta
- **THEN** la web indica que no hay resultados

### Requirement: Resultados en jornadas finalizadas
Cuando una prueba tenga resultados, la web MUST mostrar junto a cada atleta su resultado y su puesto con su nombre.

#### Scenario: Prueba finalizada
- **WHEN** se consulta una prueba finalizada
- **THEN** cada atleta mostrado incluye su resultado y su puesto además de su MI de partida

#### Scenario: Atleta no presentado o sin marca
- **WHEN** un atleta figura en la FAM con resultado "DNS", "DNF", "DQ" o "NM"
- **THEN** la web muestra exactamente ese texto como resultado, sin puesto

### Requirement: Vista por atleta
Además de la vista por hora, la web MUST ofrecer una vista agrupada por atleta, que muestre para cada atleta seleccionado (por club o búsqueda) todas sus pruebas de la jornada ordenadas por hora del grupo o serie.

#### Scenario: Atleta con varias pruebas
- **WHEN** en la vista por atleta del club "Atletismo Moralzarzal" se mira a "Vunuro Lovuvidita Niden"
- **THEN** aparecen juntas sus dos pruebas, "Longitud Sub 10 Masculino" (Grupo D) y "500m Sub 10 Masculino" (Serie 2), ordenadas por hora

### Requirement: Indicador de mejora de la MI
Cuando un atleta obtenga un resultado mejor que su MI de partida, la web MUST señalarlo. En carreras es mejor un tiempo menor y en concursos una marca mayor. No se indica mejora si falta la MI o el resultado no es una marca.

#### Scenario: Mejora en un concurso
- **WHEN** "Vunuro Lovuvidita Niden" parte con MI 3.41 en Longitud y obtiene 3.58
- **THEN** su resultado aparece con el indicador "Mejora MI"

#### Scenario: Mejora en una carrera
- **WHEN** "Renus Murivodir Neverarul" parte con MI 2:00.56 en 500m y obtiene 1:48.76
- **THEN** su resultado aparece con el indicador "Mejora MI"

#### Scenario: Sin MI o sin marca
- **WHEN** un atleta no tiene MI, o su resultado es "DNS", "DNF", "DQ" o "NM"
- **THEN** no se muestra el indicador

### Requirement: Identidad visual compatible con la FAM
La web MUST usar tonos rojos compatibles con la web de la FAM y MUST NOT usar su logotipo ni presentarse como web oficial; MUST indicar que los datos proceden de atletismomadrid.com y MUST NOT presentarse como web de ningún club concreto.

#### Scenario: Pie de página
- **WHEN** se abre cualquier jornada
- **THEN** se ve el enlace a atletismomadrid.com como procedencia de los datos, no aparece el logotipo de la FAM y el pie no atribuye la web a ningún club

### Requirement: Uso desde el móvil
La web MUST poder usarse cómodamente en la pantalla de un móvil, sin desplazamiento horizontal.

#### Scenario: Pantalla estrecha
- **WHEN** se abre la web en un móvil de 360 px de ancho
- **THEN** todo el contenido se lee sin desplazamiento horizontal

### Requirement: Funcionamiento sin conexión
Una vez abierta una jornada con conexión, la web MUST seguir mostrándola sin conexión en ese mismo dispositivo.

#### Scenario: Bloqueo de red durante la jornada
- **WHEN** un usuario abrió la jornada la víspera y el día de la competición no tiene acceso a la web
- **THEN** puede consultar la jornada con los últimos datos descargados

#### Scenario: Actualización con conexión
- **WHEN** hay conexión y existen datos más recientes de la jornada
- **THEN** la web muestra los datos más recientes

### Requirement: Fichero único compartible por jornada
Por cada jornada, el sistema MUST generar un único fichero HTML con todos sus datos incluidos que ofrezca la misma consulta por club, nombre y dorsal y funcione abierto directamente en el móvil, sin conexión.

#### Scenario: Compartir por WhatsApp
- **WHEN** se descarga el fichero de la jornada 14036 y se envía por WhatsApp
- **THEN** quien lo recibe lo abre en su móvil y puede filtrar por club y buscar atletas sin conexión

### Requirement: Datos publicados limitados
La web MUST mostrar solo datos de las jornadas tal como los publica la FAM y MUST NOT mostrar la licencia federativa de los atletas.

#### Scenario: Contenido publicado
- **WHEN** se inspeccionan los ficheros publicados de la web
- **THEN** no contienen licencias federativas

### Requirement: Botón de compartir o descargar según el dispositivo
La web MUST ofrecer el fichero de la jornada con un botón cuyo texto, icono y color dependan del dispositivo: «Compartir por WhatsApp», con el icono de WhatsApp y en verde WhatsApp, en un dispositivo móvil que permita compartir ficheros desde el navegador, y «Descargar», con un icono de descarga y en el color de acento de la web, en cualquier otro.

#### Scenario: Móvil que permite compartir
- **WHEN** se abre una jornada en un móvil cuyo navegador permite compartir ficheros
- **THEN** el botón verde muestra el icono de WhatsApp y el texto «Compartir por WhatsApp»

#### Scenario: Ordenador
- **WHEN** se abre una jornada en un ordenador
- **THEN** el botón, del color de acento de la web, muestra un icono de descarga y el texto «Descargar»

#### Scenario: Móvil que no permite compartir ficheros
- **WHEN** se abre una jornada en un móvil cuyo navegador no permite compartir ficheros
- **THEN** el botón, del color de acento de la web, muestra el icono de descarga y el texto «Descargar»

#### Scenario: Legibilidad del botón verde
- **WHEN** se muestra el botón «Compartir por WhatsApp», en modo claro u oscuro
- **THEN** su texto y su icono se leen con contraste suficiente sobre el verde

#### Scenario: Fichero recibido por WhatsApp
- **WHEN** se abre el fichero único de una jornada recibido por WhatsApp
- **THEN** no se muestra el botón de compartir ni de descargar

### Requirement: Compartir el fichero desde el móvil
Al pulsar «Compartir por WhatsApp», la web MUST abrir la hoja de compartir del dispositivo con el fichero único de la jornada ya adjunto, para poder enviarlo por WhatsApp sin descargarlo antes. Si la persona cancela, no MUST ocurrir nada más, y si compartir falla, la web MUST descargar el fichero e indicarlo.

#### Scenario: Compartir
- **WHEN** se pulsa «Compartir por WhatsApp» en un móvil que lo permite
- **THEN** se abre la hoja de compartir del dispositivo con el fichero de la jornada adjunto, donde aparece WhatsApp entre los destinos

#### Scenario: Cancelar
- **WHEN** se abre la hoja de compartir y la persona la cierra sin elegir destino
- **THEN** la web no descarga nada ni muestra ningún error

#### Scenario: Fallo al compartir
- **WHEN** el dispositivo no puede compartir el fichero en el momento de pulsar el botón
- **THEN** el fichero se descarga y la web indica que se ha descargado para enviarlo manualmente

### Requirement: Nombre claro del fichero de la jornada
El fichero que se comparte o se descarga MUST tener un nombre reconocible por quien lo recibe, que incluya el identificador de la jornada.

#### Scenario: Nombre del fichero
- **WHEN** se comparte o se descarga el fichero de la jornada 14036
- **THEN** el fichero se llama «jornada-14036.html»

### Requirement: Horarios de calentamiento, cámara y pista
Cuando un grupo tenga horarios, la web MUST mostrar junto a él las que tenga de estas horas, en este orden: acceso a calentamiento, cámara de llamadas, acceso a pista e inicio, con la hora de inicio resaltada y sin hueco ni marca por las que falten. MUST mostrarlas una vez por grupo en la vista por hora y, en la vista por atleta, para cada prueba de cada atleta.

#### Scenario: Vista por hora
- **WHEN** se muestra "800m Femenino - Serie 2" con calentamiento 15:24, cámara 15:54, pista 15:59 e inicio 16:04
- **THEN** la tarjeta del grupo muestra una sola vez las cuatro horas, con el inicio resaltado, antes de la lista de atletas

#### Scenario: Grupo con acceso e inicio
- **WHEN** se muestra un grupo cuya convocatoria da acceso 09:30 e inicio 10:00
- **THEN** la tarjeta muestra «Cámara» 09:30 e «Inicio» 10:00, con el inicio resaltado, y la hora del grupo es las 10:00

#### Scenario: Falta una hora
- **WHEN** un grupo tiene cámara 10:05, pista 10:10 e inicio 10:30, sin calentamiento
- **THEN** la tarjeta muestra solo esas tres horas

#### Scenario: Vista por atleta
- **WHEN** en la vista por atleta una atleta tiene dos pruebas con horarios
- **THEN** cada una de sus pruebas muestra sus horas

#### Scenario: Fichero compartible
- **WHEN** se abre el fichero único de una jornada con horarios
- **THEN** muestra las mismas horas que la web

#### Scenario: Pantalla estrecha
- **WHEN** se muestran de una a cuatro horas en un móvil de 360 px de ancho
- **THEN** las horas y sus etiquetas se leen completas, sin desplazamiento horizontal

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

### Requirement: Versión publicada de la web
Con conexión, la web MUST usar la versión publicada en ese momento, también en un dispositivo que ya la hubiera abierto, sin que la persona tenga que hacer nada. MUST usar la copia guardada solo cuando no haya conexión o la red no responda en unos segundos.

#### Scenario: Cambia la web entre dos visitas
- **WHEN** se publica una versión nueva de la web y alguien que ya la había abierto vuelve a entrar con conexión
- **THEN** ve la versión nueva en esa misma visita

#### Scenario: Red que no responde
- **WHEN** alguien que ya la había abierto entra con una red que no responde
- **THEN** la web aparece con la copia guardada tras unos segundos

### Requirement: Hora de los datos visible
La web y el fichero compartible MUST mostrar en la cabecera de la jornada «Datos del <día> <mes abreviado>, <hh:mm>» con la hora de los datos, en hora de Madrid.

#### Scenario: Cabecera
- **WHEN** se abre una jornada en lista de salida con datos del 26/11/2026 a las 15:45 UTC
- **THEN** la cabecera muestra «Lista de salida · Datos del 26 nov, 16:45»

#### Scenario: Dispositivo en otra zona horaria
- **WHEN** esa jornada se abre en un dispositivo configurado en otra zona horaria
- **THEN** la cabecera sigue mostrando las 16:45

### Requirement: Texto del inicio de la prueba
Cuando un grupo empiece a una hora distinta de la de su prueba, la web MUST indicarlo en la vista por hora como «Inicio prueba general: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo a las 16:25
- **THEN** la tarjeta del grupo muestra «Inicio prueba general: 16:05»

#### Scenario: Misma hora
- **WHEN** el grupo empieza a la hora de la prueba
- **THEN** no se muestra «Inicio prueba general»
