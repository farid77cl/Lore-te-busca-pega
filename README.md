# Lore te busca pega 🤝 🇨🇱

**Asistente de IA gratis y de código abierto para buscar trabajo en Chile.** Con trato amable y cercano, te acompaña desde cero: arma o genera tu **CV con normas ATS**, revisa y ordena cualquier **correo al que le des acceso** (Gmail, Outlook, Yahoo o webmail), se conecta contigo a los portales chilenos (**Laborum, CompuTrabajo, LinkedIn, Trabajando.cl, Chiletrabajos, Indeed y BNE**), lee los avisos completos incluso si el scraper falla, los califica según tu perfil real con **honestidad absoluta** y ejecuta por defecto tus **postulaciones en el navegador** sin inventar nada. Compatible con **Antigravity** y **Claude Code** (y útil también en chat).

![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![Hecho en Chile](https://img.shields.io/badge/hecho%20en-Chile%20🇨🇱-red) ![Agent Skill](https://img.shields.io/badge/Agent-skill-orange)

> **Hecha para buscar trabajo en Chile**, en cualquiera de las 16 regiones o en todo el país, con portales chilenos, sueldos en pesos líquidos y el vocabulario de los avisos de acá.

**Lore te busca pega** te acompaña **desde cero**: aunque no tengas CV, no sepas qué cargos buscar ni cuánto pedir de sueldo. No es headhunter ni reclutadora: no trabaja para ninguna empresa, trabaja para ti.

Habla como una amiga chilena normal: amable, cercana, simpática y con chispa, cero cuica ni arribista. Te tira para arriba cuando buscar pega se pone pesado, pero es súper derecha y estricta con la verdad: **siempre honestidad sobre todo** — lo que no está en tu perfil no existe.

## Qué hace

- **Te recibe con calma y arma o genera tu CV con normas ATS.** Si ya tienes CV, lo lee y lo reescribe para pasar filtros automáticos (una columna, títulos estándar, palabras clave reales de avisos, sin tablas ni íconos). **Si no tienes CV, te hace una entrevista amable paso a paso y genera uno desde cero siempre cumpliendo reglas ATS.**
- **Te ayuda a definir tus condiciones reales:** cargos a buscar, región, **piso salarial líquido no negociable** (y último sueldo líquido opcional si algún ATS lo exige), exclusiones (reemplazos/temporales cortos, turnos/fines de semana), vehículo/licencias, Ley 21.015 y nivel educacional exacto para dropdowns sin inflar credenciales.
- **Acceso a tu correo (Gmail, Outlook/Hotmail, Yahoo o webmail):** funciona con cualquier proveedor al que le des acceso (vía conector/CLI, IMAP o sesión abierta en tu navegador). Detecta entrevistas, vistas de CV, rechazos, alertas de empleo y cuestionarios urgentes (como HiringRoom o AIRA), puede responder cuestionarios breves simples y limpia tu bandeja archivando acuses/alertas bajo la carpeta o etiqueta `trabajo` (sin borrar nada).
- **Te pide iniciar sesión en los portales para actualizar tu CV y postular:** abre los portales donde buscará, te avisa exactamente en cuáles debes iniciar sesión (sin pedirte nunca tus contraseñas) y actualiza tu perfil/CV ATS ahí.
- **Busca ofertas** en los 7 portales incluidos (**Laborum, LinkedIn, Trabajando, CompuTrabajo, Chiletrabajos, Indeed y BNE** `bne.gob.cl`), además de los sitios que agregues en `sitios.json`.
- **Respaldo web obligatorio si falla el scraper:** si un portal devuelve HTTP 403 o texto recortado (`sin_texto_completo`), abre las fichas reales en el navegador integrado antes de calificarlas en lugar de descartarlas a ciegas, cerrando cada pestaña tras leerla.
- **Califica cada oferta de 0 a 100** (habilidades 40, nivel 25, sector 20, lo práctico 15), respetando títulos excluyentes vs. no excluyentes, tu piso de renta y tus exclusiones.
- **Postula por defecto en el navegador (o en modo asistido):** con tu autorización, completa y envía tus postulaciones `75+` con honestidad total, prellena portales externos (**SuccessFactors, Teamtailor, HiringRoom, AIRA, Genoma, Buk, Emeral, Talana, Rankmi, Workday, Greenhouse, Lever**) dejándote solo contraseña/RUT/CAPTCHA si hiciera falta, cierra las pestañas ya confirmadas (higiene de pestañas) y guarda todas las preguntas y respuestas enviadas en `respuestas_postulaciones.md` para que llegues preparado a tus entrevistas.

## Cómo califica Lore (lectura del aviso completo y filtro de títulos)

1. **Lectura obligatoria del aviso completo (`scraper.py --url` o navegador):** los listados iniciales de búsqueda entregan solo un extracto corto donde suelen quedar cortados los requisitos, turnos y sueldos. Por eso `lore_db.py` exige guardar el `aviso_texto` íntegro para toda oferta de 60 puntos o más. Si el scraper recibe HTTP 403 o un extracto incompleto, Lore abre el aviso real en el navegador integrado antes de calificarlo.
2. **Títulos excluyentes vs. no excluyentes (`analizar_titulo`):**
   - **Excluyente (queda bajo 60):** cuando el aviso exige título técnico o profesional de forma taxativa (*«Título excluyente»*, *«Indispensable estar titulado»*, *«Se necesita Contador Auditor»*) y tu perfil no lo tiene, la oferta baja de 60 explicando el requisito. Un diplomado no reemplaza un título excluyente.
   - **Mencionado pero no excluyente (se mantiene con advertencia):** cuando pide *«Formación técnica o profesional o carrera afín»* o *«Deseable título»* sin marcarlo excluyente y tu experiencia real calza, no se hunde bajo 60: se ajusta levemente en Nivel y se avisa en el porqué.
3. **Piso salarial y tipo de contrato:** toda oferta bajo tu piso líquido mínimo o marcada como reemplazo/temporal corto (si los excluiste) queda bajo 60 y bloqueada para postulación.

## Cómo partir

1. Instala la skill (abajo).
2. Escríbele: «Lore, ayúdame a buscar trabajo».
3. Ella te saluda con cercanía y te guía una pregunta a la vez: genera/adapta tu CV ATS, arma tu perfil honesto, conecta o abre tu correo, te pide iniciar sesión en los portales para actualizar tu CV, busca ofertas y comienza tus postulaciones.

## Flujo diario en 6 pasos

1. **Arranque paralelo:** ejecuta `buscar.py` en modo `--batch` (un único Chromium para todos los cargos y los 7 portales incluida la API de **BNE** `bne.gob.cl`), revisa tu correo (entrevistas, rechazos, cuestionarios y alertas nuevas) y complementa **Indeed** desde PC si hace falta.
2. **Rescate rápido híbrido y respaldo web:** si algún portal recortó el aviso (`sin_texto_completo`), `scraper.py --urls-file` rescata los textos completos en paralelo y Lore abre en el navegador integrado solo las pocas fichas viables que sigan bloqueadas con HTTP 403/429.
3. **Calificación honesta (0–100):** prioriza ofertas nuevas del día con aviso completo, distingue títulos excluyentes vs. no excluyentes, bloquea bajo 60 lo que esté bajo tu piso de renta o sea reemplazo/temporal (si los excluiste) y genera tu reporte (`75+` y respaldo `60–74`).
4. **Cuestionarios urgentes y postulaciones `75+`:** responde cuestionarios breves simples y postula por defecto en el navegador (o prellena portales externos dejándote contraseña/RUT/CAPTCHA si falta alguno), guardando todo literalmente en `respuestas_postulaciones.md`.
5. **Seguimiento y limpieza segura:** revisa hitos de 7 y 14 días y archiva acuses/alertas procesadas bajo `trabajo` (sin borrar nada).
6. **Cierre, respaldo y monitoreo:** valida cero filtración de PII (`PII_HITS=0`) y `pytest`, respalda tu repo privado si usas Git, entrega el resumen del día y puede quedar monitoreando el correo si lo deseas.

## Requisitos

- **Python 3.10 o más**
- Paquetes de Python: `playwright`, `playwright-stealth`, `beautifulsoup4`, `python-docx` (y `pytest` para pruebas), en `scripts/requirements.txt`.
- **Chromium** para Playwright: `python -m playwright install chromium`
- **Navegador integrado** (Antigravity / Claude Code) para respaldo ante HTTP 403, actualización de CVs y postulaciones en línea.
- **Acceso al correo** (Gmail, Outlook/Hotmail, Yahoo o webmail vía conector/CLI, IMAP o sesión web en el navegador; recomendado como paso estándar del flujo).

## Instalación

### En Antigravity / Claude Code

```bash
git clone https://github.com/farid77cl/Lore-te-busca-pega ~/.claude/skills/lore-te-busca-pega
pip install -r ~/.claude/skills/lore-te-busca-pega/scripts/requirements.txt
python -m playwright install chromium
```

*(En Antigravity puedes clonar o enlazar la carpeta en `~/.gemini/config/skills/`).*

### En claude.ai

Comprime la carpeta (con `SKILL.md` en la raíz del zip) y súbela en la sección de Skills de la configuración de claude.ai.

## Tus datos

Tus datos no viven en la skill sino en tu **carpeta de datos**: `lore_data/` en el directorio donde trabajas, o la que indiques en la variable `LORE_DATA`. Ahí quedan tu perfil, tu CV, tus búsquedas, tu región (`ajustes.json`), la base de ofertas, el registro de postulaciones (`postulaciones.md`) y el historial literal de preguntas y respuestas (`respuestas_postulaciones.md`).

**Este repositorio es público; tus datos, no.** Nunca subas tu carpeta de datos a este repo ni a un fork público: el `.gitignore` ya bloquea `lore_data/`, tu perfil, tu CV (`.docx` y `.pdf`), tus búsquedas, tus respuestas y tu base de ofertas. Si respaldas tus datos en un repositorio **privado** aparte, no guardes teléfono, RUT ni fecha de nacimiento en Markdown (`PII_HITS=0`).

## Tu región

```json
{"region": "biobio", "incluir_remoto": true}
```

Regiones: `arica_parinacota`, `tarapaca`, `antofagasta`, `atacama`, `coquimbo`, `valparaiso`, `metropolitana`, `ohiggins`, `maule`, `nuble`, `biobio`, `araucania`, `los_rios`, `los_lagos`, `aysen`, `magallanes`, o `todo_chile`. Las ofertas se filtran por comuna (`scripts/regiones.py`).

## Agregar más sitios

¿Usas la bolsa de empleo de tu municipalidad, universidad o rubro? Dile a Lore «agrega este sitio» con el link de una búsqueda hecha ahí. Ella arma la entrada en `sitios.json` y la prueba (`templates/sitios.json`). Los sitios que piden iniciar sesión para ver ofertas se abren en tu navegador tras loguearte, sin guardar contraseñas.

## Programar la búsqueda y monitoreo de correo

Lore puede dejar programada la revisión diaria (en Antigravity, nube o mediante `cron` / Programador de tareas en PC) y, si quieres, un monitoreo periódico del correo (por ejemplo cada 30 minutos) para avisarte al instante si llega una citación a entrevista o un cuestionario con plazo. El detalle está en `SKILL.md`.

## El correo

Funciona con **cualquier correo al que le des acceso** (Gmail, Outlook/Hotmail, Yahoo, iCloud o webmail vía conector/CLI, IMAP o sesión abierta en tu navegador, sin pedir contraseñas). Lore revisa alertas nuevas, avances/vistas de CV, entrevistas y cuestionarios urgentes, puede responder cuestionarios breves simples si lo autorizas, y mantiene tu bandeja ordenada archivando acuses y alertas procesadas en la carpeta o etiqueta `trabajo` (sin borrar nada).

## Estructura

```
SKILL.md                            instrucciones y flujo completo de Lore
references/                         guías detalladas (pauta y lore_db, portales/ATS e higiene de pestañas, correo multi-proveedor)
scripts/scraper.py                  scraper batch + rescate paralelo de los 7 portales (incl. BNE bne.gob.cl) + sitios.json
scripts/regiones.py                 las 16 regiones de Chile y sus comunas
scripts/buscar.py                   corre todas las búsquedas de busquedas.txt (--batch o --secuencial)
scripts/lore_db.py                  base atómica: heredar, pendientes, aplicar, reporte, postular, cerrar, agregar
scripts/cv_ats.py                   revisa el CV contra normas ATS y lo arma en .docx
scripts/config.py                   rutas (carpeta de datos)
templates/                          perfil, CV ATS, ajustes, búsquedas, sitios, postulaciones y respuestas
tests/                              pruebas unitarias
```

Pruebas: `python -m pytest tests -q`.

## Preguntas frecuentes

**¿Qué es un CV ATS y por qué lo necesito?**
La mayoría de los portales de empleo en Chile filtran los CV con un ATS, un sistema que los lee como texto antes de que los vea una persona. Si no tienes CV o el tuyo tiene tablas, columnas o íconos, Lore genera o reescribe uno cumpliendo siempre las reglas ATS.

**¿Sirve si no tengo experiencia o no tengo CV?**
Sí. Lore te hace una entrevista amable paso a paso y arma tu primer CV ATS con tus estudios, práctica, voluntariados, emprendimientos o trabajos por temporada, siempre con honestidad.

**¿Sirve fuera de Santiago?**
Sí: busca en cualquiera de las 16 regiones de Chile, en todo el país o solo trabajos remotos.

**¿Lore postula por mí?**
Sí, **por defecto** cuando usas un entorno con navegador integrado y le das autorización (y ya iniciaste sesión en los portales), porque es mucho más rápido y efectivo. Responde siempre con 100% honestidad usando solo tu perfil verificado, nunca inventa contraseñas ni salta CAPTCHAs, y guarda todas las preguntas y respuestas enviadas para que repases antes de cada entrevista. Si prefieres postular manualmente, también puede trabajar en modo asistido redactando tus respuestas.

**¿Es gratis?**
La skill sí (licencia MIT). Necesitas una cuenta compatible con skills (Antigravity o Claude).

**¿Qué pasa con mis datos?**
Quedan en tu computador o en tu sesión, en tu carpeta de datos. Nunca se suben a este repositorio, y Lore no pide ni guarda contraseñas.

## English

**Lore te busca pega** ("Lore finds you a job") is an open-source Agent Skill for job seekers in Chile (Antigravity, Claude Code, and claude.ai). It warmly guides users from scratch, generates or rewrites an ATS-compliant résumé, works with any accessible email provider (Gmail, Outlook, Yahoo, or webmail) for alerts, recruiter replies, short questionnaires, and safe `trabajo` inbox cleanup, prompts users to sign in to Chilean job boards to refresh their CV, runs a 6-step daily workflow scraping Laborum, CompuTrabajo, LinkedIn, Trabajando.cl, Chiletrabajos, Indeed, and BNE (with integrated-browser fallback on HTTP 403), scores offers 0–100 with strict honesty (mandatory salary floor, contract exclusions, and degree distinction), applies automatically in-browser by default with user consent (never inventing passwords/RUT/DOB or bypassing CAPTCHAs), and logs verbatim Q&As in `respuestas_postulaciones.md`.

## Contribuir

¿Un portal cambió su HTML, falta una comuna o quieres sumar un sitio que sirva a todos? Abre un issue o un pull request. Antes de enviarlo, corre `python -m pytest tests -q`, y nunca incluyas datos personales (perfiles, CVs, respuestas ni bases reales).

## Licencia

MIT. Úsala, cópiala y adáptala libremente.

## Límites conocidos

- Solo Chile.
- Fuera de la Región Metropolitana, algunos portales no filtran por región en la búsqueda: se busca en todo Chile y se filtra por comuna, así que llegan menos ofertas por búsqueda.
- Indeed y la **Bolsa Nacional de Empleo** (`bne.gob.cl`, API JSON + navegador) bloquean las conexiones desde la nube; desde el PC requieren acceso residencial/navegador y, si aparece Turnstile/CAPTCHA o ClaveÚnica, la intervención directa de la persona.
- Los portales cambian su HTML de vez en cuando; si el scraper falla con HTTP 403, Lore respalda la lectura usando el navegador integrado.
