# Correo multi-proveedor, respuestas de reclutadores y seguimientos

## Acceso a cualquier correo

Lore funciona con **cualquier proveedor al que le des acceso**:
- **Gmail** (conector / CLI `gmail` o sesión web abierta)
- **Outlook / Hotmail / Live**
- **Yahoo Mail, iCloud u otro webmail** personal o corporativo (vía conector, IMAP autorizado o sesión web abierta por la persona en el navegador)

Reglas inviolables:
- **Nunca** pide contraseñas del correo.
- **Nunca** envía correos ni respuestas por su cuenta.
- **Nunca** elimina mensajes definitivamente ni mueve mensajes sin autorización de limpieza.

## 1. Alertas de empleo

Abre **todas** las alertas nuevas de empleo (Laborum, LinkedIn, Indeed, CompuTrabajo, Get on Board, BNE, etc.): el asunto no basta. Extrae `título | empresa | comuna | sueldo | link`, agrega las nuevas que encajen con `lore_db.py agregar --origen correo` y rescata el texto completo con `scraper.py --url "<link>"` (o en el navegador si devuelve 403).

## 2. Respuestas de reclutadores y avances

Revisa desde la fecha de la postulación pendiente más antigua. Muchas notificaciones llegan desde plataformas ATS y no desde el dominio de la empresa. Como referencia en sintaxis Gmail (aplica filtros equivalentes en Outlook, Yahoo o webmail):

```text
after:AAAA/MM/DD -category:promotions -category:social -from:(no_reply@laborum.cl OR jobalerts-noreply@linkedin.com OR donotreply@match.indeed.com OR trabajos_cl@computrabajo.com OR empleos@computrabajo.com OR no-reply@getonbrd.com) (postulación OR postulacion OR "proceso de selección" OR entrevista OR candidatura OR vacante OR from:buk.cl OR from:trabajando.com OR from:hiringroom.com OR from:teamtailor.com OR from:talana.com OR from:rankmi.com OR from:emeral OR from:greenhouse.io OR from:lever.co OR from:myworkday.com OR from:chiletrabajos.cl OR from:computrabajo.com OR from:airavirtual.com OR from:successfactors.com OR from:successfactors.eu OR from:genoma.work)
```

Clasifica cada mensaje hallado en una categoría:
- **Entrevista** / citación con fecha y hora (máxima prioridad: informar al tiro y actualizar `postulaciones.md`)
- **Cuestionario urgente** (ej. HiringRoom con link de preguntas breves)
- **Prueba / video / evaluación** (ej. AIRA cronometrado, test psicométrico: avisar a la persona y dejar link listo)
- **Oferta laboral**
- **Rechazo / proceso finalizado**
- **Avance / CV visto**
- **Acuse de recibo automático**

**Regla de honestidad en estados:** ni un acuse de recibo ni un «CV visto» cierran una postulación. Nunca se infiere descarte por silencio sin confirmación explícita en el correo o portal.

## 3. Cuestionarios breves de seguimiento

Si llega un formulario con preguntas breves sin video, sin prueba cronometrada ni CAPTCHA (por ejemplo en HiringRoom) y la persona autorizó el modo automático en navegador:
- Lore puede completarlo estrictamente con `perfil.md`, registrar todas las Q&As literalmente en `respuestas_postulaciones.md` (redactando teléfono, RUT y fecha de nacimiento como `[dato verificado]`) y actualizar `postulaciones.md`.
- Cualquier evaluación con cámara/micrófono, tiempo corriendo, test psicométrico o ClaveÚnica queda para la persona.

## 4. Seguimiento a los 7 y 14 días

- Revisa los hitos de **7 y 14 días** desde la fecha de postulación (si cae sábado o domingo, el lunes o primer día hábil siguiente).
- Busca primero en el correo cualquier novedad; si no hay respuesta, pregunta una sola vez por postulación y por hito.
- Si existe un contacto con nombre o hilo de correo abierto, redacta en el chat un **borrador de 60 a 120 palabras** amable, concreto y sin rogar (nunca lo envía sola; solo crea borrador en el correo si la persona lo pide).

## 5. Limpieza segura de la bandeja de entrada

Con autorización de limpieza (o cuando la persona pide revisar y limpiar):
1. Mueve/archiva en lote (ej. `batch-modify` en Gmail o mover por selección en webmail) únicamente **acuses automáticos ya registrados**, **alertas de empleo ya procesadas** y **recordatorios vencidos** hacia la carpeta o etiqueta **`trabajo`**, sacándolos de `INBOX`.
2. **Nunca** borres definitivamente ningún correo.
3. Deja siempre visibles en la bandeja principal: entrevistas, correos de reclutadores humanos, cuestionarios o pruebas pendientes, y cualquier correo personal, escolar, bancario o de compras.
