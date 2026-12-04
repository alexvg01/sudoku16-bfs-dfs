"""Búsqueda en amplitud (BFS) aplicada al Sudoku 16x16.

La frontera es una cola FIFO. El algoritmo agota por completo un nivel antes
de pasar al siguiente, así que para sostener el nivel k necesita tener en
memoria todos sus estados al mismo tiempo. Ahí está su problema en este
dominio: cada estado es un tablero de 256 celdas y los niveles crecen rápido.

Dos observaciones sobre el modelado:

1. El espacio de búsqueda es un árbol, no un grafo. La celda que se llena se
   decide a partir del tablero (la primera vacía, o la de menos candidatos),
   así que cada estado tiene un único camino desde la raíz y no hacen falta
   listas de visitados ni detección de ciclos.

2. Todas las soluciones están exactamente a la misma profundidad: el número
   de celdas vacías del puzzle inicial. Por eso BFS no puede encontrar una
   solución "más corta" que DFS; su garantía de optimalidad no aporta nada
   aquí, y lo único que queda de ella es el costo en memoria.

Las corridas van acotadas por nodos, tamaño de frontera y tiempo. Sin esos
topes el proceso se queda sin memoria en instancias difíciles.
"""

import sys
import time
from collections import deque

from .arbol import ArbolBusqueda, EXPANDIDO, PODADO, SOLUCION
from .metricas import CORTADO, RESUELTO, SIN_SOLUCION, Metricas
from .tablero import Tablero, bits_a_valores


def _bytes_por_estado(clave):
    """Tamaño de un estado en la frontera. Cota baja: ignora la sobrecarga
    de la propia cola y de los identificadores de nodo."""
    return sys.getsizeof(clave)


def resolver_bfs(
    tablero,
    seleccion="primera",
    max_nodos=500_000,
    max_frontera=200_000,
    max_segundos=60.0,
    registrar_arbol=True,
    max_nodos_arbol=20_000,
):
    """Resuelve (o intenta resolver) el tablero con BFS.

    seleccion: 'primera' usa la primera celda vacía en orden de lectura;
               'mrv' usa la celda con menos candidatos.

    Devuelve (solucion_o_None, metricas, arbol).
    """
    arbol = ArbolBusqueda(max_nodos=max_nodos_arbol, activo=registrar_arbol)
    m = Metricas(algoritmo=f"BFS ({seleccion})")

    inicial = tablero.copia()
    clave_inicial = inicial.clave()
    m.bytes_por_estado = _bytes_por_estado(clave_inicial)

    if inicial.esta_completo():
        m.estado = RESUELTO if inicial.es_solucion_valida() else SIN_SOLUCION
        return (inicial if m.estado == RESUELTO else None), m, arbol

    frontera = deque([(clave_inicial, arbol.id_raiz, 0)])
    m.pico_frontera = 1
    m.nodos_generados = 1

    t0 = time.perf_counter()

    while frontera:
        # --- topes de seguridad -------------------------------------
        transcurrido = time.perf_counter() - t0
        if transcurrido > max_segundos:
            m.motivo_corte = f"más de {max_segundos:g} s"
            break
        if m.nodos_generados > max_nodos:
            m.motivo_corte = f"más de {max_nodos:,} nodos"
            break
        if len(frontera) > max_frontera:
            m.pico_frontera = max(m.pico_frontera, len(frontera))
            m.motivo_corte = f"frontera mayor a {max_frontera:,}"
            break

        clave, id_padre, profundidad = frontera.popleft()
        m.nodos_expandidos += 1
        m.profundidad_max = max(m.profundidad_max, profundidad)
        arbol.marcar(id_padre, EXPANDIDO)

        # Reconstruir el tablero desde la clave. BFS paga esto en cada
        # expansión porque guardar el objeto completo multiplicaría la
        # memoria de la frontera.
        t = Tablero(clave)

        if seleccion == "mrv":
            objetivo = t.celda_mrv()
            if objetivo is None:
                fila = columna = None
                mascara = 0
            else:
                fila, columna, mascara = objetivo
        else:
            pos = t.primera_vacia()
            if pos is None:
                fila = columna = None
                mascara = 0
            else:
                fila, columna = pos
                mascara = t.candidatos(fila, columna)

        if fila is None:                      # tablero lleno: es solución
            arbol.marcar(id_padre, SOLUCION)
            m.estado = RESUELTO
            m.segundos = time.perf_counter() - t0
            return t, m, arbol

        valores = bits_a_valores(mascara)
        if not valores:                       # rama muerta
            arbol.marcar(id_padre, PODADO)
            continue

        for v in valores:
            t.poner(fila, columna, v)
            hijo = t.clave()
            t.quitar(fila, columna)

            m.nodos_generados += 1
            id_hijo = arbol.agregar(id_padre, profundidad + 1, fila, columna, v)

            # Prueba de meta temprana: si al colocar este valor el tablero
            # quedó lleno, ya es solución y no hace falta generar otro nivel.
            if len(hijo) - hijo.count(0) == len(hijo):
                sol = Tablero(hijo)
                if sol.es_solucion_valida():
                    arbol.marcar(id_hijo, SOLUCION)
                    m.profundidad_max = max(m.profundidad_max, profundidad + 1)
                    m.pico_frontera = max(m.pico_frontera, len(frontera))
                    m.estado = RESUELTO
                    m.segundos = time.perf_counter() - t0
                    return sol, m, arbol

            frontera.append((hijo, id_hijo, profundidad + 1))

        m.pico_frontera = max(m.pico_frontera, len(frontera))

    m.segundos = time.perf_counter() - t0
    if not m.motivo_corte and not frontera:
        m.estado = SIN_SOLUCION
    else:
        m.estado = CORTADO
    return None, m, arbol
