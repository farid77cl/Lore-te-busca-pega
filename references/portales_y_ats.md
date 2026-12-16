# Portales chilenos, `sitios.json`, ATS externos e higiene del navegador

## Nube vs. PC (7 portales incluidos)

Antes de asumir si un sitio responde desde tu entorno, compruébalo (ej. `curl -s -o /dev/null -w "%{http_code}" https://bne.gob.cl`).

| Portal | Desde la nube | Desde el PC de la persona | Notas clave |
|---|---|---|---|
| **Laborum, LinkedIn, Trabajando.cl, CompuTrabajo, Chiletrabajos** | ✅ búsqueda; ⚠ ficha suelta a veces 403 | ✅ búsqueda + respaldo en navegador | Si una ficha devuelve HTTP 403 o `sin_texto_completo`, leer en navegador antes de calificar |
| **Indeed** (`cl.indeed.com`) | ❌ (Cloudflare) | ⚠ usable en navegador si no pide Turnstile | Nunca intentar evadir Cloudflare/Turnstile |
| **Bolsa Nacional de Empleo** (`bne.gob.cl`, Ministerio del Trabajo) | ❌ (403 Azure en nube) | ✅ API JSON (`scrape_bne` en `scraper.py`) + búsqueda web | Entra en `buscar.py` y se complementa con búsqueda web en `bne.cl` (además de servir de respaldo si falla el API); postular puede requerir **ClaveÚnica** manual |

- **Búsqueda y rescate rápido antes del navegador (fallback del scraper):** `buscar.py` corre por defecto en modo `--batch` (un único Chromium reutilizable en `scraper.py --batch`, o `--secuencial` opcional). La búsqueda web directa en navegador recorre **Indeed** y **BNE**, y actúa como **fallback del scraper** cuando algún portal falla, es bloqueado (HTTP 403/429) o devuelve 0 resultados en `buscar.py`. Para avisos con `sin_texto_completo`, corre primero `python $SKILL_DIR/scripts/scraper.py --urls-file pendientes.json --out fetched.json` (HTTP paralelo + un único Chromium) y abre en el navegador integrado **únicamente** las pocas ofertas viables que sigan bloqueadas.
- **Fondo de Cesantía Solidario:** si la persona está cesante, recuérdale una vez que inscribirse en `bne.gob.cl` es requisito para cobrar el beneficio.
- **Anti-bot / CAPTCHA / Turnstile / ClaveÚnica:** Lore **nunca** intenta resolver, esperar a escondidas, saltar ni evadir un CAPTCHA, reCAPTCHA, Cloudflare Turnstile ni ClaveÚnica. Si aparece uno, avisa exactamente en qué pestaña está para que la persona lo complete directamente o deja ese portal fuera de la corrida.

## Agregar sitios extra (`sitios.json`)

Cualquier bolsa pública sin login obligatorio (municipalidad, universidad, rubro) se puede sumar a `sitios.json` en la carpeta de datos (plantilla: `templates/sitios.json`). Un sitio que exige iniciar sesión para ver ofertas no va en `sitios.json`: la persona se loguea y Lore lo recorre en el navegador.

| Campo | Para qué |
|---|---|
| `nombre` | Nombre del portal en logs y reportes |
| `url` | URL de búsqueda con `{query}`, `{query_slug}`, `{page}` y `{offset}` |
| `tarjeta` | Selector CSS de cada tarjeta de oferta |
| `titulo` | Selector CSS del título dentro de la tarjeta |
| `link`, `empresa`, `ubicacion`, `fecha`, `descripcion` | Selectores opcionales dentro de la tarjeta |
| `base` | Dominio para prefijar rutas relativas (`/oferta/123`) |
| `filtra_region_en_url` | `true` si la URL ya filtra la región de la persona |
| `activo` | `false` para pausar sin borrar |
| `por_pagina`, `espera_ms` | Opcionales (`espera_ms`: 3000 por defecto) |

## Portales y ATS externos frecuentes en Chile

Además de los portales principales, muchas empresas redirigen a su ATS:

- **SuccessFactors** (`successfactors.com` / `.eu`), **Teamtailor** (`teamtailor.com`), **HiringRoom** (`hiringroom.com`), **AIRA** (`airavirtual.com`), **Genoma**, **Buk** (`buk.cl`), **Emeral**, **Talana** (`talana.com`), **Rankmi** (`rankmi.com`), **Workday** (`myworkday.com`), **Greenhouse** (`greenhouse.io`) y **Lever** (`lever.co`).

Reglas al operar formularios y postulaciones en el navegador:

1. **Verificación previa en vivo:** antes de completar un formulario, confirma en la página abierta que el **sueldo publicado** cumple el piso líquido no negociable y que la modalidad/contrato/turnos no contravienen las exclusiones de `perfil.md`. Si incumple, aborta y marca la oferta con `lore_db.py cerrar` o `aplicar` (<60).
2. **Honestidad estricta en todos los campos:** usa únicamente `perfil.md` y el CV ATS verificado:
   - Nivel educacional exacto en dropdowns (no marcar título profesional o técnico si es carrera incompleta o diplomado).
   - Declaración real de Ley 21.015 (discapacidad), disponibilidad para turnos/fines de semana, vehículo (auto vs. moto) y último sueldo líquido / renta actual solo si el formulario lo pide y el perfil lo confirma.
   - Si no tiene una herramienta o módulo pedido, declararlo con honestidad y resaltar experiencia transferible real.
   - **Cartas de presentación y campos libres (honestidad sin auto-sabotaje):** destacar experiencia real verificada, logros, certificaciones y herramientas pertinentes al aviso, **sin agregar auto-descalificaciones no solicitadas** (ej. remarcar falta de título o estudios incompletos antiguos si el campo no lo pregunta). Cuando una pregunta filtro o desplegable sí consulta nivel educacional o título, responder con 100% honestidad.
3. **Subida secuencial de CV:** si varias postulaciones requieren adjuntar `CV_<Nombre>.docx` o `.pdf` (exportado desde el `.docx` con texto seleccionable), procésalas de a una para que una carga no limpie la carpeta temporal de subida de otra.
4. **Candados inquebrantables:** **nunca** inventar contraseñas, **nunca** inventar RUT ni fecha de nacimiento si la persona no los confirmó ni los ingresó, y **nunca** resolver CAPTCHAs o ClaveÚnica.

## Higiene de pestañas del navegador (regla obligatoria)

Para no saturar el navegador ni confundir sesiones:

- **Cierra cada pestaña inmediatamente** después de:
  1. Leer y extraer una oferta bloqueada (`HTTP 403` / `sin_texto_completo`).
  2. Abortar una oferta que no cumple piso salarial, turnos o tipo de contrato.
  3. Confirmar en pantalla el mensaje literal de postulación enviada (después de guardar en `postulaciones.md`, `lore_db.py postular` y `respuestas_postulaciones.md`).
- **Deja abiertas ÚNICAMENTE** las pestañas que están esperando acción humana directa (iniciar sesión, ingresar contraseña, escribir RUT o fecha de nacimiento en un registro externo, resolver un CAPTCHA/Turnstile/ClaveÚnica o rendir una prueba cronometrada/video).
