import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import buscar  # noqa: E402
import config  # noqa: E402
import scraper  # noqa: E402


def test_merge_jobs_preserva_campos_y_no_degrada_titulo_ni_descripcion():
    old = [{
        "title": "Analista Contable y Tesorería Senior",
        "company": "ACME",
        "location": "Providencia",
        "status": "Hace 2 días",
        "link": "https://ej.cl/1",
        "description": "Descripción completa verificada con requisitos y sueldo líquido.",
        "source": "LinkedIn",
        "applied": False,
        "notes": "revisar",
        "first_seen": "2026-10-01",
        "score": 81,
        "aviso_texto": "Aviso largo",
        "reportada": "2026-10-02",
        "cerrada": {"fecha": "2026-10-05", "evidencia": "cerrada"},
        "origen": "correo",
        "requisito_titulo": {"tipo": "no_excluyente", "extracto": "x"},
    }]
    new = [scraper._job(
        title="Analista Contable y Tesor...",
        company="ACME",
        location="Providencia",
        status="Hoy",
        link="https://ej.cl/1",
        description="Ver detalles en LinkedIn.",
        source="LinkedIn",
    )]
    merged, nuevas = scraper.merge_jobs(old, new)
    assert nuevas == 0
    job = merged[0]
    assert job["title"] == "Analista Contable y Tesorería Senior"
    assert job["description"] == "Descripción completa verificada con requisitos y sueldo líquido."
    assert job["cerrada"]["evidencia"] == "cerrada"
    assert job["origen"] == "correo"
    assert job["requisito_titulo"]["tipo"] == "no_excluyente"


def test_extraer_json_ld_soporta_graph_lista_y_max_descripcion():
    largo = "Experiencia en SAP FI. " * 300
    payload = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "name": "Portal"},
            {
                "@type": ["JobPosting", "Thing"],
                "title": "Analista Finanzas",
                "hiringOrganization": {"name": "Empresa Demo"},
                "jobLocation": [{"address": {"addressLocality": "Santiago", "addressRegion": "RM"}}],
                "description": f"<p>{largo}</p>",
            },
        ],
    }
    soup = BeautifulSoup(
        f'<script type="application/ld+json">{json.dumps(payload)}</script>',
        "html.parser",
    )
    datos = scraper._extraer_json_ld(soup)
    assert datos is not None
    assert datos["title"] == "Analista Finanzas"
    assert datos["company"] == "Empresa Demo"
    assert 4000 < len(datos["description"]) <= config.MAX_DESCRIPCION


def test_fuente_de_reconoce_bne_gob_cl():
    assert scraper._fuente_de("https://bne.gob.cl/ofertas/12345") == "BNE"
    assert scraper._fuente_de("https://www.bne.cl/ofertas/999") == "BNE"


def test_save_db_crea_directorio_y_escribe_crlf(tmp_path, monkeypatch):
    destino = tmp_path / "anidada" / "jobs_db.json"
    monkeypatch.setattr(config, "JOBS_DB", destino)
    scraper.save_db([{"title": "Prueba Ñ", "link": "https://ej.cl/x"}])
    crudo = destino.read_bytes()
    assert b"\r\n" in crudo
    assert b"\n" not in crudo.replace(b"\r\n", b"")


def test_buscar_reporta_errores_y_timeouts(tmp_path, monkeypatch, capsys):
    busquedas = tmp_path / "busquedas.txt"
    busquedas.write_text("Cargo Error\nCargo Timeout\n", encoding="utf-8")
    monkeypatch.setattr(buscar, "leer_busquedas", lambda ruta=None: ["Cargo Error", "Cargo Timeout"])
    monkeypatch.setattr(sys, "argv", ["buscar.py", "--secuencial", "--paginas", "1", "--timeout", "10"])

    llamadas = []

    def fake_run(cmd, **kwargs):
        llamadas.append(kwargs)
        cargo = cmd[2]
        if cargo == "Cargo Timeout":
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=10)
        return SimpleNamespace(returncode=1, stdout="", stderr="Traceback\nError 403\n")

    monkeypatch.setattr(buscar.subprocess, "run", fake_run)
    buscar.main()
    out = capsys.readouterr().out
    assert llamadas[0]["encoding"] == "utf-8"
    assert "ERROR (código 1) en 'Cargo Error'" in out
    assert "TIMEOUT (10s) en 'Cargo Timeout'" in out


def test_buscar_modo_batch_por_defecto_invoca_scraper_una_sola_vez(monkeypatch, capsys):
    monkeypatch.setattr(buscar, "leer_busquedas", lambda ruta=None: ["Cargo A", "Cargo B"])
    monkeypatch.setattr(sys, "argv", ["buscar.py", "--paginas", "2", "--concurrencia", "4"])

    invocaciones = []

    def fake_run(cmd, **kwargs):
        invocaciones.append((cmd, kwargs))
        return SimpleNamespace(
            returncode=0,
            stdout="",
            stderr="[DB] 10 ofertas en total (2 nuevas en esta corrida, historial preservado).\n",
        )

    monkeypatch.setattr(buscar.subprocess, "run", fake_run)
    buscar.main()
    out = capsys.readouterr().out
    assert len(invocaciones) == 1
    cmd = invocaciones[0][0]
    assert "--batch" in cmd and "--concurrencia" in cmd and "4" in cmd
    assert "[DB] 10 ofertas en total" in out


def test_main_scrape_batch_reutiliza_browser_y_fusiona_db(tmp_path, monkeypatch):
    import asyncio

    db_path = tmp_path / "jobs_db.json"
    monkeypatch.setattr(config, "JOBS_DB", db_path)
    monkeypatch.setattr(config, "AJUSTES", tmp_path / "no_ajustes.json")
    monkeypatch.setattr(config, "SITIOS", tmp_path / "no_sitios.json")

    lanzamientos = {"n": 0, "cerrado": 0}

    class FakeBrowser:
        async def close(self):
            lanzamientos["cerrado"] += 1

    class FakePW:
        async def __aenter__(self):
            class _C:
                async def launch(self, headless=True):
                    lanzamientos["n"] += 1
                    return FakeBrowser()
            return SimpleNamespace(chromium=_C())

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(scraper, "async_playwright", lambda: FakePW())

    async def fake_empty(browser, query, pages=1):
        return []

    async def fake_bne(query, pages=1):
        return [scraper._job(f"Analista {query}", "ACME", "Providencia", "Hoy", f"https://ej.cl/{query}", "desc", "BNE")]

    for fn in ("scrape_laborum", "scrape_linkedin", "scrape_trabajando",
               "scrape_computrabajo", "scrape_chiletrabajos", "scrape_indeed"):
        monkeypatch.setattr(scraper, fn, fake_empty)
    monkeypatch.setattr(scraper, "scrape_bne", fake_bne)

    ok = asyncio.run(scraper.main_scrape_batch(["SAP", "Pagos"], pages=1, concurrency=2))
    assert ok is True
    assert lanzamientos == {"n": 1, "cerrado": 1}
    guardadas = json.loads(db_path.read_text(encoding="utf-8"))
    assert {j["link"] for j in guardadas} == {"https://ej.cl/SAP", "https://ej.cl/Pagos"}


def test_fetch_url_http_y_batch_linkedin_guest(monkeypatch):
    import asyncio

    class FakeResp:
        def __init__(self, body):
            self._body = body.encode("utf-8")

        def read(self):
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    def fake_urlopen(req, timeout=12):
        if "111" in req.full_url:
            return FakeResp(
                '<div class="show-more-less-html__markup">'
                + ("Experiencia en SAP FI/CO y conciliaciones bancarias. " * 4)
                + "</div>"
            )
        return FakeResp("<div>No longer accepting applications</div>")

    monkeypatch.setattr(scraper.urllib.request, "urlopen", fake_urlopen)
    res = asyncio.run(scraper.fetch_urls_batch([
        "https://cl.linkedin.com/jobs/view/analista-at-empresa-111",
        "https://cl.linkedin.com/jobs/view/cerrada-at-empresa-222",
    ]))
    assert res["https://cl.linkedin.com/jobs/view/analista-at-empresa-111"]["estado"] == "abierta"
    assert "SAP FI/CO" in res["https://cl.linkedin.com/jobs/view/analista-at-empresa-111"]["aviso_texto"]
    assert res["https://cl.linkedin.com/jobs/view/cerrada-at-empresa-222"]["estado"] == "cerrada"


def _make_fake_browser(on_goto):
    class FakePage:
        def __init__(self):
            self._html = ""

        async def add_init_script(self, script):
            return None

        async def goto(self, url, wait_until="domcontentloaded", timeout=60000):
            status, html = await on_goto(url)
            self._html = html
            return SimpleNamespace(status=status)

        async def wait_for_timeout(self, ms):
            return None

        async def content(self):
            return self._html

    class FakeContext:
        async def new_page(self):
            return FakePage()

        async def close(self):
            return None

    class FakeBrowser:
        async def new_context(self, **kwargs):
            return FakeContext()

    return FakeBrowser()


_CT_CARD_HTML = """
<article class="box_offer">
  <h2><a href="/ofertas-de-trabajo/analista-123">Analista de Proveedores</a></h2>
  <a class="t_ellipsis">Empresa Demo</a>
  <p class="fs16 mt5">Santiago, R.Metropolitana</p>
  <p class="fs13 fc_aux">Hace 1 hora</p>
</article>
"""


def test_scrape_computrabajo_ordena_por_fecha_con_region(monkeypatch):
    import asyncio

    visited = []
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))

    async def on_goto(url):
        visited.append(url)
        return 200, _CT_CARD_HTML

    jobs = asyncio.run(
        scraper.scrape_computrabajo(_make_fake_browser(on_goto), "Analista de Proveedores", pages=1)
    )
    assert len(visited) == 1
    assert visited[0].startswith("https://cl.computrabajo.com/empleos-en-region-metropolitana-de-santiago?")
    assert "by=publicationtime" in visited[0]
    assert "p=1" in visited[0]
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Analista de Proveedores"


def test_scrape_computrabajo_ordena_por_fecha_todo_chile(monkeypatch):
    import asyncio

    visited = []
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("todo_chile"))

    async def on_goto(url):
        visited.append(url)
        return 200, _CT_CARD_HTML

    jobs = asyncio.run(
        scraper.scrape_computrabajo(_make_fake_browser(on_goto), "Analista Contable", pages=1)
    )
    assert len(visited) == 1
    assert visited[0].startswith("https://cl.computrabajo.com/trabajo-de-analista-contable?")
    assert "by=publicationtime" in visited[0]
    assert "p=1" in visited[0]
    assert len(jobs) == 1


_LI_CARD_HTML = """
<div class="base-search-card">
  <h3 class="base-search-card__title">Coordinador Administrativo</h3>
  <a class="base-card__full-link" href="https://www.linkedin.com/jobs/view/123456/?trk=abc">Ver</a>
  <h4 class="base-search-card__subtitle">Empresa Demo</h4>
  <span class="job-search-card__location">Santiago, RM</span>
  <time>Hace 2 horas</time>
</div>
"""


def test_scrape_linkedin_ordena_por_mas_recientes(monkeypatch):
    import asyncio

    visited = []
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)

    async def on_goto(url):
        visited.append(url)
        return 200, _LI_CARD_HTML

    jobs = asyncio.run(
        scraper.scrape_linkedin(_make_fake_browser(on_goto), "Coordinador Administrativo", pages=1)
    )
    assert len(visited) == 1
    assert "sortBy=DD" in visited[0]
    assert "keywords=Coordinador%20Administrativo" in visited[0]
    assert "start=0" in visited[0]
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Coordinador Administrativo"


def test_scrape_linkedin_reintenta_429_con_backoff_y_recupera(monkeypatch):
    import asyncio

    visited, sleeps = [], []
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)
    monkeypatch.setattr(scraper, "LINKEDIN_429_BACKOFF", (3.0, 6.0), raising=False)

    async def fake_sleep(secs):
        sleeps.append(secs)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    async def on_goto(url):
        visited.append(url)
        if len(visited) == 1:
            return 429, ""
        return 200, _LI_CARD_HTML

    jobs = asyncio.run(
        scraper.scrape_linkedin(_make_fake_browser(on_goto), "Coordinador Administrativo", pages=1)
    )
    assert len(visited) == 2
    assert 3.0 in sleeps
    assert len(jobs) == 1


def test_scrape_linkedin_429_persistente_y_403_sin_reintento(monkeypatch):
    import asyncio

    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)
    monkeypatch.setattr(scraper, "LINKEDIN_429_BACKOFF", (3.0, 6.0), raising=False)

    sleeps = []

    async def fake_sleep(secs):
        sleeps.append(secs)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    visited_429 = []

    async def on_goto_429(url):
        visited_429.append(url)
        return 429, ""

    jobs_429 = asyncio.run(
        scraper.scrape_linkedin(_make_fake_browser(on_goto_429), "Analista", pages=1)
    )
    assert len(visited_429) == 3
    assert sleeps == [3.0, 6.0]
    assert jobs_429 == []

    sleeps.clear()
    visited_403 = []

    async def on_goto_403(url):
        visited_403.append(url)
        return 403, ""

    jobs_403 = asyncio.run(
        scraper.scrape_linkedin(_make_fake_browser(on_goto_403), "Analista", pages=1)
    )
    assert len(visited_403) == 1
    assert sleeps == []
    assert jobs_403 == []


def test_scrape_linkedin_serializa_consultas_concurrentes(monkeypatch):
    import asyncio

    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)

    real_sleep = asyncio.sleep
    state = {"in_flight": 0, "max_in_flight": 0, "calls": 0}

    async def on_goto(url):
        state["in_flight"] += 1
        state["calls"] += 1
        state["max_in_flight"] = max(state["max_in_flight"], state["in_flight"])
        await real_sleep(0.02)
        state["in_flight"] -= 1
        return 200, ""

    browser = _make_fake_browser(on_goto)

    async def run_all():
        return await asyncio.gather(
            scraper.scrape_linkedin(browser, "Q1", pages=1),
            scraper.scrape_linkedin(browser, "Q2", pages=1),
            scraper.scrape_linkedin(browser, "Q3", pages=1),
        )

    asyncio.run(run_all())
    assert state["calls"] == 3
    assert state["max_in_flight"] == 1


def test_linkedin_state_limpia_loops_cerrados_con_contencion(monkeypatch):
    import asyncio
    import gc

    scraper._LINKEDIN_LOOP_STATE.clear()
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)

    real_sleep = asyncio.sleep

    async def on_goto_1(url):
        await real_sleep(0.01)
        return 200, ""

    b1 = _make_fake_browser(on_goto_1)

    async def contended_run():
        return await asyncio.gather(
            scraper.scrape_linkedin(b1, "Q1", pages=1),
            scraper.scrape_linkedin(b1, "Q2", pages=1),
        )

    asyncio.run(contended_run())
    gc.collect()

    closed_seen = []

    async def on_goto_2(url):
        closed_seen.append(sum(1 for k in list(scraper._LINKEDIN_LOOP_STATE) if k.is_closed()))
        return 200, ""

    asyncio.run(scraper.scrape_linkedin(_make_fake_browser(on_goto_2), "Q3", pages=1))
    assert closed_seen == [0]


def test_scrape_linkedin_aplica_pausa_minima_por_defecto(monkeypatch):
    import asyncio

    scraper._LINKEDIN_LOOP_STATE.clear()
    assert scraper.LINKEDIN_MIN_PAUSA == 2.0

    clock = [100.0]
    sleeps = []

    def fake_monotonic():
        return clock[0]

    async def fake_sleep(secs):
        sleeps.append(round(secs, 4))
        clock[0] += secs

    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    async def on_goto(url):
        return 200, ""

    browser = _make_fake_browser(on_goto)

    async def run_calls():
        await scraper.scrape_linkedin(browser, "Q1", pages=1)
        clock[0] += 0.5
        await scraper.scrape_linkedin(browser, "Q2", pages=1)
        clock[0] += 2.5
        await scraper.scrape_linkedin(browser, "Q3", pages=1)

    asyncio.run(run_calls())
    assert sleeps == [1.5]


def test_scrape_linkedin_libera_lock_si_goto_falla(monkeypatch, capsys):
    import asyncio

    scraper._LINKEDIN_LOOP_STATE.clear()
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)

    calls = [0]

    async def on_goto(url):
        calls[0] += 1
        if calls[0] == 1:
            raise RuntimeError("fallo de red simulado")
        return 200, _LI_CARD_HTML

    browser = _make_fake_browser(on_goto)

    async def run_both():
        j1 = await scraper.scrape_linkedin(browser, "Q1", pages=1)
        j2 = await asyncio.wait_for(scraper.scrape_linkedin(browser, "Q2", pages=1), timeout=1.0)
        return j1, j2

    j1, j2 = asyncio.run(run_both())
    err = capsys.readouterr().err
    assert j1 == []
    assert "error en p1: fallo de red simulado" in err
    assert len(j2) == 1


def test_scrape_linkedin_corta_multipagina_en_401_403_y_429(monkeypatch):
    import asyncio

    scraper._LINKEDIN_LOOP_STATE.clear()
    monkeypatch.setattr(scraper, "REGION", scraper.regiones.region("metropolitana"))
    monkeypatch.setattr(scraper, "LINKEDIN_MIN_PAUSA", 0, raising=False)
    monkeypatch.setattr(scraper, "LINKEDIN_429_BACKOFF", (3.0, 6.0), raising=False)

    sleeps = []

    async def fake_sleep(secs):
        sleeps.append(secs)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    for status, exp_visits, exp_sleeps in ((401, 1, []), (403, 1, []), (429, 3, [3.0, 6.0])):
        visited = []
        sleeps.clear()

        async def on_goto(url, st=status, vis=visited):
            vis.append(url)
            return st, ""

        jobs = asyncio.run(
            scraper.scrape_linkedin(_make_fake_browser(on_goto), "Analista", pages=2)
        )
        assert len(visited) == exp_visits
        assert sleeps == exp_sleeps
        assert jobs == []
