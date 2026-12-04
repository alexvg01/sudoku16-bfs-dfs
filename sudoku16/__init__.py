"""Solucionador de Sudoku 16x16 con BFS y DFS.

Tarea 8 — Sistemas Inteligentes, FES Acatlán (UNAM).
"""

from .tablero import N, B, Tablero, ALFABETO
from .generador import (
    generar_solucion,
    generar_puzzle,
    generar_par,
    contar_soluciones,
    dificultad_estimada,
)
from .arbol import ArbolBusqueda
from .metricas import Metricas, tabla, tabla_markdown, RESUELTO, CORTADO, SIN_SOLUCION
from .bfs import resolver_bfs
from .dfs import resolver_dfs, dfs_orden_fijo, dfs_mrv, dfs_mrv_propagacion

__all__ = [
    "N", "B", "Tablero", "ALFABETO",
    "generar_solucion", "generar_puzzle", "generar_par",
    "contar_soluciones", "dificultad_estimada",
    "ArbolBusqueda", "Metricas", "tabla", "tabla_markdown",
    "RESUELTO", "CORTADO", "SIN_SOLUCION",
    "resolver_bfs", "resolver_dfs",
    "dfs_orden_fijo", "dfs_mrv", "dfs_mrv_propagacion",
]

__version__ = "1.0.0"
