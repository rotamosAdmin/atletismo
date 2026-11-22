# Spec Delta

## REMOVED Requirements

### Requirement: Club propio configurable
**Reason**: Esta configuración se sigue usando (avisos de nombres parecidos), pero no pertenece al historial, que desaparece. Se traslada sin cambios de comportamiento a `extraccion-jornada-fam`.
**Migration**: Ver el requisito «Club propio configurable» añadido a `extraccion-jornada-fam`; `club.json` no cambia.

### Requirement: Registro de resultados de la jornada
**Reason**: Se elimina el historial de resultados para no acumular datos de menores (nombre, fecha de nacimiento y licencia) entre jornadas.
**Migration**: Ninguna. Quien quiera conservar sus propios resultados debe hacerlo fuera del repositorio; `historial/resultados.csv` se borra, también del historial de git.

### Requirement: Sin duplicados al repetir la extracción
**Reason**: Desaparece el historial, y con él esta regla.
**Migration**: Ninguna.

### Requirement: Identificación estable del atleta
**Reason**: Solo servía para agrupar resultados entre jornadas y temporadas en el historial.
**Migration**: Ninguna.

### Requirement: Historial privado
**Reason**: Sin historial no hay nada que mantener privado; la garantía de que la web no publica licencias se conserva en `extraccion-jornada-fam`.
**Migration**: Ninguna.

### Requirement: Historial legible en una hoja de cálculo
**Reason**: Desaparece el fichero del historial.
**Migration**: Ninguna.
