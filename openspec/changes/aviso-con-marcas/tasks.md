# Tasks

## 1. Contenido del aviso

- [x] 1.1 Ampliar `contenido_aviso()` en `fam/avisos.py` para que cada atleta lleve `mi`, `calle` y `orden` copiados campo a campo, sin resultado, puesto, licencia ni nacimiento, y verificarlo con un test que compare las claves exactas de cada atleta
- [x] 1.2 Ordenar los atletas de cada entrada por calle u orden de salida (calle distinta de "0", si no orden), con los que no tienen ninguno al final por dorsal, y verificar con tests de una serie con calles 6 y 2 y de un grupo sin calle ni orden
- [x] 1.3 Añadir los auxiliares que dan el texto de cada dato ("Calle 5", "Orden 3", vacío; "MI 8.86", "Sin MI"; "la prueba empieza a las X" solo si difiere de la del grupo) y verificarlos con tests unitarios de cada caso
- [x] 1.4 Verificar que `resumen()` cambia al cambiar la MI, la calle o el orden de un atleta del club y sigue sin cambiar al llegar resultados; test de la huella en esos tres cambios y con resultados

## 2. Cuerpo del correo

- [x] 2.1 Mostrar calle u orden, MI y la nota de hora de la prueba en `cuerpo_texto()` y `cuerpo_html()` usando los auxiliares de la tarea 1.3, y verificar con los tests de cuerpo, que dejan de exigir la ausencia de MI y pasan a exigir su presencia junto a cada atleta
- [x] 2.2 Mantener los tests de que el texto y el HTML llevan lo mismo (pruebas, horas, atletas, calles u órdenes y MI) y de que ninguno incluye resultados, puestos, licencias ni nacimiento, con un atleta de la fixture que tenga los tres datos

## 3. PDF

- [x] 3.1 Rehacer la tabla de `fam/aviso_pdf.py` con las columnas Dorsal, Atleta, Cat., Calle/Orden y MI, y la nota de hora de la prueba, sumando 180 mm y sin romper la regla de no partir una prueba entre páginas; verificar con los tests del PDF actualizados (texto de MI y "Sin MI", calle u orden, y un nombre largo que no desborda su celda)
- [x] 3.2 Añadir al PDF una subclase de `FPDF` con pie "Página X de N" en todas las páginas, usando `alias_nb_pages()`, y verificar con un PDF de una página ("Página 1 de 1") y con otro de varias páginas ("Página 1 de 3", "Página 2 de 3", "Página 3 de 3")
- [x] 3.3 Añadir la cabecera "<jornada> <fecha> Club: <club>" solo desde la segunda página y verificar que aparece en la 2 y la 3 y no en la 1, y que la cabecera no hace que una prueba se corte
- [x] 3.4 Cambiar `_alto_bloque()` para contar la nota de hora de la prueba y verificar con un test de varias páginas con grupos que empiezan después que la prueba

## 4. Reenvío y documentación

- [x] 4.1 Verificar en un test de integración que, tras un envío, relanzar con cambio de calle, de orden o de MI de un atleta del club reenvía el aviso solo a ese club, y que relanzar con resultados no reenvía
- [x] 4.2 Actualizar `README.md` y el ejemplo de correo, si los menciona, para describir el contenido nuevo del aviso (MI, calle u orden, paginación) y verificar que ya no dicen que el aviso no incluye la MI
- [x] 4.3 Generar el PDF y el cuerpo de la jornada 14038 con `--simular-avisos`, sin enviar nada, y revisar a mano que la MI y la calle u orden coinciden con lo que muestra la web
- [x] 4.4 Ejecutar la batería completa (`python -m pytest`) y verificar que pasa entera

## Workflow follow-up

- Probar un envío real con el correo ya configurado y comprobar que PDF y cuerpo se ven bien en el móvil.
- Archivar el cambio y sincronizar la spec `aviso-por-email` una vez revisado.
