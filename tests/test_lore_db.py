import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import lore_db  # noqa: E402


def oferta(link, title="Analista de Compras", company="ACME", **extra):
    base = {"title": title, "company": company, "link": link, "status": "Hace 2 días",
            "first_seen": "2026-10-19", "last_seen": "2026-10-19", "applied": False}
    base.update(extra)
    return base


def nota(score):
    return {"habilidades": 30, "nivel": 20, "sector": 15, "practico": 10, "porque": "x"} | {"total": score}


def test_edad_aviso_lee_los_formatos_de_los_portales():
    casos = {
        "Hace 3 días": 3, "Ayer": 1, "Hace 14 horas": 0, "Publicada hoy": 0,
        "1 week ago": 7, "2 months ago": 60, "Más de 30 días": 31,
        "Publicado hace más de 15 días": 16, "Actualizado hace 4 días": 4,
        "15 de Octubre de 2026": 4, "30 de septiembre": 19,
    }
    for status, esperado in casos.items():
        assert lore_db.edad_aviso(oferta("l", status=status)) == esperado, status


def test_edad_aviso_no_adivina():
    assert lore_db.edad_aviso(oferta("l", status="Manual")) is None
    assert lore_db.edad_aviso(oferta("l", status="")) is None


def test_heredar_copia_nota_y_reportada_a_la_gemela():
    jobs = [oferta("a", score=80, score_detalle=nota(80), score_fecha="2026-10-12",
                   aviso_texto="texto", reportada="2026-10-12"),
            oferta("b", title="ANALISTA DE COMPRAS", company="Acme")]
    assert lore_db.heredar(jobs) == 1
    assert jobs[1]["score"] == 80 and jobs[1]["reportada"] == "2026-10-12"
    assert jobs[1]["aviso_texto"] == "texto"


def test_pendientes_agrupa_gemelas():
    jobs = [oferta("a"), oferta("b"), oferta("c", title="Otro")]
    filas = lore_db.pendientes(jobs)
    assert len(filas) == 2
    assert filas[0]["links"] == ["a", "b"]
    assert "requisito_titulo" in filas[0]


def test_analizar_titulo_distingue_excluyente_no_excluyente_y_sin_requisito():
    c1 = "Se necesita contador general o técnico en contabilidad nivel superior con experiencia"
    assert lore_db.analizar_titulo(c1)["tipo"] == "excluyente"

    c2 = "Requisitos: Título de Contador Auditor (excluyente)."
    assert lore_db.analizar_titulo(c2)["tipo"] == "excluyente"

    c3 = "Requisitos: Formación técnica o profesional en Contabilidad, Administración o carrera afín."
    assert lore_db.analizar_titulo(c3)["tipo"] == "no_excluyente"

    c4 = "Perfil deseado: Título profesional de Ingeniería Comercial o carrera afín."
    assert lore_db.analizar_titulo(c4)["tipo"] == "no_excluyente"

    c5 = "Requisitos: Enseñanza Media Completa. Experiencia de 1 año en cajas y manejo de SAP."
    assert lore_db.analizar_titulo(c5)["tipo"] == "sin_requisito"

    c6 = "Ver detalles en LinkedIn."
    assert lore_db.analizar_titulo(c6)["tipo"] == "sin_texto_completo"

    c7 = "En mga, holding dedicado a la fabricación, reparación y comercialización de soluciones para…"
    assert lore_db.analizar_titulo(c7)["tipo"] == "sin_texto_completo"


def test_aplicar_rechaza_60_sin_aviso_y_escribe_el_resto():
    jobs = [oferta("a"), oferta("b", title="Otro")]
    res = [{"links": ["a"], "score": 70, "score_detalle": nota(70)},
           {"links": ["b"], "score": 40, "score_detalle": nota(40)}]
    escritas, errores = lore_db.aplicar(jobs, res, "2026-10-19")
    assert escritas == 1 and len(errores) == 1
    assert "score" not in jobs[0] and jobs[1]["score"] == 40


def test_reporte_no_repite_ni_muestra_cerradas_ni_postuladas():
    jobs = [oferta("a", title="A", score=90, score_detalle=nota(90)),
            oferta("a2", title="A", score=90, score_detalle=nota(90), reportada="2026-10-12"),
            oferta("b", title="B", score=85, score_detalle=nota(85), cerrada={"fecha": "x", "evidencia": "y"}),
            oferta("c", title="C", score=80, score_detalle=nota(80), applied=True),
            oferta("d", title="D", score=78, score_detalle=nota(78)),
            oferta("e", title="E", score=65, score_detalle=nota(65))]
    elegidas, tramo = lore_db.reporte(jobs, date(2026, 10, 19))
    assert [j["link"] for j in elegidas] == ["d"] and tramo == "75+"


def test_reporte_maximo_cinco_y_respaldo_solo_si_se_pide():
    jobs = [oferta(str(i), title=f"T{i}", score=80 + i, score_detalle=nota(80)) for i in range(7)]
    elegidas, _ = lore_db.reporte(jobs, date(2026, 10, 19))
    assert len(elegidas) == 5 and elegidas[0]["score"] == 86
    medias = [oferta(str(i), title=f"M{i}", score=60 + i, score_detalle=nota(60)) for i in range(5)]
    assert lore_db.reporte(medias, date(2026, 10, 19)) == ([], "75+")
    elegidas, tramo = lore_db.reporte(medias, date(2026, 10, 19), respaldo=True)
    assert tramo == "60-74" and len(elegidas) == 3


def test_marcar_reportadas_alcanza_a_las_gemelas():
    jobs = [oferta("a", score=80), oferta("b", score=80), oferta("c", title="Otro")]
    lore_db.marcar_reportadas(jobs, [jobs[0]], "2026-10-19")
    assert jobs[1]["reportada"] == "2026-10-19" and "reportada" not in jobs[2]


def test_alertas_de_aviso_viejo_y_sin_ver():
    job = oferta("a", status="2 months ago", last_seen="2026-09-20")
    alertas = lore_db._alertas(job, date(2026, 10, 19))
    assert any("60 días" in a for a in alertas)
    assert any("2026-09-20" in a for a in alertas)


def test_cerrar_exige_evidencia():
    jobs = [oferta("a")]
    try:
        lore_db.cerrar(jobs, "a", "  ", "2026-10-19")
        assert False
    except ValueError:
        pass
    assert lore_db.cerrar(jobs, "a", "LinkedIn: «No longer accepting applications»", "2026-10-19")
    assert jobs[0]["cerrada"]["evidencia"].startswith("LinkedIn")


def test_guardar_escribe_crlf_indent_4(tmp_path):
    ruta = tmp_path / "db.json"
    lore_db.guardar([oferta("a", title="Ñandú 🤝")], ruta)
    crudo = ruta.read_bytes()
    assert crudo.startswith(b"[\r\n    {\r\n        \"title\"")
    assert b"\n" not in crudo.replace(b"\r\n", b"")
    assert json.loads(crudo.decode("utf-8"))[0]["title"] == "Ñandú 🤝"


def test_seccion_titulo_muestra_bajo_60_sin_repetir():
    jobs = [oferta("a", title="Asistente Comercial", company="A", score=58, score_detalle=nota(58)),
            oferta("b", title="ASISTENTE COMERCIAL", company="B", score=45, score_detalle=nota(45)),
            oferta("c", title="Asistente Comercial Retail", company="C", score=52, score_detalle=nota(52), reportada="2026-10-20"),
            oferta("d", title="Asistente Comercial", company="D", score=70, score_detalle=nota(70), applied=True),
            oferta("e", title="Analista", company="E", score=80, score_detalle=nota(80))]
    elegidas = lore_db.seccion_titulo(jobs, "asistente comercial")
    assert [j["link"] for j in elegidas] == ["a"]


def test_respaldo_va_aunque_haya_de_75():
    jobs = [oferta("a", title="A", score=80, score_detalle=nota(80)),
            oferta("b", title="B", score=70, score_detalle=nota(70)),
            oferta("c", title="C", score=50, score_detalle=nota(50))]
    elegidas, tramo = lore_db.reporte(jobs, date(2026, 10, 30), respaldo=True)
    assert [j["link"] for j in elegidas] == ["a", "b"] and tramo == "75+ y 60-74"
    assert lore_db.reporte(jobs, date(2026, 10, 30))[0] == [jobs[0]]


def test_agregar_salta_las_que_ya_estan():
    jobs = [oferta("a")]
    n = lore_db.agregar(jobs, [oferta("a"), {"title": "X", "company": "Y", "link": "b"}],
                        "2026-11-05", origen="correo")
    assert n == 1 and jobs[1]["origen"] == "correo" and jobs[1]["first_seen"] == "2026-11-05"


def test_fmt_detalle_y_reporte_con_detalle_str(tmp_path, capsys):
    assert "H:30" in lore_db._fmt_detalle(nota(80))
    assert lore_db._fmt_detalle("Nota heredada en texto") == "Nota heredada en texto"
    assert lore_db._fmt_detalle(None) == "(sin detalle)"

    db = tmp_path / "db.json"
    lore_db.guardar([
        oferta("a", title="Asistente Comercial", company="Uno", score=78,
               score_detalle="Evaluación legacy en texto", aviso_texto="Aviso completo"),
        oferta("b", title="Asistente Comercial Dos", company="Dos", score=55,
               score_detalle="Detalle legacy título", aviso_texto="Aviso completo"),
    ], db)
    lore_db._cli(["reporte", "--db", str(db), "--fecha", "2026-10-19", "--titulo", "asistente comercial"])
    out = capsys.readouterr().out
    assert "Evaluación legacy en texto" in out
    assert "Detalle legacy título" in out


def test_analizar_titulo_no_excluyente_y_no_indispensable():
    for texto in (
        "Requisitos: Título profesional (no excluyente) en Administración.",
        "Formación: Título técnico o universitario no indispensable.",
        "Título profesional no es excluyente si cuentas con experiencia.",
    ):
        assert lore_db.analizar_titulo(texto)["tipo"] == "no_excluyente", texto


def test_heredar_propaga_estados_y_titulos_truncados():
    jobs = [
        oferta("a", title="Analista de Control de Gestión y Presupuesto", company="ACME SpA",
               score=82, score_detalle=nota(82), score_fecha="2026-10-12",
               aviso_texto="Aviso completo", requisito_titulo={"tipo": "no_excluyente", "extracto": "x"},
               applied=True, reportada="2026-10-12"),
        oferta("b", title="Analista de Control de Gestión y...", company="ACME SpA"),
        oferta("c", title="Analista de Control de Gestión y...", company="Empresa Confidencial"),
    ]
    assert lore_db.heredar(jobs) == 1
    assert jobs[1]["score"] == 82
    assert jobs[1]["applied"] is True
    assert jobs[1]["reportada"] == "2026-10-12"
    assert jobs[1]["requisito_titulo"]["tipo"] == "no_excluyente"
    assert "score" not in jobs[2]


def test_cerrar_y_postular_propagan_a_gemelas(tmp_path):
    db = tmp_path / "db.json"
    jobs = [
        oferta("a", title="Analista Contable", company="Beta SA", score=80, score_detalle=nota(80)),
        oferta("b", title="ANALISTA CONTABLE", company="Beta SA", score=80, score_detalle=nota(80)),
        oferta("c", title="Otro Cargo", company="Gamma"),
    ]
    assert lore_db.cerrar(jobs, "a", "Portal: aviso cerrado", "2026-10-20")
    assert jobs[0]["cerrada"]["evidencia"] == "Portal: aviso cerrado"
    assert jobs[1]["cerrada"]["evidencia"] == "Portal: aviso cerrado"
    assert "cerrada" not in jobs[2]

    n = lore_db.postular(jobs, "a", nota="Postulado en portal")
    assert n == 2 and jobs[0]["applied"] is True and jobs[1]["applied"] is True
    assert jobs[0]["notes"] == "Postulado en portal"
    assert jobs[2]["applied"] is False

    lore_db.guardar(jobs, db)
    lore_db._cli(["--db", str(db), "postular", "c", "--nota", "Manual"])
    lore_db._cli(["postular", "c", "--db", str(db)])
    cargados = lore_db.cargar(db)
    assert cargados[2]["applied"] is True


def test_reporte_prioriza_hoy_y_excluye_gemelas_cerradas():
    jobs = [
        oferta("old_high", title="Antigua Alta", company="X", first_seen="2026-10-10",
               score=92, score_detalle=nota(92)),
        oferta("new_mid", title="Nueva Hoy", company="Y", first_seen="2026-10-19",
               score=76, score_detalle=nota(76)),
        oferta("closed_1", title="Asistente Comercial", company="Z", score=88,
               score_detalle=nota(88), cerrada={"fecha": "2026-10-18", "evidencia": "cerrada"}),
        oferta("closed_2", title="Asistente Comercial", company="Z", score=88,
               score_detalle=nota(88)),
    ]
    elegidas, _ = lore_db.reporte(jobs, date(2026, 10, 19))
    assert [j["link"] for j in elegidas] == ["new_mid", "old_high"]
    assert lore_db.seccion_titulo(jobs, "asistente comercial") == []


def test_aplicar_valida_aviso_espacios_y_normaliza_detalle_str():
    jobs = [oferta("a"), oferta("b", title="Otro")]
    res = [
        {"links": ["a"], "score": 65, "score_detalle": "x", "aviso_texto": "   "},
        {"links": ["b"], "score": 50, "score_detalle": "Resumen texto", "aviso_texto": ""},
    ]
    escritas, errores = lore_db.aplicar(jobs, res, "2026-10-19")
    assert escritas == 1 and len(errores) == 1
    assert jobs[1]["score_detalle"] == {"porque": "Resumen texto"}


def test_pendientes_sin_postular_muestra_75_reportadas_sin_postular_y_excluye_aplicadas_cerradas():
    hoy = date(2026, 12, 15)
    jobs = [
        oferta("pend_80", title="Analista Senior", company="Uno SA",
               score=80, score_detalle=nota(80), reportada="2026-12-10",
               last_seen="2026-12-15", applied=False),
        oferta("baja_74", title="Analista Medio", company="Dos SA",
               score=74, score_detalle=nota(74), reportada="2026-12-10",
               last_seen="2026-12-15", applied=False),
        oferta("app_rep", title="Coordinador Admin", company="Tres SA",
               score=85, score_detalle=nota(85), reportada="2026-12-10",
               last_seen="2026-12-15", applied=False),
        oferta("app_twin", title="Coordinador Admin", company="Tres SA",
               score=85, score_detalle=nota(85), applied=True),
        oferta("cer_rep", title="Jefe Compras", company="Cuatro SA",
               score=82, score_detalle=nota(82), reportada="2026-12-10",
               last_seen="2026-12-15", applied=False),
        oferta("cer_twin", title="Jefe Compras", company="Cuatro SA",
               score=82, score_detalle=nota(82),
               cerrada={"fecha": "2026-12-11", "evidencia": "cerrada"}),
        oferta("excl_88", title="Analista Excluido", company="Cinco SA",
               score=88, score_detalle=nota(88), last_seen="2026-12-15"),
    ]
    res = lore_db.pendientes_sin_postular(
        jobs, hoy, excluir_llaves={lore_db.llave(jobs[-1])}
    )
    assert [j["link"] for j in res] == ["pend_80"]


def test_pendientes_sin_postular_filtra_por_ventana_dias():
    hoy = date(2026, 12, 15)
    jobs = [
        oferta("en_borde_14", title="Cargo Borde", company="Alfa",
               score=76, score_detalle=nota(76), reportada="2026-12-01",
               first_seen="2026-12-01", last_seen="2026-12-01"),
        oferta("vieja_20", title="Cargo Viejo", company="Beta",
               score=84, score_detalle=nota(84), reportada="2026-11-25",
               first_seen="2026-11-25", last_seen="2026-11-25"),
        oferta("sin_last_seen_ok", title="Cargo Sin Last", company="Gamma",
               score=79, score_detalle=nota(79), reportada="2026-12-12",
               first_seen="2026-12-12", last_seen=None),
    ]
    res = lore_db.pendientes_sin_postular(jobs, hoy, dias=14)
    assert [j["link"] for j in res] == ["sin_last_seen_ok", "en_borde_14"]


def test_cli_reporte_muestra_bloque_pendientes_75_sin_sobrescribir_reportada(tmp_path, capsys):
    db = tmp_path / "db.json"
    lore_db.guardar([
        oferta("nueva_76", title="Nueva Alta", company="Nueva SpA",
               first_seen="2026-12-15", last_seen="2026-12-15",
               score=76, score_detalle=nota(76), aviso_texto="Aviso nuevo"),
        oferta("pend_82", title="Pendiente Alta", company="Prev SpA",
               first_seen="2026-12-10", last_seen="2026-12-15",
               reportada="2026-12-10", applied=False,
               score=82, score_detalle=nota(82), aviso_texto="Aviso previo"),
    ], db)
    lore_db._cli(["reporte", "--db", str(db), "--fecha", "2026-12-15", "--respaldo", "--marcar"])
    out = capsys.readouterr().out
    assert "pendientes 75+ sin postular" in out
    assert "pend_82" in out
    assert "reportada: 2026-12-10" in out
    cargados = {j["link"]: j for j in lore_db.cargar(db)}
    assert cargados["nueva_76"]["reportada"] == "2026-12-15"
    assert cargados["pend_82"]["reportada"] == "2026-12-10"


def test_cli_reporte_no_duplica_elegidas_en_pendientes_75(tmp_path, capsys):
    db = tmp_path / "db.json"
    lore_db.guardar([
        oferta("solo_nueva_78", title="Analista Unico", company="Unica SA",
               first_seen="2026-12-15", last_seen="2026-12-15",
               score=78, score_detalle=nota(78), aviso_texto="Aviso unico"),
    ], db)
    lore_db._cli(["reporte", "--db", str(db), "--fecha", "2026-12-15", "--respaldo"])
    out = capsys.readouterr().out
    assert "para mostrar (75+): 1" in out
    assert "pendientes 75+ sin postular" not in out
