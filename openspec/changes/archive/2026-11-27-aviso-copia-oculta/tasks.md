# Tasks

## 1. Configuración

- [x] 1.1 Leer `cco` en `cargar_avisos`, hacer `emails` opcional cuando haya `cco` y quitar de las visibles las repetidas; verificar con tests: solo visibles, solo ocultas, ambas, repetida con otras mayúsculas, ninguna dirección y valores no válidos.

## 2. Envío y salida

- [x] 2.1 Construir el mensaje con `Bcc`, y con el remitente en `To` si no hay visibles; verificar con un test sobre el `send_message` real (con `sendmail` sustituido) que el sobre incluye todas las direcciones y que el mensaje transmitido no contiene ninguna oculta ni cabecera `Bcc`.
- [x] 2.2 Mostrar en el envío y en la simulación las direcciones ocultas marcadas como «copia oculta»; verificar con tests de salida, incluido que no aparece ningún valor de `correo.json`.

## 3. Documentación

- [x] 3.1 Actualizar `README.md` y `avisos.ejemplo.json` con `cco` (direcciones ficticias), la copia que recibe el remitente y cómo reenviar a un destinatario nuevo; verificar que el ejemplo se carga con `cargar_avisos` en un test y que `python -m pytest` pasa.

## Workflow follow-up

- Añadir las direcciones ocultas reales a `avisos.json`, subirlo a `main` y comprobar con «Simular avisos».
- Archivar el cambio cuando un correo real haya llegado a una dirección oculta sin mostrarla.
