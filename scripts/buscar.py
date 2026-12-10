"""Corre el scraper para todas las búsquedas de `busquedas.txt` (una por línea).

Uso:
    python buscar.py [--paginas 2] [--concurrencia 3] [--timeout 600] [--secuencial]

Por defecto ejecuta una única invocación en modo `--batch` reutilizando un solo
navegador Chromium para todos los cargos. Con `--secuencial` corre un proceso
por cargo (útil para depuración o equipos con poca memoria).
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
    p.add_argument("--concurrencia", type=int, default=3)
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--secuencial", action="store_true")
    a = p.parse_args()

    cargos = leer_busquedas()
    if not a.secuencial:
        print(f"=== Batch ({len(cargos)} cargos, concurrencia={a.concurrencia})", flush=True)
        try:
            r = subprocess.run(
                [
                    sys.executable, str(config.SCRAPER_PATH),
                    "--batch", str(config.BUSQUEDAS),
                    "--paginas", str(a.paginas),
                    "--concurrencia", str(a.concurrencia),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=a.timeout,
            )
        except subprocess.TimeoutExpired:
            print(f"[buscar] TIMEOUT ({a.timeout}s) en modo batch", flush=True)
            sys.exit(1)
        resumen = [l for l in r.stderr.splitlines() if "[DB]" in l]
        if resumen:
            print(resumen[-1], flush=True)
        elif r.returncode != 0:
            cola = [l for l in r.stderr.splitlines() if l.strip()][-3:]
            detalle = " | ".join(cola) if cola else f"código {r.returncode}"
            print(f"[buscar] ERROR (código {r.returncode}) en batch: {detalle}", flush=True)
        else:
            print("(sin resultados)", flush=True)
        print("FIN")
        return

    for q in cargos:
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
