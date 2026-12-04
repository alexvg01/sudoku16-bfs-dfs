#!/usr/bin/env python3
"""Escribe docs/datos.js con las instancias y los resultados del experimento.

La página web es estática: no hay servidor que consultar, así que los datos
se incrustan como un archivo JavaScript. Se genera desde aquí para que la
página y el núcleo en Python no se desincronicen.

    python3 scripts/exportar_web.py
"""

import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import Tablero, dificultad_estimada  # noqa: E402


def leer_meta(ruta):
    """Lee los comentarios '# clave: valor' del encabezado del puzzle."""
    meta = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if not linea.startswith("#"):
                break
            cuerpo = linea.lstrip("#").strip()
            if ":" in cuerpo:
                k, v = cuerpo.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puzzles", default="puzzles")
    ap.add_argument("--resultados", default="resultados")
    ap.add_argument("--salida", default="docs/datos.js")
    args = ap.parse_args()

    instancias = []
    rutas = sorted(
        p for p in glob.glob(os.path.join(args.puzzles, "*.txt"))
        if ".solucion." not in os.path.basename(p)
    )
    for ruta in rutas:
        nombre = os.path.splitext(os.path.basename(ruta))[0]
        with open(ruta, encoding="utf-8") as f:
            cuerpo = "".join(l for l in f if not l.startswith("#"))
        t = Tablero.desde_texto(cuerpo)
        meta = leer_meta(ruta)

        solucion = None
        ruta_sol = os.path.join(args.puzzles, f"{nombre}.solucion.txt")
        if os.path.exists(ruta_sol):
            with open(ruta_sol, encoding="utf-8") as f:
                cuerpo_sol = "".join(l for l in f if not l.startswith("#"))
            solucion = Tablero.desde_texto(cuerpo_sol).a_texto().replace("\n", "")

        instancias.append({
            "nombre": nombre,
            "etiqueta": nombre.split("-", 1)[1].replace("-", " ") if "-" in nombre else nombre,
            "celdas": t.a_texto().replace("\n", ""),
            "solucion": solucion,
            "vacias": t.num_vacias(),
            "dificultad": round(dificultad_estimada(t), 2),
            "soluciones": meta.get("soluciones", "?"),
        })

    resultados = {}
    ruta_json = os.path.join(args.resultados, "experimento.json")
    if os.path.exists(ruta_json):
        with open(ruta_json, encoding="utf-8") as f:
            resultados = json.load(f)

    os.makedirs(os.path.dirname(args.salida) or ".", exist_ok=True)
    with open(args.salida, "w", encoding="utf-8") as f:
        f.write("// Generado por scripts/exportar_web.py — no editar a mano.\n")
        f.write("const INSTANCIAS = ")
        json.dump(instancias, f, ensure_ascii=False, indent=2)
        f.write(";\n\nconst RESULTADOS = ")
        json.dump(resultados, f, ensure_ascii=False, indent=2)
        f.write(";\n")

    print(f"{len(instancias)} instancias y "
          f"{len(resultados.get('filas', []))} corridas → {args.salida}")


if __name__ == "__main__":
    main()
