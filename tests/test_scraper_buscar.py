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
    monkeypatch.setattr(sys, "argv", ["buscar.py", "--paginas", "1", "--timeout", "10"])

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
