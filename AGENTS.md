# AGENTS.md

Instrucciones para agentes que trabajan en este repo.

## Organización de archivos

Estándar común a todos los repos de la cuenta (19/12/2026). Se aplica a todo archivo nuevo y a cada archivo viejo en el momento en que se toca. Los archivos que no se tocan no se cambian en bloque.

**1. Todo documento nace con un destino.** Hay cuatro:

| Destino | Qué es | Dónde vive | Cuándo muere |
|---|---|---|---|
| Permanente | guía, contrato, referencia | su carpeta | nunca; se edita, no se duplica |
| De trabajo | plan, borrador, brief | junto al proyecto | al cerrarse pasa al archivo (`archivo/` o equivalente) |
| Evidencia | auditoría o diagnóstico fechado | carpeta de evidencia, nunca la raíz | nunca se borra |
| Efímero | salida de un script, volcado, lista temporal | **no se commitea** | al terminar la corrida |

Si no sabes cuándo muere un documento, es efímero. Si un dato ya tiene un archivo dueño, se edita ese archivo y no se crea otro.

**2. La raíz es la portada.** En la raíz solo van el README, las instrucciones para agentes (`AGENTS.md` / `CLAUDE.md`) y la configuración que la herramienta exige ahí. No se crea una carpeta de primer nivel nueva sin necesidad clara.

**3. Git ya es el respaldo.** Están prohibidos `*.bak`, `*.BKP`, `_backup`, `_copia` y las salidas regenerables trackeadas: van al `.gitignore`. Una salida generada solo viaja en git si alguien externo la lee (una app, una web).

**4. Nombres** (Jenny Bryan, *naming things*): minúsculas, ASCII, sin espacios ni tildes, separados por `_` o `-`. Un documento fechado lleva la fecha ISO **adelante**: `2026-12-19_tema.md`. Los números van con ceros (`01`, `02`).

**5. Tipo de documento** (Diátaxis): todo documento permanente declara bajo su título `> **Tipo:**` y uno de estos valores: Tutorial, Guía práctica, Referencia o Explicación. Un documento que mezcla dos tipos se parte en dos.

**6. Un documento que se declara obsoleto nombra a su sucesor.** Si no tiene sucesor, se borra o se archiva.

**Excepciones:** los nombres que son contrato de código no se tocan, aunque contradigan el punto 4. Eso incluye paquetes, clases, rutas que lee una app o un script, archivos que la herramienta exige y lo que escriben las máquinas (respaldos automáticos). Ahí manda el código.

Fuentes: [Johnny.Decimal](https://johnnydecimal.com/documentation/areas-and-categories) · [PARA](https://every.to/praxis/para-an-introduction-827085) · [Diátaxis](https://diataxis.fr/) · [Jenny Bryan](https://github.com/jennybc/how-to-name-files) · [Wilson et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5480810)
