#!/usr/bin/env python3
"""Genera el árbol de búsqueda de una corrida y lo exporta.

Cubre dos puntos del enunciado: «Árbol de búsqueda según estrategia
seleccionada» y «Generar el árbol (o lista nodo)».

Produce tres archivos por corrida:
  * .csv  — la lista de nodos completa (id, padre, celda, valor, estado)
  * .dot  — el árbol en formato Graphviz
  * .png  — el árbol dibujado, si Graphviz está instalado

Ejemplos:
    python3 scripts/exportar_arbol.py puzzles/00-demo-arbol.txt --algoritmo dfs-mrv
    python3 scripts/exportar_arbol.py puzzles/00-demo-arbol.txt --algoritmo bfs --profundidad 4
"""

import argparse
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import Tablero, resolver_bfs, resolver_dfs  # noqa: E402

ALGORITMOS = {
    "bfs":           lambda t, **k: resolver_bfs(t, seleccion="primera", **k),
    "bfs-mrv":       lambda t, **k: resolver_bfs(t, seleccion="mrv", **k),
    "dfs":           lambda t, **k: resolver_dfs(t, seleccion="primera", propagacion=False, **k),
    "dfs-mrv":       lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=False, **k),
    "dfs-mrv-prop":  lambda t, **k: resolver_dfs(t, seleccion="mrv", propagacion=True, **k),
}

ETIQUETAS = {
    "bfs": "BFS, primera celda vacía",
    "bfs-mrv": "BFS con MRV",
    "dfs": "DFS, primera celda vacía",
    "dfs-mrv": "DFS con MRV",
    "dfs-mrv-prop": "DFS con MRV y propagación",
}


def renderizar(ruta_dot, formato="png"):
    """Llama a Graphviz si está disponible. Devuelve la ruta o None."""
    if shutil.which("dot") is None:
        return None
    salida = os.path.splitext(ruta_dot)[0] + "." + formato
    try:
        subprocess.run(
            ["dot", f"-T{formato}", ruta_dot, "-o", salida],
            check=True, capture_output=True, timeout=120,
        )
        return salida
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:  # pragma: no cover
        print(f"  aviso: Graphviz falló ({e.__class__.__name__})", file=sys.stderr)
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("puzzle", help="archivo del puzzle")
    ap.add_argument("--algoritmo", default="dfs-mrv", choices=sorted(ALGORITMOS))
    ap.add_argument("--salida", default="resultados/arboles")
    ap.add_argument("--profundidad", type=int, default=None,
                    help="profundidad máxima a dibujar")
    ap.add_argument("--max-dibujo", type=int, default=400,
                    help="máximo de nodos en la imagen")
    ap.add_argument("--max-registro", type=int, default=50_000,
                    help="máximo de nodos a registrar en el CSV")
    ap.add_argument("--max-nodos", type=int, default=300_000)
    ap.add_argument("--max-segundos", type=float, default=60.0)
    ap.add_argument("--formato", default="png", choices=["png", "svg", "pdf"])
    ap.add_argument("--mostrar-orden", action="store_true",
                    help="numera los nodos por orden de visita; comparar dos "
                         "corridas así es lo que hace visible la diferencia "
                         "entre BFS y DFS, que recorren el mismo árbol")
    args = ap.parse_args()

    with open(args.puzzle, encoding="utf-8") as f:
        texto = "".join(l for l in f if not l.startswith("#"))
    tablero = Tablero.desde_texto(texto)

    base = os.path.splitext(os.path.basename(args.puzzle))[0]
    os.makedirs(args.salida, exist_ok=True)

    print(f"Puzzle {base}: {tablero.num_vacias()} celdas vacías")
    print(f"Algoritmo: {ETIQUETAS[args.algoritmo]}")

    extra = {"max_nodos": args.max_nodos, "max_segundos": args.max_segundos,
             "max_nodos_arbol": args.max_registro}
    if args.algoritmo.startswith("bfs"):
        extra["max_frontera"] = 200_000

    solucion, m, arbol = ALGORITMOS[args.algoritmo](tablero, **extra)

    print(f"Resultado: {m.estado}"
          + (f" ({m.motivo_corte})" if m.motivo_corte else ""))
    print(f"  nodos generados : {m.nodos_generados:,}")
    print(f"  nodos expandidos: {m.nodos_expandidos:,}")
    print(f"  pico de frontera: {m.pico_frontera:,}")
    print(f"  profundidad máx.: {m.profundidad_max}")
    print(f"  tiempo          : {m.segundos:.3f} s")
    if solucion is not None:
        print(f"  solución válida : {solucion.es_solucion_valida()}")

    prefijo = os.path.join(args.salida, f"{base}--{args.algoritmo}")

    ruta_csv = arbol.a_csv(prefijo + ".csv")
    print(f"\nLista de nodos : {ruta_csv}  ({len(arbol):,} registrados"
          + (", truncada" if arbol.truncado else "") + ")")

    titulo = f"{base} · {ETIQUETAS[args.algoritmo]} · {m.estado}"
    ruta_dot = arbol.a_dot(prefijo + ".dot",
                           max_profundidad=args.profundidad,
                           max_nodos_dibujo=args.max_dibujo,
                           titulo=titulo,
                           mostrar_orden=args.mostrar_orden)
    print(f"Árbol (DOT)    : {ruta_dot}")

    img = renderizar(ruta_dot, args.formato)
    if img:
        print(f"Árbol (imagen) : {img}")
    else:
        print("Árbol (imagen) : Graphviz no disponible; usa el .dot")

    if solucion is not None:
        ruta_sol = prefijo + ".solucion.txt"
        with open(ruta_sol, "w", encoding="utf-8") as f:
            f.write(solucion.a_texto(bonito=True) + "\n")
        print(f"Solución       : {ruta_sol}")


if __name__ == "__main__":
    main()
