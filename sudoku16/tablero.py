"""Representación de un Sudoku de 16x16.

El tablero se guarda como una lista plana de 256 enteros, donde 0 significa
celda vacía y 1..16 son los valores posibles.

Para saber qué valores caben en una celda no se recorren fila, columna y caja
cada vez: se mantienen tres arreglos de máscaras de bits que se actualizan al
poner o quitar un valor. El bit i-1 encendido significa "el valor i ya está
usado". Así, obtener los candidatos de una celda es una sola operación de bits
en lugar de ~48 comparaciones, que es lo que domina el costo de la búsqueda.

Notación de texto: '.' para celda vacía, '1'-'9' para los valores 1 a 9 y
'A'-'G' para los valores 10 a 16.
"""

N = 16          # lado del tablero
B = 4           # lado de cada caja (B*B = N)
TODOS = (1 << N) - 1   # máscara con los 16 valores disponibles

ALFABETO = "123456789ABCDEFG"
assert len(ALFABETO) == N


def indice(fila, columna):
    """Posición en la lista plana de la celda (fila, columna)."""
    return fila * N + columna


def caja_de(fila, columna):
    """Número de caja (0..15) al que pertenece la celda."""
    return (fila // B) * B + (columna // B)


def bits_a_valores(mascara):
    """Convierte una máscara de bits en la lista de valores que representa."""
    return [v for v in range(1, N + 1) if mascara >> (v - 1) & 1]


def contar_bits(mascara):
    """Cuántos valores hay encendidos en la máscara."""
    return bin(mascara).count("1")


class Tablero:
    """Un Sudoku de 16x16 con seguimiento incremental de candidatos."""

    __slots__ = ("celdas", "_filas", "_cols", "_cajas")

    def __init__(self, celdas=None):
        self.celdas = [0] * (N * N) if celdas is None else list(celdas)
        if len(self.celdas) != N * N:
            raise ValueError(f"se esperaban {N * N} celdas, llegaron {len(self.celdas)}")
        # Máscaras de valores YA USADOS en cada fila, columna y caja.
        self._filas = [0] * N
        self._cols = [0] * N
        self._cajas = [0] * N
        self._reconstruir_mascaras()

    # ------------------------------------------------------------------
    # Construcción y copia
    # ------------------------------------------------------------------
    def _reconstruir_mascaras(self):
        """Recalcula las tres máscaras a partir de las celdas ocupadas."""
        self._filas = [0] * N
        self._cols = [0] * N
        self._cajas = [0] * N
        for r in range(N):
            for c in range(N):
                v = self.celdas[indice(r, c)]
                if v:
                    bit = 1 << (v - 1)
                    if self._filas[r] & bit or self._cols[c] & bit or self._cajas[caja_de(r, c)] & bit:
                        raise ValueError(f"el tablero inicial repite el valor {v} en ({r},{c})")
                    self._filas[r] |= bit
                    self._cols[c] |= bit
                    self._cajas[caja_de(r, c)] |= bit

    def copia(self):
        """Copia independiente del tablero (reutiliza las máscaras ya calculadas)."""
        otro = Tablero.__new__(Tablero)
        otro.celdas = list(self.celdas)
        otro._filas = list(self._filas)
        otro._cols = list(self._cols)
        otro._cajas = list(self._cajas)
        return otro

    # ------------------------------------------------------------------
    # Consulta
    # ------------------------------------------------------------------
    def valor(self, fila, columna):
        return self.celdas[indice(fila, columna)]

    def candidatos(self, fila, columna):
        """Máscara de bits con los valores que caben en la celda."""
        usados = self._filas[fila] | self._cols[columna] | self._cajas[caja_de(fila, columna)]
        return TODOS & ~usados

    def es_legal(self, fila, columna, valor):
        """¿Se puede poner ese valor sin romper ninguna restricción?"""
        return bool(self.candidatos(fila, columna) >> (valor - 1) & 1)

    def celdas_vacias(self):
        """Lista de coordenadas (fila, columna) que siguen vacías."""
        return [(i // N, i % N) for i, v in enumerate(self.celdas) if v == 0]

    def num_vacias(self):
        return self.celdas.count(0)

    def esta_completo(self):
        return 0 not in self.celdas

    def primera_vacia(self):
        """Primera celda vacía en orden de lectura, o None si ya está lleno.

        Es el criterio de selección que usa el DFS sin heurística.
        """
        try:
            i = self.celdas.index(0)
        except ValueError:
            return None
        return (i // N, i % N)

    def celda_mrv(self):
        """Celda vacía con menos candidatos (heurística MRV).

        Devuelve (fila, columna, máscara de candidatos) o None si está lleno.
        Si alguna celda vacía se queda sin candidatos devuelve esa celda con
        máscara 0, lo que permite cortar la rama de inmediato.
        """
        mejor = None
        menos = N + 1
        for i, v in enumerate(self.celdas):
            if v:
                continue
            r, c = i // N, i % N
            m = self.candidatos(r, c)
            n = contar_bits(m)
            if n < menos:
                menos, mejor = n, (r, c, m)
                if n <= 1:      # 0 = rama muerta, 1 = forzada; no hay nada mejor
                    break
        return mejor

    # ------------------------------------------------------------------
    # Modificación
    # ------------------------------------------------------------------
    def poner(self, fila, columna, valor):
        """Coloca un valor y actualiza las tres máscaras."""
        bit = 1 << (valor - 1)
        self.celdas[indice(fila, columna)] = valor
        self._filas[fila] |= bit
        self._cols[columna] |= bit
        self._cajas[caja_de(fila, columna)] |= bit

    def quitar(self, fila, columna):
        """Vacía una celda y revierte las máscaras (el deshacer del backtracking)."""
        v = self.celdas[indice(fila, columna)]
        if not v:
            return
        bit = ~(1 << (v - 1))
        self.celdas[indice(fila, columna)] = 0
        self._filas[fila] &= bit
        self._cols[columna] &= bit
        self._cajas[caja_de(fila, columna)] &= bit

    # ------------------------------------------------------------------
    # Validación
    # ------------------------------------------------------------------
    def es_solucion_valida(self):
        """¿Está lleno y cumple las tres restricciones del Sudoku?"""
        if not self.esta_completo():
            return False
        for r in range(N):
            if len({self.valor(r, c) for c in range(N)}) != N:
                return False
        for c in range(N):
            if len({self.valor(r, c) for r in range(N)}) != N:
                return False
        for br in range(0, N, B):
            for bc in range(0, N, B):
                vistos = {self.valor(br + i, bc + j) for i in range(B) for j in range(B)}
                if len(vistos) != N:
                    return False
        return True

    # ------------------------------------------------------------------
    # Texto
    # ------------------------------------------------------------------
    @classmethod
    def desde_texto(cls, texto):
        """Lee un tablero en cualquiera de las dos notaciones.

        Acepta la compacta con letras ('9F.C8…') y la numérica con los
        valores del 1 al 16 separados por espacios o comas ('9 15 . 12 8 …').
        Cuál es se detecta sola: si el texto se parte en exactamente 256
        piezas que son números del 0 al 16 o un punto, se lee como numérica;
        si no, se lee símbolo por símbolo. En ambos casos se ignoran los
        bordes '|', '-' y '+'.
        """
        sin_bordes = texto.upper().replace("|", " ").replace("+", " ")

        # --- intento 1: notación numérica ---
        piezas = sin_bordes.replace(",", " ").replace("-", " ").split()
        if len(piezas) == N * N:
            celdas = []
            for p in piezas:
                if p in (".", "_", "0", "00"):
                    celdas.append(0)
                elif p.isdigit() and 1 <= int(p) <= N:
                    celdas.append(int(p))
                else:
                    celdas = None
                    break
            if celdas is not None:
                return cls(celdas)

        # --- intento 2: notación compacta con letras ---
        limpio = [ch for ch in sin_bordes if ch not in " \t\n\r-"]
        if len(limpio) != N * N:
            raise ValueError(
                f"se esperaban {N * N} símbolos y llegaron {len(limpio)}; "
                f"usa la notación compacta ('.' y 1-9, A-G) o los números "
                f"del 1 al 16 separados por espacios"
            )
        celdas = []
        for ch in limpio:
            if ch in ".0_":
                celdas.append(0)
            elif ch in ALFABETO:
                celdas.append(ALFABETO.index(ch) + 1)
            else:
                raise ValueError(f"símbolo no reconocido: {ch!r}")
        return cls(celdas)

    def a_texto(self, bonito=False, numeros=False):
        """Serializa el tablero.

        bonito=True dibuja los bordes de las cajas.

        numeros=True escribe los valores como números del 1 al 16 en vez de
        la notación compacta con letras. Es solo presentación: internamente
        los valores siempre son enteros, y la notación compacta existe para
        que un tablero quepa en 16 líneas sin separadores ni ambigüedad.
        """
        if numeros:
            ancho = 2
            simbolo = lambda v: " ." if v == 0 else f"{v:2d}"
        else:
            ancho = 1
            simbolo = lambda v: "." if v == 0 else ALFABETO[v - 1]

        # Sin bordes: compacto con letras, separado por espacios con números
        # (dos dígitos pegados serían ambiguos).
        if not bonito:
            union = " " if numeros else ""
            return "\n".join(
                union.join(simbolo(self.valor(r, c)) for c in range(N))
                for r in range(N)
            )

        ancho_caja = B * ancho + (B - 1)          # B celdas y B-1 espacios
        sep = "+" + "+".join(["-" * (ancho_caja + 2)] * B) + "+"
        lineas = [sep]
        for r in range(N):
            partes = [
                " ".join(simbolo(self.valor(r, c)) for c in range(bc, bc + B))
                for bc in range(0, N, B)
            ]
            lineas.append("| " + " | ".join(partes) + " |")
            if r % B == B - 1:
                lineas.append(sep)
        return "\n".join(lineas)

    def clave(self):
        """Representación inmutable, para usar el estado como clave de conjunto."""
        return tuple(self.celdas)

    def __str__(self):
        return self.a_texto(bonito=True)

    def __repr__(self):
        return f"<Tablero {N}x{N} con {self.num_vacias()} celdas vacías>"
