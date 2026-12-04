"""Búsqueda en profundidad (DFS) aplicada al Sudoku 16x16.

Implementada como backtracking: se baja por una rama colocando valores y, al
topar con una contradicción, se deshace la última decisión y se prueba la
siguiente. La frontera nunca es más grande que la rama actual, de ahí su
ventaja en memoria frente a BFS.

Se ofrecen tres variantes, que son las que se comparan en el reporte:

* ``seleccion='primera'`` — DFS sin heurística: siempre la primera celda
  vacía en orden de lectura. Es el DFS de libro de texto.
* ``seleccion='mrv'`` — elige la celda con menos candidatos (Minimum
  Remaining Values). Falla temprano, que es justo lo que conviene: si una
  celda tiene un solo candidato, probarla primero evita construir subárboles
  completos que de todos modos iban a morir.
* ``propagacion=True`` — antes de ramificar, llena en cadena todas las celdas
  que tengan un único candidato. Es propagación de restricciones; no cambia
  el resultado, reduce el tamaño del árbol.
"""

import time

from .arbol import ArbolBusqueda, EXPANDIDO, PODADO, SOLUCION
from .metricas import CORTADO, RESUELTO, SIN_SOLUCION, Metricas
from .tablero import N, bits_a_valores, contar_bits


class _Agotado(Exception):
    """Se acabó el presupuesto de nodos o de tiempo."""


def resolver_dfs(
    tablero,
    seleccion="mrv",
    propagacion=False,
    max_nodos=500_000,
    max_segundos=60.0,
    registrar_arbol=True,
    max_nodos_arbol=20_000,
):
    """Resuelve (o intenta resolver) el tablero con DFS y backtracking.

    Devuelve (solucion_o_None, metricas, arbol).
    """
    nombre = f"DFS ({seleccion}{'+prop' if propagacion else ''})"
    arbol = ArbolBusqueda(max_nodos=max_nodos_arbol, activo=registrar_arbol)
    m = Metricas(algoritmo=nombre)

    t = tablero.copia()
    # En DFS la memoria no la marca la frontera sino la profundidad de la
    # rama: una celda por nivel más el tablero único que se va modificando.
    m.bytes_por_estado = 8
    t0 = time.perf_counter()

    def revisar_presupuesto():
        if m.nodos_generados > max_nodos:
            m.motivo_corte = f"más de {max_nodos:,} nodos"
            raise _Agotado
        if time.perf_counter() - t0 > max_segundos:
            m.motivo_corte = f"más de {max_segundos:g} s"
            raise _Agotado

    def elegir_celda():
        """Devuelve (fila, columna, máscara) o None si el tablero está lleno."""
        if seleccion == "mrv":
            return t.celda_mrv()
        pos = t.primera_vacia()
        if pos is None:
            return None
        return (pos[0], pos[1], t.candidatos(pos[0], pos[1]))

    def propagar():
        """Llena en cadena las celdas de un solo candidato.

        Devuelve (asignadas, consistente). `asignadas` es la lista de celdas
        tocadas, en orden, para poder deshacerlas al regresar.
        """
        asignadas = []
        while True:
            forzadas = []
            for r, c in t.celdas_vacias():
                mascara = t.candidatos(r, c)
                cuantos = contar_bits(mascara)
                if cuantos == 0:
                    return asignadas, False          # contradicción
                if cuantos == 1:
                    forzadas.append((r, c, bits_a_valores(mascara)[0]))
            if not forzadas:
                return asignadas, True
            for r, c, v in forzadas:
                if t.valor(r, c):                    # ya la llenó otra forzada
                    continue
                if not t.es_legal(r, c, v):          # dejó de ser legal
                    return asignadas, False
                t.poner(r, c, v)
                asignadas.append((r, c))

    def bajar(id_padre, profundidad):
        """Explora en profundidad desde el estado actual de `t`."""
        revisar_presupuesto()
        m.nodos_expandidos += 1
        m.profundidad_max = max(m.profundidad_max, profundidad)
        arbol.marcar(id_padre, EXPANDIDO)

        asignadas = []
        id_actual = id_padre
        prof_actual = profundidad

        if propagacion:
            asignadas, consistente = propagar()
            # Cada celda forzada es también un nodo del árbol de búsqueda:
            # se encadenan para que el árbol refleje lo que de verdad pasó.
            for r, c in asignadas:
                prof_actual += 1
                m.nodos_generados += 1
                nuevo = arbol.agregar(id_actual, prof_actual, r, c, t.valor(r, c))
                arbol.marcar(id_actual, EXPANDIDO)
                id_actual = nuevo if nuevo is not None else id_actual
            m.profundidad_max = max(m.profundidad_max, prof_actual)
            if not consistente:
                arbol.marcar(id_actual, PODADO)
                for r, c in reversed(asignadas):
                    t.quitar(r, c)
                return None

        objetivo = elegir_celda()

        if objetivo is None:                         # tablero lleno
            if t.es_solucion_valida():
                arbol.marcar(id_actual, SOLUCION)
                return t.copia()
            arbol.marcar(id_actual, PODADO)
            for r, c in reversed(asignadas):
                t.quitar(r, c)
            return None

        fila, columna, mascara = objetivo
        valores = bits_a_valores(mascara)

        if not valores:                              # rama muerta
            arbol.marcar(id_actual, PODADO)
            for r, c in reversed(asignadas):
                t.quitar(r, c)
            return None

        for v in valores:
            m.nodos_generados += 1
            id_hijo = arbol.agregar(id_actual, prof_actual + 1, fila, columna, v)
            t.poner(fila, columna, v)
            encontrada = bajar(id_hijo, prof_actual + 1)
            if encontrada is not None:
                return encontrada
            t.quitar(fila, columna)                  # deshacer: el backtracking
            arbol.marcar(id_hijo, PODADO)

        for r, c in reversed(asignadas):
            t.quitar(r, c)
        return None

    m.nodos_generados = 1
    m.pico_frontera = 0
    try:
        solucion = bajar(arbol.id_raiz, 0)
    except _Agotado:
        m.segundos = time.perf_counter() - t0
        m.estado = CORTADO
        m.pico_frontera = m.profundidad_max
        return None, m, arbol
    except RecursionError:                           # pragma: no cover
        m.segundos = time.perf_counter() - t0
        m.estado = CORTADO
        m.motivo_corte = "límite de recursión"
        m.pico_frontera = m.profundidad_max
        return None, m, arbol

    m.segundos = time.perf_counter() - t0
    # El pico de la frontera de DFS es la rama más profunda que llegó a tener
    # viva, no el total de nodos visitados.
    m.pico_frontera = m.profundidad_max
    m.estado = RESUELTO if solucion is not None else SIN_SOLUCION
    return solucion, m, arbol


# ----------------------------------------------------------------------
# Atajos con nombre, para que los scripts se lean mejor
# ----------------------------------------------------------------------
def dfs_orden_fijo(tablero, **kw):
    """DFS de libro: primera celda vacía, sin heurística."""
    return resolver_dfs(tablero, seleccion="primera", propagacion=False, **kw)


def dfs_mrv(tablero, **kw):
    """DFS con heurística de mínimos valores restantes."""
    return resolver_dfs(tablero, seleccion="mrv", propagacion=False, **kw)


def dfs_mrv_propagacion(tablero, **kw):
    """DFS con MRV más propagación de restricciones."""
    return resolver_dfs(tablero, seleccion="mrv", propagacion=True, **kw)
