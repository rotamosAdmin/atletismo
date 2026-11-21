# Tasks

## 1. Preparación

- [x] 1.1 Añadir `fpdf2` a `requirements.txt` y `correo.json` y `.avisos/` a `.gitignore`, y verificar que `pip install -r requirements.txt` termina sin errores y que `git check-ignore correo.json .avisos/enviados.json` los reconoce como ignorados
- [x] 1.2 Crear `correo.ejemplo.json` (servidor, puerto, usuario, contraseña de aplicación, remitente) y `avisos.ejemplo.json` con un club de ejemplo, y verificar que ambos son JSON válido y que no contienen datos reales

## 2. Clubes suscritos (spec: aviso-por-email)

- [x] 2.1 Leer `avisos.json` (lista de clubes con `nombres` y `emails`), con error claro si falta un campo o el JSON es inválido, y que un fichero ausente equivalga a "sin avisos", y verificar con tests los tres casos
- [x] 2.2 Seleccionar, a partir de una jornada, los clubes suscritos que tienen atletas (comparando nombres normalizados con `fam/club.py`), y verificar con tests las variantes "Atletismo Moralzarzal" / "ATLETISMO MORALZARZAL" / "At. Moralzarzal" y un club sin atletas
- [x] 2.3 Informar, para cada club suscrito sin atletas, de los clubes de la jornada con nombre parecido, y verificar con un test que "A. Moralzarzal" se sugiere cuando solo está configurado "Atletismo Moralzarzal"
- [x] 2.4 Ampliar `problemas_privacidad` para que detenga la publicación si `avisos.json` aparece en `web/`, y verificar con un test que lo detecta y que sin él `web/` sigue pasando la comprobación

## 3. PDF del club (spec: aviso-por-email)

- [x] 3.1 Construir el contenido del aviso de un club (pruebas con su hora, grupo y hora del grupo, y los atletas del club con nombre, dorsal y categoría, ordenadas por la hora de la prueba y, a igualdad, la del grupo), y verificar con el fixture 14036 que sale "Altura Sub 14 Femenino" a las 10:15 y que sus atletas están todos y solo ellos
- [x] 3.2 Comprobar con tests que el contenido no incluye MI, resultados, licencias ni atletas de otros clubes, usando el fixture 14035 (con resultados) y un club distinto
- [x] 3.3 Generar el PDF en memoria con `fpdf2` (cabecera con jornada, fecha y lugar, y una tabla por prueba), con los caracteres fuera de Latin-1 sustituidos sin fallar, y verificar con tests que se obtiene un PDF válido con acentos y "ñ" y que un nombre con un carácter fuera de Latin-1 no lanza error
- [x] 3.4 Abrir un PDF generado con el fixture 14036 en un visor y verificar que se lee bien impreso en A4, con acentos correctos y sin cortes a mitad de una prueba
- [x] 3.5 Documentar en `README.md` el formato de `avisos.json` y qué lleva el PDF, y verificar que el ejemplo documentado coincide con `avisos.ejemplo.json`

## 4. Envío y registro (spec: aviso-por-email)

- [x] 4.1 Calcular el resumen del contenido del PDF de un club y jornada, solo sobre lo que muestra el PDF, y verificar con tests que añadir resultados no lo cambia y que cambiar una hora o añadir un atleta sí
- [x] 4.2 Leer y escribir el registro local `.avisos/enviados.json` (clave jornada y club), creándolo si no existe y sin romperse si está vacío o corrupto, y verificar con tests esos casos
- [x] 4.3 Generar el cuerpo del correo en texto plano desde el mismo contenido que el PDF (una línea de aviso automático y, por prueba, hora, descripción, grupo con su hora y atletas con dorsal y categoría), y verificar con tests que contiene las mismas pruebas, horas y atletas que el PDF y que no incluye MI, resultados ni licencias
- [x] 4.4 Enviar un correo por club con `smtplib`, con todas las direcciones del club en "Para", asunto con jornada y fecha, el cuerpo de la tarea anterior y el PDF adjunto, leyendo las credenciales de `correo.json`, y verificar con un servidor SMTP falso en un test que el mensaje, las direcciones y el adjunto son correctos
- [x] 4.5 Hacer que un fallo de envío a un club se informe con su nombre, no se registre como enviado y no impida el envío a los demás, y que falte `correo.json` se informe sin enviar nada ni romper la publicación, y verificar los tres casos con tests
- [x] 4.6 Documentar en `README.md` cómo crear `correo.json` con una contraseña de aplicación y recomendar una cuenta dedicada, y verificar que el ejemplo documentado coincide con `correo.ejemplo.json`
- [x] 4.7 Añadir al correo una versión HTML (multipart/alternative) generada desde el mismo contenido que el PDF, con título de la jornada y cada prueba resaltados, estilos en línea y texto escapado, conservando la versión de texto plano, y verificar con tests que ambas partes llevan las mismas pruebas, horas y atletas, que no hay MI, resultados ni licencias, y que un nombre con caracteres de HTML se escapa

## 5. Integración en `--publicar` (spec: aviso-por-email)

- [x] 5.1 Orquestar el aviso (clubes con atletas, solo si la jornada está en "Lista de salida", sin reenviar si el resumen coincide con el registrado y registrando solo tras un envío correcto) y verificar con tests los escenarios de la spec: primera publicación, relanzar con resultados sin reenvío, cambio de hora con reenvío, jornada en curso y finalizada
- [x] 5.2 Llamar al aviso desde `python -m fam` tras `publicar()` solo si este termina bien (incluido "sin cambios"), añadir las opciones `--simular-avisos` y `--sin-avisos` y mostrar un resumen de enviados, omitidos y fallidos, y verificar con tests que con un fallo de `git push` no se envía nada y que la simulación no envía ni escribe el registro, con y sin `--publicar`
- [x] 5.3 Documentar en `README.md` el flujo completo y las dos opciones, y verificar el texto lanzando `--simular-avisos` contra la jornada 14036 real

## 6. Verificación de extremo a extremo

- [x] 6.1 Con una jornada real en lista de salida, y direcciones propias en `avisos.json`: lanzar `--simular-avisos`, después publicar con `--publicar`, y comprobar que llega un correo con el PDF correcto, que relanzar no reenvía y que tras cambiar una hora (o añadir un atleta en un HTML alterado) sí se reenvía
- [x] 6.2 Enviar el primer aviso real a la dirección de la entrenadora con una jornada futura, y comprobar con ella que desde el móvil se entiende el correo sin abrir el adjunto, que el PDF se abre, y que el correo no cae en la carpeta de spam

## Workflow follow-up

- Archivar el cambio cuando la verificación de extremo a extremo esté completa.
- Hacerlo después de archivar `planning-jornada-fam`, que este cambio da por existente.
