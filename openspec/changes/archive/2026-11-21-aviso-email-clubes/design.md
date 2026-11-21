# Design

## Context

Ver proposal.md para la motivación y la spec `aviso-por-email` para los requisitos.

Estado actual, relevante para el diseño:

- `python -m fam <url> --publicar` ya extrae la jornada, escribe `web/`, comprueba la privacidad, hace un único commit y `git push`. Se ejecuta en un ordenador doméstico, porque la FAM bloquea los servidores de GitHub Actions.
- `publicar()` termina pronto con código 0 cuando no hay cambios que commitear. El envío de avisos no debe depender de que haya commit.
- `fam/club.py` ya normaliza nombres de club y sugiere nombres parecidos. `fam/salida.py` calcula el estado de la jornada: "Lista de salida", "En curso" o "Finalizada".
- No hay generación de PDF ni envío de correo. El `.gitignore` no cubre ningún fichero de credenciales.

## Goals / Non-Goals

**Goals:**
- Un único paso en el comando existente, sin servicios nuevos ni cuentas de pago.
- Que enviar un correo por error a un club externo sea difícil: simulación, sin repeticiones y sin mezclar datos de clubes.

**Non-Goals:**
- Correos con resultados ni un PDF por atleta (ver proposal.md, fuera de alcance).
- Un registro de envíos compartido entre ordenadores: se asume que se publica desde uno.
- Gestión de bajas o altas desde un formulario: el fichero se edita a mano.

## Decisions

### 1. Flujo dentro de `--publicar`

```
main()
  extrae -> escribe web/ e historial     (ya existe)
  publicar(raiz, mensaje)                (ya existe)
      |  ok (con commit o "sin cambios")
      v
  avisar_clubes(jornada, publicos)       NUEVO
      lee avisos.json
      si estado != "Lista de salida": fin
      por cada club suscrito:
        atletas del club en la jornada?  no -> log "no compite" + parecidos
        pdf = generar_pdf(club, jornada)
        h   = resumen(contenido del pdf)
        registro[jornada, club] == h ?   si -> omitir
        enviar correo                    ok -> registro[jornada, club] = h
                                         error -> informar, seguir con el siguiente
```

- El envío va **después** de `publicar()` y solo si este devuelve 0. Si el push falla, no se envía nada. Así el aviso nunca apunta a una web que no se ha publicado.
- Los avisos se procesan solo con `--publicar`. `--simular-avisos` también funciona sin `--publicar`, ya que no envía ni escribe registro, y `--sin-avisos` los omite.
- El código de salida del comando no cambia por un fallo de correo: la publicación ya está hecha. Los fallos se muestran como `AVISO:` y al final un resumen (enviados, omitidos, fallidos).
- *Alternativa descartada:* enviar antes de publicar. Se descarta porque un fallo del push dejaría correos enviados sin web actualizada.

### 2. `avisos.json`: formato y ubicación

```json
[
  { "nombres": ["Atletismo Moralzarzal", "At. Moralzarzal"],
    "emails":  ["entrenadora@ejemplo.es"] }
]
```

- En la raíz del repo, junto a `club.json`, y **fuera de `web/`**. Va versionado en el repo privado, ya que es la fuente de verdad de la configuración y los cambios quedan en el historial de git.
- La coincidencia de nombres reutiliza la normalización de `fam/club.py`. `club.json` y `avisos.json` se mantienen **separados**: el primero es el "club propio" del historial privado; el segundo es una lista de clubes con correo.
- `problemas_privacidad(web/)` se amplía para detener la publicación si aparece un `avisos.json` dentro de `web/`. Es una red de seguridad, porque el fichero no debería estar ahí.

### 3. Credenciales de correo: `correo.json` ignorado por git

- Fichero `correo.json` en la raíz con servidor, puerto, usuario, contraseña de aplicación y remitente. Se añade a `.gitignore`, y el README incluye un `correo.ejemplo.json`.
- *Alternativa:* variables de entorno. Es más estándar, pero para quien lanza el comando desde Windows es más incómodo de mantener y de comprobar.
- Si falta `correo.json` y hay clubes a quienes enviar, se informa claramente y no se envía nada. La publicación no se ve afectada.
- Se recomienda una cuenta dedicada al aviso, no la personal, porque envía a terceros.

### 4. PDF con `fpdf2`

- Contenido y orden según la spec. Se agrupa por prueba, ordenadas por la hora de la prueba y, a igualdad, por la hora del grupo. Para cada prueba: hora, descripción, grupo con su hora y filas con nombre, dorsal y categoría.
- El PDF se genera **en memoria** y se adjunta al correo. No se guarda ningún fichero.
- Fuente base de `fpdf2` (Latin-1): cubre los acentos y la "ñ" del castellano. Los caracteres fuera de Latin-1 que pudieran aparecer en nombres se sustituyen por su equivalente sin tilde o por "?", en lugar de fallar.
- *Alternativas descartadas:* imprimir a PDF desde un navegador sin interfaz (depende de que haya navegador y es más frágil) y `weasyprint` (instalación pesada en Windows).
- No se reutiliza la lógica de `app.js`. El PDF no lleva MI ni "Mejora MI", así que no hace falta duplicar esa comparación.

### 5. Evitar repeticiones: registro local de envíos

- Se guarda en un fichero local ignorado por git (p. ej. `.avisos/enviados.json`) un resumen (hash) por clave `(jornada, club)`.
- El resumen se calcula **solo sobre lo que lleva el PDF**: datos de la jornada (nombre, fecha, lugar) y, por prueba y grupo, hora, descripción y atletas con nombre, dorsal y categoría. Por eso añadir resultados no lo cambia, y cambiar una hora o un atleta sí.
- Se escribe en el registro **solo cuando el envío termina bien**, de modo que un fallo se reintenta en la siguiente publicación.
- *Trade-off:* al ser local, publicar desde otro ordenador reenvía los avisos de la jornada. Se acepta, porque supone un caso raro y evita versionar otro fichero. Añadir una dirección a un club ya avisado tampoco le reenvía al resto; borrar su entrada del registro fuerza el reenvío.
- *Alternativa descartada:* registro versionado en el repo. Obliga a meter el fichero en el mismo commit que se hace antes de enviar, y a decidir qué hacer si el envío falla después del push.

### 6. Envío con `smtplib`

- Un correo por club con todas sus direcciones en "Para", asunto con el nombre de la jornada y la fecha, el PDF adjunto (nombre de fichero con la jornada y el club) y un cuerpo en texto plano. El cuerpo abre con una línea breve en castellano (que es un aviso automático) y sigue con el resumen por prueba, de modo que sea útil aunque no se abra el adjunto, por ejemplo desde el móvil:

  ```
  10:15  Altura Sub 14 Femenino - Grupo B (10:40)
         Nombre Apellido (dorsal 144, Sub 14)
  ```
- El cuerpo (texto y HTML) y el PDF se generan **desde el mismo contenido** (el de la decisión 4), cada uno con su formato. Así no pueden contradecirse, y el resumen de la decisión 5 vale para ambos.
- El mensaje es `multipart/alternative`: una parte en texto plano (respaldo, se lee igual en cualquier cliente) y una parte HTML con formato sencillo para que se lea mejor: título de la jornada, cada prueba resaltada (hora en negrita, fondo suave), grupo en tono discreto y atletas en una tabla pequeña con el dorsal en negrita. Solo estilos en línea, sin imágenes, enlaces ni scripts, para que se vea igual en Gmail, Outlook y el móvil y no suba el riesgo de spam. Todo texto dinámico se escapa para HTML.
- *Alternativa descartada (antes adoptada):* solo texto plano. Se cambió porque resultaba demasiado plano para quien lo lee en el móvil.
- Cada club se envía por separado y en un bloque `try`, para que un error no afecte a los demás.
- Conexión con TLS al servidor de `correo.json`.

## Risks / Trade-offs

- **Un correo a terceros no se puede retirar** → `--simular-avisos`, publicación primero y una sola vez por contenido; el correo solo lleva datos del propio club.
- **Un nombre de club no configurado deja a un club sin aviso, y nadie lo nota** → se informa de los nombres parecidos (ver spec).
- **El correo se marca como spam** → remitente de una cuenta dedicada con contraseña de aplicación, texto breve y sin enlaces sospechosos. Se prueba primero con direcciones propias.
- **Datos de menores en un correo** → solo nombre, dorsal y categoría de su propio club, que ya publica la FAM. Ya no hay MI ni licencias.
- **Direcciones de correo de terceros en el repo** → repo privado, fuera de `web/` y con comprobación de privacidad.
- **Caracteres fuera de Latin-1** en nombres extranjeros → sustitución controlada, no un error que impida generar el PDF.

## Migration Plan

1. Implementar y probar con `--simular-avisos` y direcciones propias.
2. Crear `correo.json` y `avisos.json` en el ordenador desde el que se publica.
3. Primer envío real a una sola dirección del club (la de la entrenadora), con la jornada en lista de salida.
4. Ampliar `avisos.json` a otros clubes solo cuando se haya hablado con ellos. No hay despliegue ni migración de datos.

Para volver atrás basta con vaciar `avisos.json` o usar `--sin-avisos`.
