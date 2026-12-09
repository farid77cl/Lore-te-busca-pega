# Pauta de calificación (100 puntos) y `lore_db.py`

Antes de calificar cualquier oferta, lee `perfil.md` **entero** (incluidas sus exclusiones, condiciones y piso salarial mínimo).

## Criterios de puntaje (0 a 100)

| Criterio | Puntos | Cómo se evalúa |
|---|---|---|
| **Habilidades** | 40 | Proporción de lo que pide la oferta que tiene **evidencia en un trabajo real** del perfil (respetando módulos y versiones exactas). Lo que solo aparece en un curso, o no está en el perfil, vale 0. |
| **Nivel** | 25 | Calce del nivel del cargo con la trayectoria. Se castiga en ambas direcciones: muy por encima (descarte seguro) o muy por debajo (sobrecalificación, sueldo bajo). Si la oferta esconde el nivel, máximo 10. |
| **Sector** | 20 | El mismo cargo en otra industria no es igual. Calce con los rubros reales del perfil. |
| **Lo práctico** | 15 | Ubicación (región y comuna), modalidad, **sueldo contra el piso y pretensión del perfil**, disponibilidad horaria/turnos y si exige vehículo propio (distinguiendo auto vs. moto). Si el aviso esconde el sueldo, este ítem va bajo. |

## Reglas estrictas de calificación

- **Solo evidencia real:** lo que no tiene evidencia laboral o académica explícita en `perfil.md` no suma puntos.
- **Lo ambiguo no favorece:** si el aviso oculta sueldo o nivel, califica conservadoramente; nunca supongas a favor.
- **Títulos y requisitos (excluyente vs. no excluyente):**
  - `pendientes` entrega `requisito_titulo`, pero siempre léelo en el texto íntegro del aviso.
  - **Título excluyente (`excluyente`, deja la oferta bajo 60):** cuando exige título técnico o profesional taxativamente (*«Requisito excluyente: título de…»*, *«Indispensable estar titulado»*, *«Se necesita Contador Auditor»*) y el perfil no lo tiene, queda **bajo 60** indicando en `porque` el título exigido. Un diplomado o una carrera incompleta **no** reemplazan un título técnico ni profesional.
  - **Pide título pero no excluyente (`no_excluyente`, puede superar 60):** cuando dice *«Formación técnica o profesional o carrera afín»*, *«Deseable título…»* o *«Perfil deseado»* sin marcarlo excluyente (incluyendo frases explícitas como *«título profesional no excluyente»*) y la experiencia real calza, **no se hunde bajo 60**: se descuentan 2 a 5 puntos en **Nivel** y se advierte en `porque`.
- **Piso salarial no negociable (`bajo_piso`):** si el aviso publica un sueldo líquido (o bruto equivalente) menor al piso líquido mínimo de `perfil.md`, queda **bajo 60** y bloqueada para postular, aunque diga «conversable».
- **Exclusiones contractuales y operativas:** si el perfil excluye reemplazos (vacaciones, licencias, pre/post natal), plazos fijos cortos, turnos rotativos o fines de semana/festivos y el aviso los exige, queda **bajo 60** explicando el motivo en `porque`.
- **Regla del aviso completo y respaldo web:** toda oferta con **60 puntos o más** debe guardar el texto íntegro en `aviso_texto`. Si `scraper.py --url` falla (HTTP 403/429 o extracto incompleto `sin_texto_completo`), **no se descarta por falta de texto**: cuando hay navegador integrado, Lore abre el aviso real para leer descripción, requisitos y sueldo antes de calificar (y cierra la pestaña enseguida). Solo si es inaccesible (Cloudflare/Turnstile o sin navegador), queda bajo 60 como «aviso no verificado».
- **Gemelas y duplicados entre consultoras:**
  - Mismo título y misma empresa normalizados (incluidos títulos truncados con `…` de al menos 20 caracteres normalizados cuando la empresa no es genérica ni «Empresa Confidencial») comparten nota, `aviso_texto`, `requisito_titulo`, `reportada`, `applied` y `cerrada`.
  - En el reporte, si dos consultoras distintas publican exactamente la misma vacante (misma comuna, horario y funciones), descarta la repetida para no mostrar avisos duplicados.

## Qué se entrega en el reporte diario

- **Postula (75 o más):** máximo 5 (salvo que la persona pida todas las `75+`), ordenadas priorizando las ofertas nuevas del día y luego mayor puntaje, mostrando nota, parciales (`H`, `N`, `S`, `P`), `porque` en una línea, link y portal.
- **De respaldo (60 a 74):** hasta 3 con `--respaldo`, sin decir «postula».
- **Sección por título (`--titulo` opcional):** hasta 3 desde 50 puntos que coincidan con el término pedido, sin decir «postula». Se usa solo cuando la persona pide monitorear un cargo puntual.
- Si no hay `75+`, se informa claramente y **no se rellena** con ofertas menores.
- Nunca se repite una oferta (ni sus gemelas) ya marcada como `reportada`, `applied` o `cerrada`.
- Las alertas `⚠` (aviso antiguo o días sin aparecer en el portal) se muestran tal cual.

## Referencia de `lore_db.py`

Todos los subcomandos aceptan `--db <ruta>` antes o después del subcomando (si se omite, usa `$LORE_DATA/jobs_db.json` o `lore_data/jobs_db.json`).

```bash
python $SKILL_DIR/scripts/lore_db.py heredar
python $SKILL_DIR/scripts/lore_db.py pendientes --out p.json [--lotes N]
python $SKILL_DIR/scripts/lore_db.py aplicar r1.json r2.json [--fecha AAAA-MM-DD]
python $SKILL_DIR/scripts/lore_db.py reporte [--fecha AAAA-MM-DD] [--respaldo] [--titulo "cargo"] [--marcar]
python $SKILL_DIR/scripts/lore_db.py postular "<link>" [--nota "observación"]
python $SKILL_DIR/scripts/lore_db.py cerrar "<link>" --evidencia "texto literal del cierre"
python $SKILL_DIR/scripts/lore_db.py agregar oferta.json [--origen correo]
```

Formato de entrada para `aplicar`:

```json
[
  {
    "links": ["https://..."],
    "score": 82,
    "score_detalle": {
      "habilidades": 34,
      "nivel": 20,
      "sector": 16,
      "practico": 12,
      "porque": "una línea honesta con el calce y las brechas"
    },
    "aviso_texto": "texto completo del aviso verificado (obligatorio si score >= 60)"
  }
]
```

Para traer una oferta puntual desde una alerta o enlace suelto:

```bash
python $SKILL_DIR/scripts/scraper.py --url "<link>"
```
