#!/usr/bin/env python3
"""Corre todos los algoritmos sobre todas las instancias y arma la tabla.

Es la evidencia de «Ejecución» del enunciado y la fuente de los números del
reporte. Guarda los resultados en resultados/ en tres formatos: texto para
leer, CSV para analizar y JSON para que la página web los muestre.

    python3 scripts/experimento.py
    python3 scripts/experimento.py --max-nodos 1000000 --max-segundos 120
"""

import argparse
import csv
import glob
import json
import os
import platform
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import (  # noqa: E402
    Tablero,
    dificultad_estimada,
    resolver_bfs,
    resolver_dfs,
    tabla,
    tabla_markdown,
)

ALGORITMOS = [
    ("BFS",                 lambda t, **k: resolver_bfs(t, seleccion="primera", **k)),
    ("BFS + MRV",           lambda t, **k: resolver_bfs(t, seleccion="mrv", **k)),
    ("DFS",                 lambda t, **k: resolver_dfs(t, seleccion="primera", propagacion=False, **k)),
    ("DFS + MRV",           lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=False, **k)),
    ("DFS + MRV + propag.", lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=True, **k)),
]


def leer_puzzle(ruta):
    with open(ruta, encoding="utf-8") as f:
        texto = "".join(l for l in f if not l.startswith("#"))
    return Tablero.desde_texto(texto)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puzzles", default="puzzles")
    ap.add_argument("--salida", default="resultados")
    ap.add_argument("--max-nodos", type=int, default=400_000)
    ap.add_argument("--max-frontera", type=int, default=250_000)
    ap.add_argument("--max-segundos", type=float, default=60.0)
    ap.add_argument("--saltar-demo", action="store_true")
    args = ap.parse_args()

    rutas = sorted(
        p for p in glob.glob(os.path.join(args.puzzles, "*.txt"))
        if ".solucion." not in os.path.basename(p)
    )
    if args.saltar_demo:
        rutas = [p for p in rutas if "demo" not in p]
    if not rutas:
        print(f"No hay instancias en {args.puzzles}/. Corre antes "
              f"scripts/generar_puzzles.py", file=sys.stderr)
        return 1

    os.makedirs(args.salida, exist_ok=True)
    filas = []
    bloques = []

    entorno = (
        f"Python {platform.python_version()} · {platform.system()} "
        f"{platform.machine()} · {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    topes = (f"topes por corrida: {args.max_nodos:,} nodos · "
             f"frontera {args.max_frontera:,} · {args.max_segundos:g} s")
    print(entorno)
    print(topes + "\n")

    for ruta in rutas:
        nombre = os.path.splitext(os.path.basename(ruta))[0]
        t = leer_puzzle(ruta)
        cabecera = (f"{nombre} — {t.num_vacias()} celdas vacías de 256 · "
                    f"{dificultad_estimada(t):.2f} candidatos promedio")
        print(cabecera)
        print("-" * len(cabecera))

        metricas = []
        for etiqueta, fn in ALGORITMOS:
            extra = {"max_nodos": args.max_nodos,
                     "max_segundos": args.max_segundos,
                     "registrar_arbol": False}
            if etiqueta.startswith("BFS"):
                extra["max_frontera"] = args.max_frontera

            solucion, m, _ = fn(t, **extra)
            m.algoritmo = etiqueta
            valida = solucion.es_solucion_valida() if solucion is not None else None
            m.extra = {"solucion_valida": valida}
            metricas.append(m)
            print("  " + m.linea())

            filas.append({
                "instancia": nombre,
                "celdas_vacias": t.num_vacias(),
                "dificultad": round(dificultad_estimada(t), 3),
                "algoritmo": etiqueta,
                "estado": m.estado,
                "motivo_corte": m.motivo_corte,
                "nodos_generados": m.nodos_generados,
                "nodos_expandidos": m.nodos_expandidos,
                "pico_frontera": m.pico_frontera,
                "memoria_minima_bytes": m.memoria_pico_bytes,
                "profundidad_max": m.profundidad_max,
                "segundos": round(m.segundos, 4),
                "solucion_valida": valida,
            })

        bloques.append((cabecera, metricas))
        print()

    # ---------------- archivos de salida ----------------
    ruta_csv = os.path.join(args.salida, "experimento.csv")
    with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    ruta_json = os.path.join(args.salida, "experimento.json")
    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump({"entorno": entorno, "topes": topes, "filas": filas},
                  f, ensure_ascii=False, indent=2)

    ruta_txt = os.path.join(args.salida, "experimento.txt")
    with open(ruta_txt, "w", encoding="utf-8") as f:
        f.write(f"{entorno}\n{topes}\n\n")
        for cabecera, metricas in bloques:
            f.write(cabecera + "\n" + "-" * len(cabecera) + "\n")
            f.write(tabla(metricas) + "\n\n")

    ruta_md = os.path.join(args.salida, "experimento.md")
    with open(ruta_md, "w", encoding="utf-8") as f:
        f.write(f"# Resultados experimentales\n\n{entorno}  \n{topes}\n\n")
        for cabecera, metricas in bloques:
            f.write(f"## {cabecera}\n\n" + tabla_markdown(metricas) + "\n\n")

    print(f"Guardado en {ruta_txt}, {ruta_csv}, {ruta_json} y {ruta_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
