"""Interfaz de órdenes: ``python -m rover evaluar``.

Compara la navegación con pose verdadera y con odometría en las semillas de desarrollo.
Las confirmatorias no se pueden pedir mientras el protocolo sea un borrador.
"""

import argparse
import json
import platform
import sys
from pathlib import Path

import numpy as np

from . import __version__
from .config import cargar, semillas
from .episodio import FUENTES, ejecutar

RAIZ = Path(__file__).resolve().parent.parent
SALIDAS = RAIZ / "salidas"


def intervalo(valores: list[float], estadistica: dict) -> dict:
    """Media e intervalo bootstrap percentil sobre episodios; sin intervalo con menos de dos."""
    datos = np.asarray(valores, float)
    if datos.size == 0:
        return {"n": 0, "media": None, "ic": None}
    limites = None
    if datos.size > 1:
        rng = np.random.default_rng(0)
        medias = datos[rng.integers(datos.size, size=(estadistica["remuestreos"], datos.size))].mean(axis=1)
        cola = (1 - estadistica["confianza"]) / 2
        limites = [float(v) for v in np.quantile(medias, [cola, 1 - cola])]
    return {"n": int(datos.size), "media": float(datos.mean()), "ic": limites}


def resumir(episodios: list[dict], estadistica: dict) -> dict:
    """Agrega por fuente de pose."""
    salida = {}
    for fuente in FUENTES:
        propios = [e for e in episodios if e["fuente"] == fuente]
        medidas = {
            "tasa_exito": [e["tasa_exito"] for e in propios],
            "choque": [float(e["choque"]) for e in propios],
            "deriva_por_metro": [e["deriva_por_metro"] for e in propios if e["deriva_por_metro"] is not None],
            "error_lateral_medio_m": [
                e["error_lateral_medio_m"] for e in propios if e["error_lateral_medio_m"] is not None
            ],
            "f1_mapa_verdad": [e["mapas"]["verdad"]["f1"] for e in propios],
            "f1_mapa_odometria": [e["mapas"]["odometria"]["f1"] for e in propios],
        }
        salida[fuente] = {nombre: intervalo(valores, estadistica) for nombre, valores in medidas.items()}
    return salida


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows
    parser = argparse.ArgumentParser(
        prog="rover", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ordenes = parser.add_subparsers(dest="orden", required=True)
    evaluar = ordenes.add_parser("evaluar", help="comparación con semillas de desarrollo")
    evaluar.add_argument("--episodios", type=int, help="cuántas semillas de desarrollo usar")
    evaluar.add_argument("--salida", type=Path, default=SALIDAS / "desarrollo.json")
    args = parser.parse_args(argv)

    config = cargar()
    disponibles = semillas(config)
    total = len(disponibles) if args.episodios is None else args.episodios
    if not 1 <= total <= len(disponibles):
        print(f"--episodios debe estar entre 1 y {len(disponibles)}", file=sys.stderr)
        return 2
    episodios = []
    for semilla in disponibles[:total]:
        for fuente in FUENTES:
            episodios.append(ejecutar(semilla, fuente, config))
            print(f"semilla {semilla} · {fuente}: éxito {episodios[-1]['tasa_exito']:.2f}", flush=True)
    informe = {
        "bloque": "desarrollo",  # estas cifras no son resultados de un estudio
        "version": __version__,
        "equipo": {"sistema": platform.platform(), "python": platform.python_version(), "numpy": np.__version__},
        "config": config,
        "episodios": episodios,
        "resumen": resumir(episodios, config["estadistica"]),
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(informe, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for fuente, medidas in informe["resumen"].items():
        texto = ", ".join(f"{n}={m['media']:.3f}" for n, m in medidas.items() if m["media"] is not None)
        print(f"{fuente}: {texto}")
    print(f"DESARROLLO. Datos en {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
