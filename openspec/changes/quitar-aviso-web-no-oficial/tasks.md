# Tasks

## 1. Pie de la web

- [x] 1.1 Quitar «Web no oficial del club» del pie de `web/index.html`, conservando la procedencia de los datos con el enlace; verificado en el navegador (pie «Datos tomados de los resultados en directo de atletismomadrid.com») y regenerados los ficheros de `web/descargas/` (commit `fc088ac`).

## 2. Textos y documentación

- [ ] 2.1 Cambiar la descripción de `web/manifest.json` para quitar «de los atletas del club» y «(web no oficial)»; verificar que el JSON sigue siendo válido (`python -c "import json; json.load(open('web/manifest.json', encoding='utf-8'))"`).
- [ ] 2.2 Reescribir la primera frase del README («Web no oficial del club para ver, desde el móvil…») sin atribuir la web a un club; verificar leyendo el párrafo.
- [ ] 2.3 Quitar «Web no oficial.» de la sección «Avisos» del README, dejando la procedencia de los datos, que no se usa el logotipo y que la web es pública; verificar con `grep -rni "no oficial" README.md web` sin resultados.
- [ ] 2.4 Ajustar la mención «web no oficial del club» de `openspec/changes/aviso-instalar-pwa/design.md` (línea 75); verificar con `grep -rni "no oficial" openspec/changes --include=*.md --exclude-dir=archive` sin menciones a «del club».

## 3. Comprobación y publicación

- [ ] 3.1 Ejecutar `python -m pytest` (incluye los tests de Node) en verde, y verificar con `grep -rni "no oficial" web README.md` que ya no queda el aviso en el código ni en `web/descargas/`.
- [ ] 3.2 Hacer commit de `web/manifest.json` y `README.md` y subir; verificar que Vercel despliega (`gh api repos/oianer/atletismo/commits/<sha>/statuses`) y que `https://atletismofam.vercel.app/manifest.json` ya no contiene «no oficial».

## Workflow follow-up

- Archivar el cambio al terminar; al archivar, el requisito renombrado y modificado se aplica a `openspec/specs/consulta-jornada/spec.md`.
- No se crea `design.md`: el cambio es de textos y no tiene decisiones técnicas que registrar.
