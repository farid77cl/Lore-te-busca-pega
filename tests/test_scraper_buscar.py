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
