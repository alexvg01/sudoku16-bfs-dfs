"""Métricas de una corrida y utilidades para reportarlas."""

from dataclasses import dataclass, field, asdict

# Resultados posibles de una búsqueda
RESUELTO = "resuelto"
SIN_SOLUCION = "sin solución"
CORTADO = "cortado"          # se agotó el presupuesto de nodos, tiempo o memoria


@dataclass
class Metricas:
    """Lo que se mide de una corrida.

    La distinción entre generados y expandidos importa: BFS genera muchísimos
    nodos que nunca llega a expandir porque se queda sin presupuesto antes.
    Reportar solo uno de los dos da una idea equivocada del esfuerzo.

    `pico_frontera` es el dato que separa de verdad a los dos algoritmos: es
    cuántos estados tuvo que sostener en memoria al mismo tiempo. En DFS vale
    a lo más la profundidad del árbol; en BFS crece con el nivel.
    """

    algoritmo: str
    estado: str = CORTADO
    nodos_generados: int = 0
    nodos_expandidos: int = 0
    pico_frontera: int = 0
    profundidad_max: int = 0
    segundos: float = 0.0
    bytes_por_estado: int = 0
    motivo_corte: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def memoria_pico_bytes(self):
        """Cota baja de la memoria usada por la frontera."""
        return self.pico_frontera * self.bytes_por_estado

    @property
    def memoria_pico_legible(self):
        b = self.memoria_pico_bytes
        for unidad, corte in (("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)):
            if b >= corte:
                return f"{b / corte:,.1f} {unidad}"
        return f"{b:,} B"

    @property
    def nodos_por_segundo(self):
        return self.nodos_generados / self.segundos if self.segundos > 0 else 0.0

    def como_dict(self):
        d = asdict(self)
        d["memoria_pico_bytes"] = self.memoria_pico_bytes
        d["memoria_pico_legible"] = self.memoria_pico_legible
        d["nodos_por_segundo"] = round(self.nodos_por_segundo, 1)
        return d

    def linea(self):
        """Una línea compacta para la consola."""
        estado = self.estado if not self.motivo_corte else f"{self.estado} ({self.motivo_corte})"
        return (
            f"{self.algoritmo:<22} {estado:<22} "
            f"gen={self.nodos_generados:>10,}  exp={self.nodos_expandidos:>10,}  "
            f"pico={self.pico_frontera:>9,}  mem≥{self.memoria_pico_legible:>10}  "
            f"{self.segundos:>7.2f}s"
        )


CABECERA = (
    f"{'algoritmo':<22} {'estado':<22} "
    f"{'generados':>14}  {'expandidos':>14}  {'pico frontera':>14}  "
    f"{'memoria mín.':>14}  {'tiempo':>8}"
)


def tabla(lista_metricas):
    """Arma una tabla de texto con varias corridas."""
    filas = [CABECERA, "-" * len(CABECERA)]
    for m in lista_metricas:
        filas.append(m.linea())
    return "\n".join(filas)


def tabla_markdown(lista_metricas):
    """La misma tabla en Markdown, para pegarla en el README."""
    enc = ("| Algoritmo | Estado | Nodos generados | Nodos expandidos | "
           "Pico de frontera | Memoria mínima | Tiempo |")
    sep = "|---|---|---:|---:|---:|---:|---:|"
    filas = [enc, sep]
    for m in lista_metricas:
        estado = m.estado if not m.motivo_corte else f"{m.estado} ({m.motivo_corte})"
        filas.append(
            f"| {m.algoritmo} | {estado} | {m.nodos_generados:,} | "
            f"{m.nodos_expandidos:,} | {m.pico_frontera:,} | "
            f"{m.memoria_pico_legible} | {m.segundos:.2f} s |"
        )
    return "\n".join(filas)
