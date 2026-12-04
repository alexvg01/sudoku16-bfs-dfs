#!/usr/bin/env python3
"""Resuelve un Sudoku 16x16 desde la línea de comandos.

    python3 scripts/resolver.py puzzles/04-dificil.txt
    python3 scripts/resolver.py puzzles/04-dificil.txt --algoritmo bfs
    python3 scripts/resolver.py --nuevo 140           # genera y resuelve
    cat mi_puzzle.txt | python3 scripts/resolver.py -

Formato de entrada: 256 símbolos, '.' para celda vacía, '1'-'9' y 'A'-'G'
para los valores 1 a 16. Se ignoran espacios, saltos de línea y las líneas
que empiezan con '#'.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import (  # noqa: E402
    Tablero,
    dificultad_estimada,
    generar_par,
    resolver_bfs,
    resolver_dfs,
)

ALGORITMOS = {
    "bfs":          lambda t, **k: resolver_bfs(t, seleccion="primera", **k),
    "bfs-mrv":      lambda t, **k: resolver_bfs(t, seleccion="mrv", **k),
    "dfs":          lambda t, **k: resolver_dfs(t, seleccion="primera", propagacion=False, **k),
    "dfs-mrv":      lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=False, **k),
    "dfs-mrv-prop": lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=True, **k),
}


def cargar(origen):
    if origen == "-":
        texto = sys.stdin.read()
    else:
        with open(origen, encoding="utf-8") as f:
            texto = f.read()
    texto = "".join(l for l in texto.splitlines(keepends=True) if not l.startswith("#"))
    return Tablero.desde_texto(texto)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("puzzle", nargs="?", help="archivo del puzzle, o '-' para entrada estándar")
    ap.add_argument("--nuevo", type=int, metavar="HUECOS",
                    help="genera una instancia nueva con ese número de celdas vacías")
    ap.add_argument("--semilla", type=int, default=None)
    ap.add_argument("--algoritmo", default="dfs-mrv-prop", choices=sorted(ALGORITMOS))
    ap.add_argument("--max-nodos", type=int, default=1_000_000)
    ap.add_argument("--max-segundos", type=float, default=120.0)
    ap.add_argument("--guardar", metavar="ARCHIVO", help="escribe la solución en un archivo")
    ap.add_argument("--callado", action="store_true", help="solo imprime la solución")
    ap.add_argument("--numeros", action="store_true",
                    help="muestra los valores como números del 1 al 16 en vez de 1-9 y A-G")
    args = ap.parse_args()

    if args.nuevo is not None:
        tablero, solucion_real, logrados = generar_par(
            args.nuevo, semilla=args.semilla, unico=True
        )
        if not args.callado:
            print(f"Instancia nueva: {logrados} celdas vacías "
                  f"(se pidieron {args.nuevo}), solución única")
    elif args.puzzle:
        tablero = cargar(args.puzzle)
        solucion_real = None
    else:
        ap.error("hay que dar un archivo de puzzle o usar --nuevo")

    if not args.callado:
        print(f"\nTablero inicial — {tablero.num_vacias()} celdas vacías de 256 · "
              f"{dificultad_estimada(tablero):.2f} candidatos promedio")
        print(tablero.a_texto(bonito=True, numeros=args.numeros))
        print(f"\nAlgoritmo: {args.algoritmo}")

    extra = {"max_nodos": args.max_nodos, "max_segundos": args.max_segundos,
             "registrar_arbol": False}
    if args.algoritmo.startswith("bfs"):
        extra["max_frontera"] = 250_000

    solucion, m, _ = ALGORITMOS[args.algoritmo](tablero, **extra)

    if solucion is None:
        print(f"\nNo se encontró solución: {m.estado}"
              + (f" ({m.motivo_corte})" if m.motivo_corte else ""), file=sys.stderr)
        print(f"nodos generados: {m.nodos_generados:,} · "
              f"tiempo: {m.segundos:.2f} s", file=sys.stderr)
        return 1

    if args.callado:
        print(solucion.a_texto(numeros=args.numeros))
    else:
        print("\nSolución")
        print(solucion.a_texto(bonito=True, numeros=args.numeros))
        print(f"\n  válida          : {solucion.es_solucion_valida()}")
        if solucion_real is not None:
            print(f"  es la original  : {solucion.celdas == solucion_real.celdas}")
        print(f"  nodos generados : {m.nodos_generados:,}")
        print(f"  nodos expandidos: {m.nodos_expandidos:,}")
        print(f"  pico de frontera: {m.pico_frontera:,}")
        print(f"  memoria mínima  : {m.memoria_pico_legible}")
        print(f"  tiempo          : {m.segundos:.3f} s")

    if args.guardar:
        with open(args.guardar, "w", encoding="utf-8") as f:
            f.write(solucion.a_texto(numeros=args.numeros) + "\n")
        if not args.callado:
            print(f"\nGuardada en {args.guardar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
