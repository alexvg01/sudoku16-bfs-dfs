"""Registro y exportación del árbol de búsqueda.

Cubre el punto «Generar el árbol (o lista nodo)» del enunciado.

Cada nodo guarda de dónde viene y qué decisión representa: "en la celda
(f,c) puse el valor v". El estado del tablero no se almacena, porque se
reconstruye siguiendo la cadena de padres hasta la raíz; guardar 256 celdas
por nodo haría inviable registrar árboles grandes.

El árbol completo de un 16x16 difícil tiene cientos de miles de nodos y no
se puede dibujar. Por eso el registro acepta un tope y la exportación a
imagen acepta un corte por profundidad: para la figura del reporte se usa
una instancia chica, y para las corridas grandes se exporta la lista de
nodos en CSV.
"""

import csv
import html

from .tablero import ALFABETO

# Estados posibles de un nodo
GENERADO = "generado"     # creado y puesto en la frontera
EXPANDIDO = "expandido"   # se sacó de la frontera y se generaron sus hijos
PODADO = "podado"         # rama muerta: sin candidatos o descartada
SOLUCION = "solucion"     # tablero completo y válido

COLORES = {
    GENERADO: "#F1EFE8",
    EXPANDIDO: "#E6F1FB",
    PODADO: "#FCEBEB",
    SOLUCION: "#EAF3DE",
}
BORDES = {
    GENERADO: "#888780",
    EXPANDIDO: "#185FA5",
    PODADO: "#A32D2D",
    SOLUCION: "#3B6D11",
}


class Nodo:
    """Una decisión en el árbol: poner `valor` en la celda (fila, columna)."""

    __slots__ = ("id", "padre", "profundidad", "fila", "columna", "valor", "estado", "orden")

    def __init__(self, id_, padre, profundidad, fila, columna, valor, orden):
        self.id = id_
        self.padre = padre
        self.profundidad = profundidad
        self.fila = fila
        self.columna = columna
        self.valor = valor
        self.estado = GENERADO
        self.orden = orden          # en qué momento se generó

    @property
    def etiqueta(self):
        if self.padre is None:
            return "inicio"
        return f"({self.fila},{self.columna})={ALFABETO[self.valor - 1]}"

    def como_fila(self):
        return {
            "id": self.id,
            "padre": "" if self.padre is None else self.padre,
            "profundidad": self.profundidad,
            "fila": "" if self.padre is None else self.fila,
            "columna": "" if self.padre is None else self.columna,
            "valor": "" if self.padre is None else self.valor,
            "simbolo": "" if self.padre is None else ALFABETO[self.valor - 1],
            "estado": self.estado,
            "orden": self.orden,
        }


class ArbolBusqueda:
    """Acumula los nodos que va visitando un algoritmo de búsqueda.

    Con `max_nodos` se limita cuántos se guardan: el conteo de métricas sigue
    siendo exacto (lo lleva el solucionador), lo que se trunca es el registro.
    """

    def __init__(self, max_nodos=20_000, activo=True):
        self.activo = activo
        self.max_nodos = max_nodos
        self.nodos = []
        self.truncado = False
        self._siguiente = 0
        self.id_raiz = None
        if activo:
            self.id_raiz = self._crear(None, 0, -1, -1, 0)

    # ------------------------------------------------------------------
    def _crear(self, padre, profundidad, fila, columna, valor):
        id_ = self._siguiente
        self._siguiente += 1
        self.nodos.append(Nodo(id_, padre, profundidad, fila, columna, valor, id_))
        return id_

    def agregar(self, padre, profundidad, fila, columna, valor):
        """Registra un nodo hijo. Devuelve su id, o None si ya se truncó."""
        if not self.activo:
            return None
        if len(self.nodos) >= self.max_nodos:
            self.truncado = True
            return None
        return self._crear(padre, profundidad, fila, columna, valor)

    def marcar(self, id_nodo, estado):
        if not self.activo or id_nodo is None:
            return
        if 0 <= id_nodo < len(self.nodos):
            self.nodos[id_nodo].estado = estado

    def camino_hasta(self, id_nodo):
        """Lista de decisiones desde la raíz hasta el nodo dado."""
        camino = []
        while id_nodo is not None:
            n = self.nodos[id_nodo]
            if n.padre is not None:
                camino.append((n.fila, n.columna, n.valor))
            id_nodo = n.padre
        camino.reverse()
        return camino

    # ------------------------------------------------------------------
    # Exportación
    # ------------------------------------------------------------------
    def a_csv(self, ruta):
        """Escribe la lista de nodos. Es la «lista nodo» que pide el enunciado."""
        campos = ["id", "padre", "profundidad", "fila", "columna", "valor",
                  "simbolo", "estado", "orden"]
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=campos)
            escritor.writeheader()
            for n in self.nodos:
                escritor.writerow(n.como_fila())
        return ruta

    def a_dot(self, ruta, max_profundidad=None, max_nodos_dibujo=400, titulo=None,
              mostrar_orden=False):
        """Escribe el árbol en formato DOT para renderizarlo con Graphviz.

        Un árbol de miles de nodos no se puede leer en una hoja, así que se
        recorta por profundidad y por número de nodos. El recorte se anota en
        el pie de la figura para no dar una impresión falsa del tamaño real.

        Con `mostrar_orden` cada nodo lleva el número de visita. Es la forma
        de ver la diferencia real entre los dos algoritmos: BFS y DFS
        recorren exactamente el mismo árbol, lo que cambia es el orden en que
        lo visitan. Comparar dos figuras numeradas lo deja claro de
        inmediato; comparar la forma de los árboles no, porque es la misma.
        """
        visibles = []
        for n in self.nodos:
            if max_profundidad is not None and n.profundidad > max_profundidad:
                continue
            visibles.append(n)
            if len(visibles) >= max_nodos_dibujo:
                break
        ids_visibles = {n.id for n in visibles}

        lineas = ["digraph arbol {"]
        lineas.append('  graph [rankdir=TB, fontname="Helvetica", bgcolor="white"];')
        lineas.append('  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=10, penwidth=0.8];')
        lineas.append('  edge [color="#888780", penwidth=0.8, arrowsize=0.6];')

        pie = []
        if titulo:
            pie.append(titulo)
        if len(visibles) < len(self.nodos) or self.truncado:
            total = f"{len(self.nodos)}+" if self.truncado else str(len(self.nodos))
            pie.append(f"se muestran {len(visibles)} de {total} nodos registrados")
        if max_profundidad is not None:
            pie.append(f"corte en profundidad {max_profundidad}")
        if pie:
            texto = html.escape(" · ".join(pie))
            lineas.append(f'  label="{texto}";')
            lineas.append('  labelloc="b"; fontsize=11; fontcolor="#5F5E5A";')

        orden_visible = {}
        if mostrar_orden:
            for i, n in enumerate(sorted(visibles, key=lambda x: x.orden), start=1):
                orden_visible[n.id] = i

        for n in visibles:
            etiqueta = html.escape(n.etiqueta)
            if mostrar_orden:
                etiqueta = f"{orden_visible[n.id]}\\n{etiqueta}"
            relleno = COLORES.get(n.estado, "#F1EFE8")
            borde = BORDES.get(n.estado, "#888780")
            forma = "ellipse" if n.padre is None else "box"
            lineas.append(
                f'  n{n.id} [label="{etiqueta}", fillcolor="{relleno}", '
                f'color="{borde}", shape={forma}];'
            )
        for n in visibles:
            if n.padre is not None and n.padre in ids_visibles:
                lineas.append(f"  n{n.padre} -> n{n.id};")
        lineas.append("}")

        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        return ruta

    # ------------------------------------------------------------------
    def resumen(self):
        conteo = {}
        for n in self.nodos:
            conteo[n.estado] = conteo.get(n.estado, 0) + 1
        return {
            "registrados": len(self.nodos),
            "truncado": self.truncado,
            "por_estado": conteo,
            "profundidad_max": max((n.profundidad for n in self.nodos), default=0),
        }

    def __len__(self):
        return len(self.nodos)
