"""Herramienta de Lore sobre jobs_db.json.

Hace siempre igual las tareas que antes se hacían con scripts sueltos:
heredar notas entre gemelas, sacar las pendientes de calificar, aplicar las
notas, armar el reporte diario y marcar ofertas cerradas.

Decisiones importantes:
  * Una oferta se identifica por su `link` (la misma llave del scraper). Las
    gemelas son las que comparten título y empresa normalizados.
  * Se escribe con CRLF e indentación de 4, como está versionado el archivo,
    y de forma atómica (primero .tmp, luego reemplazo).
  * Una nota de 60 o más sin `aviso_texto` se rechaza: es la regla del aviso.
  * Una oferta se marca `cerrada` solo con evidencia escrita. Un aviso que no
    se pudo abrir o que el scraper dejó de ver no está cerrado: se avisa,
    nada más.

Usage / Uso (la base vive en la carpeta de datos: ver config.py):
    python lore_db.py heredar
    python lore_db.py pendientes --out pendientes.json [--lotes 4]
    python lore_db.py aplicar resultados.json [--fecha AAAA-MM-DD]
    python lore_db.py reporte [--fecha AAAA-MM-DD] [--respaldo] [--marcar]
    python lore_db.py cerrar <link> --evidencia "texto"
    python lore_db.py postular <link> [--nota "texto"]
    python lore_db.py agregar oferta.json [--origen correo]
"""

import argparse
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

DB = config.JOBS_DB
CAMPOS_NOTA = ("score", "score_detalle", "score_fecha", "aviso_texto")
DIAS_AVISO_VIEJO = 30
DIAS_SIN_VER = 14
DIAS_PENDIENTE_ALTA = 14
_EMPRESAS_GENERICAS = {"", "empresa confidencial", "confidencial", "privado", "importante empresa"}

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def llave(job):
    """Llave de gemelas: título y empresa normalizados."""
    return (normalizar(job.get("title")), normalizar(job.get("company")))


def cargar(ruta=DB):
    if not Path(ruta).exists():
        return []
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def agregar(jobs, ofertas, hoy, origen=None):
    """Agrega ofertas nuevas (por ejemplo, las de una alerta de correo).

    Salta las que ya están por link. Devuelve cuántas agregó.
    """
    links = {j.get("link") for j in jobs}
    n = 0
    for oferta in ofertas:
        if not oferta.get("link") or oferta["link"] in links:
            continue
        nueva = dict(oferta)
        nueva.setdefault("status", "Alerta del correo" if origen == "correo" else "")
        nueva.setdefault("first_seen", hoy)
        nueva["last_seen"] = hoy
        nueva.setdefault("applied", False)
        if origen:
            nueva["origen"] = origen
        jobs.append(nueva)
        links.add(nueva["link"])
        n += 1
    return n


def guardar(jobs, ruta=DB):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(jobs, ensure_ascii=False, indent=4).replace("\r\n", "\n")
    tmp = Path(ruta).with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(texto)
    tmp.replace(ruta)


def _fecha(texto):
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def edad_aviso(job):
    """Días desde la publicación, leídos del campo `status` del portal.

    El texto es relativo al día en que el scraper vio la oferta (`last_seen`).
    Devuelve None si no se puede leer: nunca se adivina.
    """
    texto = normalizar(job.get("status"))
    visto = _fecha(job.get("last_seen")) or _fecha(job.get("first_seen"))
    if not texto or not visto:
        return None
    m = re.search(r"(\d{1,2}) de (\w+)(?: de (\d{4}))?", texto)
    if m and m.group(2) in MESES:
        anio = int(m.group(3)) if m.group(3) else visto.year
        try:
            publicada = date(anio, MESES[m.group(2)], int(m.group(1)))
        except ValueError:
            return None
        if publicada > visto:  # «30 de diciembre» leído en enero
            publicada = publicada.replace(year=anio - 1)
        return (visto - publicada).days
    if "mas de 30 dias" in texto:
        return 31
    if "mas de 15 dias" in texto:
        return 16
    if re.search(r"\b(hoy|horas?|hours?|minutos?|minutes?)\b", texto):
        return 0
    if re.search(r"\b(ayer)\b", texto):
        return 1
    m = re.search(r"(\d+)\s*(dias?|days?|semanas?|weeks?|mes(?:es)?|months?|anos?|years?)", texto)
    if not m:
        return None
    n, unidad = int(m.group(1)), m.group(2)
    if unidad.startswith(("semana", "week")):
        return n * 7
    if unidad.startswith(("mes", "month")):
        return n * 30
    if unidad.startswith(("ano", "year")):
        return n * 365
    return n


def _es_titulo_truncado(titulo):
    return (titulo or "").strip().endswith(("...", "…"))


def _prefijo_truncado(titulo):
    bruto = (titulo or "").strip()
    if not _es_titulo_truncado(bruto):
        return ""
    return normalizar(bruto.rstrip(".…").strip())


def _grupos_gemelas(jobs):
    """Agrupa índices de ofertas equivalentes por llave exacta y títulos truncados."""
    llaves = [llave(j) for j in jobs]
    llaves_unicas = list(dict.fromkeys(llaves))
    canon = {k: k for k in llaves_unicas}

    # Fusiona títulos truncados (>= 20 chars normalizados) con la oferta completa
    # cuando comparten la misma empresa no genérica.
    completas = [
        k for k in llaves_unicas
        if k[1] not in _EMPRESAS_GENERICAS
    ]
    for idx, j in enumerate(jobs):
        pref = _prefijo_truncado(j.get("title"))
        emp = llaves[idx][1]
        if len(pref) < 20 or emp in _EMPRESAS_GENERICAS:
            continue
        for k_full in completas:
            if k_full[1] == emp and len(k_full[0]) > len(pref) and k_full[0].startswith(pref):
                canon[llaves[idx]] = canon[k_full]
                break

    # Resuelve cadenas cortas de fusión.
    for k in list(canon):
        seen = set()
        cur = k
        while canon[cur] != cur and cur not in seen:
            seen.add(cur)
            cur = canon[cur]
        canon[k] = cur

    grupos = {}
    for idx, k in enumerate(llaves):
        grupos.setdefault(canon[k], []).append(jobs[idx])
    return list(grupos.values())


def heredar(jobs):
    """Las gemelas propagan nota, `reportada`, `applied`, `cerrada` y `requisito_titulo`."""
    heredadas = 0
    for grupo in _grupos_gemelas(jobs):
        origen = next(
            (m for m in grupo if m.get("score") is not None and m.get("aviso_texto")),
            next((m for m in grupo if m.get("score") is not None), None),
        )
        es_applied = any(bool(m.get("applied")) for m in grupo)
        cierre = next((m["cerrada"] for m in grupo if m.get("cerrada")), None)
        rep = next((m["reportada"] for m in grupo if m.get("reportada")), None)

        for job in grupo:
            cambiado = False
            if origen is not None and job.get("score") is None:
                for campo in CAMPOS_NOTA + ("requisito_titulo",):
                    if campo in origen:
                        job[campo] = origen[campo]
                cambiado = True
            elif origen is not None and "requisito_titulo" in origen and "requisito_titulo" not in job:
                job["requisito_titulo"] = origen["requisito_titulo"]
                cambiado = True
            if rep and not job.get("reportada"):
                job["reportada"] = rep
                cambiado = True
            if es_applied and not job.get("applied"):
                job["applied"] = True
                cambiado = True
            if cierre and not job.get("cerrada"):
                job["cerrada"] = cierre
                cambiado = True
            if cambiado:
                heredadas += 1
    return heredadas


_PATRON_TITULO_EXCLUYENTE = re.compile(
    r"("
    r"se\s+necesita\s+(?:contador(?:a)?|ingenier[oa]|t[eé]cnico\s+en\s+contabilidad)"
    r"|(?:t[ií]tulo|titulad[oa]|contador(?:a)?|ingenier[oa]|formaci[oó]n\s+(?:t[eé]cnica|profesional|acad[eé]mica))[^.\n]{0,80}(?<!\bno )(?<!\bno es )\b(?:excluyente|indispensable)\b"
    r"|(?<!\bno )(?<!\bno es )\b(?:excluyente|indispensable)\b[^.\n]{0,80}(?:t[ií]tulo|titulad[oa]|contador(?:a)?|ingenier[oa]|formaci[oó]n\s+(?:t[eé]cnica|profesional))"
    r")",
    re.I,
)

_PATRON_TITULO_MENCIONADO = re.compile(
    r"("
    r"t[ií]tulo\s+(?:t[eé]cnico|profesional|universitario|en\s+\w+)"
    r"|formaci[oó]n\s+(?:t[eé]cnica|profesional|acad[eé]mica|universitaria|en\s+contabilidad|en\s+administraci[oó]n)"
    r"|carrera(?:s)?\s+af[ií]n(?:es)?"
    r"|contador(?:a)?\s+(?:auditor(?:a)?|general)"
    r"|t[eé]cnico\s+(?:en\s+contabilidad|en\s+administraci[oó]n|de\s+nivel\s+superior)"
    r"|ingenier[ií]a\s+(?:comercial|civil|en\s+administraci[oó]n|en\s+ejecuci[oó]n)"
    r")",
    re.I,
)


def analizar_titulo(texto):
    """Clasifica cómo el aviso pide título: 'excluyente', 'no_excluyente', 'sin_texto_completo' o 'sin_requisito'."""
    limpio = " ".join((texto or "").split())
    if not limpio:
        return {"tipo": "sin_texto_completo", "extracto": ""}
    m_exc = _PATRON_TITULO_EXCLUYENTE.search(limpio)
    if m_exc:
        ini = max(0, m_exc.start() - 20)
        fin = min(len(limpio), m_exc.end() + 60)
        return {"tipo": "excluyente", "extracto": limpio[ini:fin].strip()}
    bajo = limpio.lower()
    if (
        "ver detalles en linkedin" in bajo
        or "ver descripcion completa en computrabajo" in bajo
        or "ver descripción completa en computrabajo" in bajo
        or (len(limpio) < 180 and limpio.endswith(("…", "...")))
    ):
        return {"tipo": "sin_texto_completo", "extracto": limpio}
    m_men = _PATRON_TITULO_MENCIONADO.search(limpio)
    if m_men:
        ini = max(0, m_men.start() - 20)
        fin = min(len(limpio), m_men.end() + 60)
        return {"tipo": "no_excluyente", "extracto": limpio[ini:fin].strip()}
    return {"tipo": "sin_requisito", "extracto": ""}


def pendientes(jobs):
    """Ofertas sin nota, una por grupo de gemelas, con los links del grupo."""
    grupos = {}
    for job in jobs:
        if job.get("score") is None:
            grupos.setdefault(llave(job), []).append(job)
    salida = []
    for grupo in grupos.values():
        job = grupo[0]
        desc = job.get("description") or ""
        salida.append({
            "links": [j["link"] for j in grupo],
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location"),
            "source": job.get("source"),
            "link": job.get("link"),
            "description": desc[:4000],
            "requisito_titulo": analizar_titulo(desc),
        })
    return salida


def aplicar(jobs, resultados, fecha):
    """Escribe las notas. Cada resultado trae `links` y la nota; sus gemelas la heredan."""
    por_link = {j["link"]: j for j in jobs}
    errores, escritas = [], 0
    for r in resultados:
        score = int(r.get("score", 0))
        aviso = (r.get("aviso_texto") or "").strip()
        if score >= 60 and not aviso:
            errores.append(f"{r.get('links')}: nota {r['score']} sin aviso_texto")
            continue
        det = r.get("score_detalle")
        if isinstance(det, str):
            det = {"porque": det.strip()}
        elif det is None:
            det = {}
        for link in r.get("links", []):
            job = por_link.get(link)
            if job is None:
                errores.append(f"{link}: no está en la base")
                continue
            job["score"] = score
            job["score_detalle"] = det
            job["score_fecha"] = r.get("score_fecha", fecha)
            if r.get("title"):
                job["title"] = r["title"]
            if aviso:
                job["aviso_texto"] = aviso
                job["requisito_titulo"] = analizar_titulo(aviso)
            escritas += 1
    return escritas, errores


def _alertas(job, hoy):
    alertas = []
    edad = edad_aviso(job)
    if edad is not None and edad > DIAS_AVISO_VIEJO:
        alertas.append(f"aviso de hace {edad} días")
    visto = _fecha(job.get("last_seen"))
    if visto and (hoy - visto).days > DIAS_SIN_VER:
        alertas.append(f"el portal no la muestra desde el {visto.isoformat()}")
    return alertas


def reporte(jobs, hoy, respaldo=False):
    """Ofertas para el reporte: hasta 5 de 75 o más; con `respaldo`, además hasta
    3 de 60 a 74 (sección fija desde el 29/10/2026, haya o no de 75 o más).
    Prioriza ofertas nuevas del día. Nunca repite, nunca muestra cerradas ni postuladas.
    """
    vistas, candidatas = set(), []
    ya_mostradas = {llave(j) for j in jobs if j.get("reportada") or j.get("applied")}
    cerradas = {llave(j) for j in jobs if j.get("cerrada")}
    hoy_iso = hoy.isoformat()
    ordenadas = sorted(
        jobs,
        key=lambda j: (j.get("first_seen") == hoy_iso, j.get("score") or 0, j.get("first_seen", "")),
        reverse=True,
    )
    for job in ordenadas:
        k = llave(job)
        if k in vistas or k in ya_mostradas or k in cerradas or job.get("cerrada"):
            continue
        vistas.add(k)
        if (job.get("score") or 0) >= 60:
            candidatas.append(job)
    altas = [j for j in candidatas if j["score"] >= 75][:5]
    medias = [j for j in candidatas if j["score"] < 75][:3] if respaldo else []
    if not medias:
        return altas, "75+"
    if not altas:
        return medias, "60-74"
    return altas + medias, "75+ y 60-74"


def pendientes_sin_postular(jobs, hoy, minimo=75, dias=DIAS_PENDIENTE_ALTA, excluir_llaves=None):
    """Ofertas >= `minimo` abiertas y sin postular (incluye ya reportadas) dentro de `dias`."""
    postuladas = {llave(j) for j in jobs if j.get("applied")}
    cerradas = {llave(j) for j in jobs if j.get("cerrada")}
    excluir = set(excluir_llaves or ())
    vistas, salida = set(), []
    ordenadas = sorted(
        jobs,
        key=lambda j: (
            j.get("score") or 0,
            j.get("last_seen") or j.get("first_seen") or "",
            j.get("first_seen") or "",
        ),
        reverse=True,
    )
    for job in ordenadas:
        k = llave(job)
        if (
            k in vistas
            or k in postuladas
            or k in cerradas
            or k in excluir
            or job.get("applied")
            or job.get("cerrada")
            or (job.get("score") or 0) < minimo
        ):
            continue
        if dias is not None:
            f = _fecha(job.get("last_seen") or job.get("first_seen"))
            if f is None or (hoy - f).days > dias:
                continue
        vistas.add(k)
        salida.append(job)
    return salida


def seccion_titulo(jobs, texto, minimo=50, maximo=3):
    """Sección aparte por título (p. ej. «asistente comercial»): hasta `maximo`
    ofertas desde `minimo` puntos que no estén ya reportadas, postuladas ni cerradas.
    No reemplaza al ranking: la persona pidió verlas aunque queden bajo 60.
    """
    buscado = normalizar(texto)
    ya_mostradas = {llave(j) for j in jobs if j.get("reportada") or j.get("applied")}
    cerradas = {llave(j) for j in jobs if j.get("cerrada")}
    vistas, salida = set(), []
    for job in sorted(jobs, key=lambda j: -(j.get("score") or 0)):
        k = llave(job)
        if (buscado not in k[0] or k in vistas or k in ya_mostradas
                or k in cerradas or job.get("cerrada") or (job.get("score") or 0) < minimo):
            continue
        vistas.add(k)
        salida.append(job)
        if len(salida) == maximo:
            break
    return salida


def marcar_reportadas(jobs, elegidas, fecha):
    llaves = {llave(j) for j in elegidas}
    for job in jobs:
        if llave(job) in llaves:
            job["reportada"] = fecha


def tramos(jobs, fecha_alta):
    nuevas = [j for j in jobs if j.get("first_seen") == fecha_alta]
    cuenta = {"75+": 0, "60-74": 0, "<60": 0, "sin nota": 0}
    for j in nuevas:
        s = j.get("score")
        if s is None:
            cuenta["sin nota"] += 1
        else:
            cuenta["75+" if s >= 75 else "60-74" if s >= 60 else "<60"] += 1
    return len(nuevas), cuenta


def cerrar(jobs, link, evidencia, fecha):
    if not evidencia.strip():
        raise ValueError("cerrar necesita evidencia escrita")
    objetivo = next((j for j in jobs if j.get("link") == link), None)
    if objetivo is None:
        return False
    cierre = {"fecha": fecha, "evidencia": evidencia.strip()}
    k = llave(objetivo)
    for job in jobs:
        if job.get("link") == link or llave(job) == k:
            job["cerrada"] = dict(cierre)
    return True


def postular(jobs, link, nota="", fecha=None):
    """Marca `applied = True` en la oferta y sus gemelas; guarda nota opcional."""
    objetivo = next((j for j in jobs if j.get("link") == link), None)
    if objetivo is None:
        return 0
    k = llave(objetivo)
    marcadas = 0
    for job in jobs:
        if job.get("link") == link or llave(job) == k:
            job["applied"] = True
            marcadas += 1
    if nota and nota.strip():
        prev = (objetivo.get("notes") or "").strip()
        extra = nota.strip()
        objetivo["notes"] = f"{prev}; {extra}" if prev else extra
    return marcadas


def _fmt_detalle(d):
    if isinstance(d, dict):
        return (
            f"H:{d.get('habilidades', '?')} N:{d.get('nivel', '?')} "
            f"S:{d.get('sector', '?')} P:{d.get('practico', '?')} · {d.get('porque', '')}"
        )
    if isinstance(d, str) and d.strip():
        return d.strip()
    return "(sin detalle)"


def _cli(argv=None):
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    db_parent = argparse.ArgumentParser(add_help=False)
    db_parent.add_argument("--db", default=argparse.SUPPRESS)
    p = argparse.ArgumentParser(description="Herramienta de Lore sobre jobs_db.json")
    p.add_argument("--db", default=str(DB))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("heredar", parents=[db_parent])
    pe = sub.add_parser("pendientes", parents=[db_parent])
    pe.add_argument("--out", required=True)
    pe.add_argument("--lotes", type=int, default=1)
    ap = sub.add_parser("aplicar", parents=[db_parent])
    ap.add_argument("resultados", nargs="+")
    ap.add_argument("--fecha", default=date.today().isoformat())
    re_ = sub.add_parser("reporte", parents=[db_parent])
    re_.add_argument("--fecha", default=date.today().isoformat())
    re_.add_argument("--respaldo", action="store_true")
    re_.add_argument("--marcar", action="store_true")
    re_.add_argument("--titulo", action="append", default=[],
                     help="sección aparte para un título, p. ej. «asistente comercial» (desde 50 puntos)")
    ce = sub.add_parser("cerrar", parents=[db_parent])
    ce.add_argument("link")
    ce.add_argument("--evidencia", required=True)
    ce.add_argument("--fecha", default=date.today().isoformat())
    po = sub.add_parser("postular", parents=[db_parent])
    po.add_argument("link")
    po.add_argument("--nota", default="")
    po.add_argument("--fecha", default=date.today().isoformat())
    ag = sub.add_parser("agregar", parents=[db_parent],
                        help="agrega ofertas desde un JSON (una oferta o una lista)")
    ag.add_argument("archivo")
    ag.add_argument("--origen", default=None)
    ag.add_argument("--fecha", default=date.today().isoformat())
    a = p.parse_args(argv)

    jobs = cargar(a.db)
    if a.cmd == "heredar":
        print(f"heredadas: {heredar(jobs)}")
        guardar(jobs, a.db)
    elif a.cmd == "pendientes":
        filas = pendientes(jobs)
        if a.lotes <= 1:
            Path(a.out).write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
        else:
            base = Path(a.out)
            for i in range(a.lotes):
                ruta = base.with_name(f"{base.stem}{i}{base.suffix}")
                ruta.write_text(json.dumps(filas[i::a.lotes], ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"pendientes: {len(filas)} grupos")
    elif a.cmd == "aplicar":
        resultados = []
        for ruta in a.resultados:
            resultados += json.loads(Path(ruta).read_text(encoding="utf-8"))
        escritas, errores = aplicar(jobs, resultados, a.fecha)
        heredadas = heredar(jobs)
        guardar(jobs, a.db)
        print(f"notas escritas: {escritas} · heredadas: {heredadas} · errores: {len(errores)}")
        for e in errores:
            print(f"  ERROR {e}")
        sin_nota = sum(1 for j in jobs if j.get("score") is None)
        print(f"sin nota en la base: {sin_nota}")
        if errores:
            sys.exit(1)
    elif a.cmd == "reporte":
        hoy = date.fromisoformat(a.fecha)
        total, cuenta = tramos(jobs, a.fecha)
        print(f"nuevas hoy: {total} · {cuenta}")
        elegidas, tramo = reporte(jobs, hoy, a.respaldo)
        print(f"para mostrar ({tramo}): {len(elegidas)}")
        for j in elegidas:
            alertas = "; ".join(_alertas(j, hoy))
            print(f"- {j['score']} | {j['title']} | {j['company']} | {j.get('source')} | {j['link']}")
            print(f"    {_fmt_detalle(j.get('score_detalle'))}")
            if alertas:
                print(f"    ⚠ {alertas}")
        llaves_mostradas = {llave(j) for j in elegidas}
        for texto in a.titulo:
            extra = seccion_titulo(jobs, texto)
            extra = [j for j in extra if llave(j) not in llaves_mostradas]
            print(f"sección «{texto}» (desde 50): {len(extra)}")
            for j in extra:
                print(f"- {j['score']} | {j['title']} | {j['company']} | {j.get('source')} | {j['link']}")
                print(f"    {_fmt_detalle(j.get('score_detalle'))}")
            llaves_mostradas.update(llave(j) for j in extra)
            elegidas = elegidas + extra
        pend_altas = pendientes_sin_postular(jobs, hoy, excluir_llaves=llaves_mostradas)
        if pend_altas:
            print(f"pendientes 75+ sin postular (últimos {DIAS_PENDIENTE_ALTA} días): {len(pend_altas)}")
            for j in pend_altas:
                alertas = "; ".join(_alertas(j, hoy))
                vista = j.get("last_seen") or j.get("first_seen") or "-"
                rep = j.get("reportada") or "sin reportar"
                nota_txt = (j.get("notes") or "").strip()
                extra_txt = f" · nota: {nota_txt}" if nota_txt else ""
                print(f"- {j['score']} | {j['title']} | {j['company']} | {j.get('source')} | {j['link']}")
                print(f"    reportada: {rep} · vista: {vista}{extra_txt}")
                if alertas:
                    print(f"    ⚠ {alertas}")
        if a.marcar and elegidas:
            marcar_reportadas(jobs, elegidas, a.fecha)
            guardar(jobs, a.db)
            print("marcadas como reportadas (con sus gemelas)")
    elif a.cmd == "cerrar":
        if not cerrar(jobs, a.link, a.evidencia, a.fecha):
            print("no está en la base")
            sys.exit(1)
        guardar(jobs, a.db)
        print("cerrada")
    elif a.cmd == "postular":
        n = postular(jobs, a.link, a.nota, a.fecha)
        if not n:
            print("no está en la base")
            sys.exit(1)
        guardar(jobs, a.db)
        print(f"postulada (con sus gemelas): {n}")
    elif a.cmd == "agregar":
        datos = json.loads(Path(a.archivo).read_text(encoding="utf-8"))
        ofertas = datos if isinstance(datos, list) else [datos]
        n = agregar(jobs, ofertas, a.fecha, a.origen)
        guardar(jobs, a.db)
        print(f"agregadas: {n}")


if __name__ == "__main__":
    _cli()
