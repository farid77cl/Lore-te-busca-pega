"""Corre el scraper para cada búsqueda de `busquedas.txt` (una por línea).

Uso:
    python buscar.py [--paginas 2]

Las líneas vacías y las que empiezan con # se saltan. Cada búsqueda corre
el scraper completo (todos los portales) y suma a la base sin borrar nada.
"""

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402


def _configurar_utf8():
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def leer_busquedas(ruta=config.BUSQUEDAS):
    if not Path(ruta).exists():
        sys.exit(f"No encuentro {ruta}. Copia templates/busquedas.txt (y si quieres templates/sitios.json) a tu carpeta de datos.")
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lineas if l.strip() and not l.strip().startswith("#")]


def main():
    _configurar_utf8()
    p = argparse.ArgumentParser()
    p.add_argument("--paginas", type=int, default=2)
    p.add_argument("--timeout", type=int, default=300)
    a = p.parse_args()
    for q in leer_busquedas():
        print(f"=== {q}", flush=True)
        try:
            r = subprocess.run(
                [sys.executable, str(config.SCRAPER_PATH), q, str(a.paginas)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=a.timeout,
            )
        except subprocess.TimeoutExpired:
            print(f"[buscar] TIMEOUT ({a.timeout}s) en '{q}'", flush=True)
            continue
        resumen = [l for l in r.stderr.splitlines() if "[DB]" in l]
        if resumen:
            print(resumen[-1], flush=True)
        elif r.returncode != 0:
            cola = [l for l in r.stderr.splitlines() if l.strip()][-3:]
            detalle = " | ".join(cola) if cola else f"código {r.returncode}"
            print(f"[buscar] ERROR (código {r.returncode}) en '{q}': {detalle}", flush=True)
        else:
            print("(sin resultados)", flush=True)
    print("FIN")


if __name__ == "__main__":
    main()
