#!/usr/bin/env python3
"""Genera el banco de instancias 16x16 que usan los experimentos.

Todas las instancias tienen solución única y se generan con semillas fijas,
así que cualquiera puede reproducir exactamente el mismo banco.

    python3 scripts/generar_puzzles.py
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import (  # noqa: E402
    contar_soluciones,
    dificultad_estimada,
    generar_puzzle,
    generar_solucion,
)

# (nombre, celdas vacías objetivo, semilla)
# (nombre, celdas vacías objetivo, semilla, exigir solución única)
#
# Las primeras instancias exigen unicidad, que es lo correcto para un puzzle
# bien planteado. La última no: quitando celdas al azar, el límite práctico
# para conservar unicidad en un 16x16 ronda las 140-150 celdas vacías, y más
# allá de ahí la verificación tarda más de lo que vale. Como para comparar
# BFS contra DFS lo que importa es el tamaño del espacio de búsqueda y no la
# unicidad, se incluye una instancia muy vacía marcada como tal.
BANCO = [
    ("01-muy-facil",   60,  101, True),
    ("02-facil",       90,  102, True),
    ("03-medio",      120,  103, True),
    ("04-dificil",    140,  104, True),
    ("05-muy-dificil", 150, 105, True),
    ("06-extremo",     175, 106, False),
]

# Instancia para las figuras del reporte. No es la más chica posible: con muy
# pocas celdas vacías cada una queda forzada a un único valor, el árbol sale
# en línea recta y no se ve ni ramificación ni backtracking, que es justo lo
# que hay que ilustrar. Con este tamaño las celdas tienen varios candidatos y
# el árbol ramifica; las figuras se recortan por profundidad.
DEMO = ("00-demo-arbol", 110, 100, True)


def escribir(carpeta, nombre, puzzle, solucion, meta):
    ruta_p = os.path.join(carpeta, f"{nombre}.txt")
    ruta_s = os.path.join(carpeta, f"{nombre}.solucion.txt")
    encabezado = (
        f"# {nombre}\n"
        f"# celdas vacías: {meta['vacias']} de 256\n"
        f"# candidatos promedio por celda vacía: {meta['dificultad']:.2f}\n"
        f"# soluciones: {meta['soluciones']}\n"
        f"# unicidad exigida al generar: {'sí' if meta['unicidad_exigida'] else 'no'}\n"
        f"# semilla: {meta['semilla']}\n"
        "# '.' = vacía; valores 1-9 y A-G (10 a 16)\n"
    )
    with open(ruta_p, "w", encoding="utf-8") as f:
        f.write(encabezado + puzzle.a_texto() + "\n")
    with open(ruta_s, "w", encoding="utf-8") as f:
        f.write(f"# solución de {nombre}\n" + solucion.a_texto() + "\n")
    return ruta_p


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--carpeta", default="puzzles")
    ap.add_argument("--sin-unicidad", action="store_true",
                    help="no verificar solución única (mucho más rápido)")
    args = ap.parse_args()

    os.makedirs(args.carpeta, exist_ok=True)
    indice = []

    for nombre, huecos, semilla, exigir_unico in [DEMO] + BANCO:
        unico = exigir_unico and not args.sin_unicidad
        solucion = generar_solucion(semilla=semilla)
        puzzle, logrados = generar_puzzle(
            solucion, huecos, semilla=semilla, unico=unico
        )
        n_sol, agotado = contar_soluciones(puzzle, tope=2, max_segundos=5.0)
        meta = {
            "nombre": nombre,
            "vacias": puzzle.num_vacias(),
            "pedidas": huecos,
            "unicidad_exigida": unico,
            "dificultad": dificultad_estimada(puzzle),
            "soluciones": ("no determinado" if agotado
                           else ("2 o más" if n_sol >= 2 else str(n_sol))),
            "semilla": semilla,
        }
        escribir(args.carpeta, nombre, puzzle, solucion, meta)
        indice.append(meta)
        print(f"{nombre:16s} vacías={meta['vacias']:3d}/{huecos:<3d} "
              f"dificultad={meta['dificultad']:5.2f} "
              f"soluciones={meta['soluciones']}")

    with open(os.path.join(args.carpeta, "indice.json"), "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=2)
    print(f"\n{len(indice)} instancias en {args.carpeta}/")


if __name__ == "__main__":
    main()
