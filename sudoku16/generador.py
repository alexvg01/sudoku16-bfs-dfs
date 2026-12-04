"""Generación de Sudokus 16x16.

Cubre el punto «Nueva solución Sudoku» del enunciado: construye rejillas
16x16 completas y válidas, y a partir de ellas fabrica puzzles quitando
celdas.

Un puzzle bien planteado tiene solución única. Verificarlo cuesta: hay que
contar soluciones, no solo encontrar una. Por eso `generar_puzzle` admite
`unico=False` cuando lo que se quiere es nada más una instancia de prueba.
"""

import random
import time

from .tablero import N, Tablero, bits_a_valores, contar_bits


def generar_solucion(semilla=None, max_nodos_intento=20_000, max_reinicios=200):
    """Construye una rejilla 16x16 completa y válida.

    Usa backtracking con MRV y orden aleatorio de valores, con reinicios
    aleatorios.

    Los reinicios no son un adorno. El backtracking aleatorizado tiene una
    patología conocida: para ciertas semillas la búsqueda entra temprano a un
    subárbol enorme sin solución y tarda minutos en salir, mientras que la
    inmensa mayoría de las semillas terminan en milisegundos. En vez de
    esperar a que salga, se corta el intento al pasar `max_nodos_intento` y
    se vuelve a empezar con otro orden. La distribución del tiempo de
    ejecución tiene cola larga, y reiniciar la corta.
    """
    base = random.Random(semilla).getrandbits(32)

    for intento in range(max_reinicios):
        rnd = random.Random(base + intento)
        t = Tablero()
        nodos = 0

        def rellenar():
            nonlocal nodos
            nodos += 1
            if nodos > max_nodos_intento:
                raise _Reiniciar
            objetivo = t.celda_mrv()
            if objetivo is None:
                return True
            r, c, mascara = objetivo
            if mascara == 0:
                return False
            valores = bits_a_valores(mascara)
            rnd.shuffle(valores)
            for v in valores:
                t.poner(r, c, v)
                if rellenar():
                    return True
                t.quitar(r, c)
            return False

        try:
            if rellenar():
                return t
        except _Reiniciar:
            continue

    raise RuntimeError(                      # pragma: no cover
        f"no se pudo generar una solución en {max_reinicios} reinicios"
    )


class _Reiniciar(Exception):
    """Señal interna: este intento se pasó del presupuesto, hay que reiniciar."""


def contar_soluciones(tablero, tope=2, max_nodos=300_000, max_segundos=5.0):
    """Cuenta soluciones hasta `tope`. Sirve para verificar unicidad.

    Se detiene en cuanto llega al tope, porque para saber si la solución es
    única basta con encontrar dos. Devuelve (conteo, se_quedo_sin_presupuesto).

    Usa MRV más propagación de celdas forzadas. La propagación es lo que
    vuelve práctico verificar instancias difíciles.

    Lleva dos presupuestos, nodos y segundos, porque no son equivalentes: un
    nodo que dispara una cadena larga de propagación cuesta mucho más que uno
    que muere de inmediato, así que acotar solo los nodos no acota el tiempo.
    """
    t = tablero.copia()
    encontradas = 0
    nodos = 0
    agotado = False
    t_inicio = time.perf_counter()

    def propagar():
        """Llena en cadena las celdas de un único candidato."""
        puestas = []
        while True:
            forzadas = []
            for r, c in t.celdas_vacias():
                m = t.candidatos(r, c)
                n = contar_bits(m)
                if n == 0:
                    return puestas, False
                if n == 1:
                    forzadas.append((r, c, bits_a_valores(m)[0]))
            if not forzadas:
                return puestas, True
            for r, c, v in forzadas:
                if t.valor(r, c):
                    continue
                if not t.es_legal(r, c, v):
                    return puestas, False
                t.poner(r, c, v)
                puestas.append((r, c))

    def buscar():
        nonlocal encontradas, nodos, agotado
        if encontradas >= tope or agotado:
            return
        nodos += 1
        if nodos > max_nodos:
            agotado = True
            return
        if nodos % 64 == 0 and time.perf_counter() - t_inicio > max_segundos:
            agotado = True
            return

        puestas, consistente = propagar()
        try:
            if not consistente:
                return
            objetivo = t.celda_mrv()
            if objetivo is None:
                encontradas += 1
                return
            r, c, mascara = objetivo
            if mascara == 0:
                return
            for v in bits_a_valores(mascara):
                t.poner(r, c, v)
                buscar()
                t.quitar(r, c)
                if encontradas >= tope or agotado:
                    return
        finally:
            for r, c in reversed(puestas):
                t.quitar(r, c)

    buscar()
    return encontradas, agotado


def generar_puzzle(solucion, huecos, semilla=None, unico=True, max_intentos=None,
                   presupuesto_unicidad=150_000, segundos_unicidad=1.5,
                   al_avanzar=None):
    """Quita `huecos` celdas de una solución completa.

    Con unico=True cada celda se quita solo si el puzzle conserva solución
    única; si quitarla abriría una segunda solución, se devuelve a su lugar.
    En ese caso puede que no se alcancen los `huecos` pedidos, y el número
    real se reporta en el resultado.

    La verificación de unicidad lleva presupuesto propio porque contar
    soluciones en tableros muy vacíos puede tardar muchísimo. Si se agota,
    la celda se devuelve a su lugar: preferimos un puzzle con menos huecos
    antes que uno de unicidad desconocida.

    Devuelve (puzzle, huecos_reales).
    """
    rnd = random.Random(semilla)
    t = solucion.copia()
    posiciones = [(r, c) for r in range(N) for c in range(N)]
    rnd.shuffle(posiciones)
    if max_intentos is not None:
        posiciones = posiciones[:max_intentos]

    quitadas = 0
    for r, c in posiciones:
        if quitadas >= huecos:
            break
        valor = t.valor(r, c)
        if valor == 0:
            continue
        t.quitar(r, c)
        if unico:
            conteo, agotado = contar_soluciones(
                t, tope=2, max_nodos=presupuesto_unicidad,
                max_segundos=segundos_unicidad,
            )
            if conteo != 1 or agotado:
                t.poner(r, c, valor)
                continue
        quitadas += 1
        if al_avanzar is not None:
            al_avanzar(quitadas, huecos)

    return t, quitadas


def generar_par(huecos, semilla=None, unico=True):
    """Atajo: devuelve (puzzle, solución, huecos_reales) de un tirón."""
    solucion = generar_solucion(semilla)
    puzzle, reales = generar_puzzle(solucion, huecos, semilla=semilla, unico=unico)
    return puzzle, solucion, reales


def pistas_por_region(tablero):
    """Cuántas pistas hay en cada fila, columna y caja.

    Útil para describir una instancia en el reporte: dos puzzles con el mismo
    número de huecos pueden ser muy distintos según cómo estén repartidos.
    """
    filas = [sum(1 for c in range(N) if tablero.valor(r, c)) for r in range(N)]
    columnas = [sum(1 for r in range(N) if tablero.valor(r, c)) for c in range(N)]
    cajas = []
    for br in range(0, N, 4):
        for bc in range(0, N, 4):
            cajas.append(sum(
                1 for i in range(4) for j in range(4) if tablero.valor(br + i, bc + j)
            ))
    return {"filas": filas, "columnas": columnas, "cajas": cajas}


def dificultad_estimada(tablero):
    """Indicador barato de qué tan apretada está la instancia.

    Promedio de candidatos por celda vacía. No es una medida estándar de
    dificultad, pero ordena bien las instancias entre sí: mientras más
    candidatos por celda, más ancho es el árbol de búsqueda.
    """
    vacias = tablero.celdas_vacias()
    if not vacias:
        return 0.0
    total = sum(contar_bits(tablero.candidatos(r, c)) for r, c in vacias)
    return total / len(vacias)
