# Proposal

## Why

En las jornadas de la Federación de Atletismo de Madrid (FAM) es difícil saber a qué hora, en qué prueba y en qué grupo compite cada atleta del club, y con qué marca parte. La información existe en la web de resultados en directo de la FAM, pero está repartida en una página por prueba, mezclando todos los clubes. Además, una vez acabada la jornada no queda un registro propio de los resultados de nuestros atletas.

## What Changes

- Nuevo script que, a partir de la URL `.../resultadosDirecto/<id>/index.html` de una jornada, recorre todas las pruebas y extrae grupos, horas, atletas, clubes, marca mínima personal (MI) y, si la jornada ha terminado, resultados y puestos.
- Ejecución bajo demanda pasando la URL desde un ordenador con conexión normal (la web de la FAM rechaza las peticiones desde GitHub Actions), con un único comando que publica una web estática (Netlify, repo privado).
- Web pensada para el móvil: se elige un club o se busca a un atleta por nombre o dorsal, y se ven sus pruebas, grupo, hora y MI. Cuando la jornada ha terminado, también resultado y puesto.
- Resistencia a los bloqueos de IP en España durante los partidos de LaLiga: la web funciona sin conexión una vez abierta y se genera además un fichero HTML único por jornada para compartirlo (p. ej. por WhatsApp).
- Historial privado de resultados de los atletas del club, acumulado jornada a jornada, que no se publica en la web.

## Capabilities

### New Capabilities
- `extraccion-jornada-fam`: lectura de una jornada de la web de resultados en directo de la FAM (pruebas, grupos, atletas, MI, resultados) y su conversión a datos estructurados, lanzada a partir de una URL.
- `consulta-jornada`: web pública de consulta de una jornada por club, nombre o dorsal, usable sin conexión y también como fichero único compartible.
- `historial-resultados`: registro privado y acumulativo de los resultados de los atletas del club, identificados de forma estable entre temporadas.

### Modified Capabilities
<!-- Ninguna: no existen specs previas en el proyecto. -->

## Impact

- Proyecto nuevo, sin código previo.
- Dependencias externas: estructura HTML de la web de la FAM (plantilla `fam-template-version: 2`), GitHub (repo privado; Actions solo para los tests) y Netlify (plan gratuito).
- Datos personales de menores (nombre, fecha de nacimiento): en la web solo se publica lo que ya publica la FAM para cada jornada; el historial acumulado queda únicamente en el repo privado. La licencia federativa nunca se muestra.
