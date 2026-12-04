#!/usr/bin/env python3
"""Pruebas del solucionador. Se corren sin dependencias externas:

    python3 tests/test_sudoku16.py
    python3 -m unittest discover -s tests      (equivalente)
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sudoku16 import (  # noqa: E402
    ALFABETO,
    N,
    RESUELTO,
    Tablero,
    contar_soluciones,
    generar_puzzle,
    generar_solucion,
    resolver_bfs,
    resolver_dfs,
)
from sudoku16.tablero import bits_a_valores, caja_de, contar_bits  # noqa: E402


class PruebasTablero(unittest.TestCase):

    def test_tablero_vacio(self):
        t = Tablero()
        self.assertEqual(t.num_vacias(), N * N)
        self.assertFalse(t.esta_completo())
        # En un tablero vacío cualquier celda admite los 16 valores.
        self.assertEqual(contar_bits(t.candidatos(0, 0)), N)

    def test_cajas(self):
        self.assertEqual(caja_de(0, 0), 0)
        self.assertEqual(caja_de(3, 3), 0)
        self.assertEqual(caja_de(0, 4), 1)
        self.assertEqual(caja_de(4, 0), 4)
        self.assertEqual(caja_de(15, 15), 15)

    def test_restricciones(self):
        t = Tablero()
        t.poner(0, 0, 5)
        # El 5 deja de ser candidato en su fila, su columna y su caja.
        self.assertNotIn(5, bits_a_valores(t.candidatos(0, 7)))
        self.assertNotIn(5, bits_a_valores(t.candidatos(9, 0)))
        self.assertNotIn(5, bits_a_valores(t.candidatos(2, 2)))
        # Pero sigue disponible fuera de las tres regiones.
        self.assertIn(5, bits_a_valores(t.candidatos(5, 5)))

    def test_quitar_revierte(self):
        t = Tablero()
        antes = t.candidatos(0, 7)
        t.poner(0, 0, 5)
        self.assertNotEqual(t.candidatos(0, 7), antes)
        t.quitar(0, 0)
        self.assertEqual(t.candidatos(0, 7), antes)

    def test_rechaza_tablero_invalido(self):
        celdas = [0] * (N * N)
        celdas[0] = 3
        celdas[1] = 3          # repetido en la misma fila
        with self.assertRaises(ValueError):
            Tablero(celdas)

    def test_texto_ida_y_vuelta(self):
        sol = generar_solucion(semilla=1)
        self.assertEqual(Tablero.desde_texto(sol.a_texto()).celdas, sol.celdas)
        # También debe leer el formato "bonito", con separadores.
        self.assertEqual(Tablero.desde_texto(sol.a_texto(bonito=True)).celdas, sol.celdas)

    def test_alfabeto_completo(self):
        self.assertEqual(len(set(ALFABETO)), N)

    def test_notacion_numerica_ida_y_vuelta(self):
        """Las dos notaciones deben describir el mismo tablero.

        Un 16x16 necesita 16 símbolos distintos. La compacta usa 1-9 y A-G
        para que cada celda ocupe un carácter; la numérica escribe 1 a 16.
        Es solo presentación, y la lectura acepta ambas.
        """
        sol = generar_solucion(semilla=31)
        pz, _ = generar_puzzle(sol, 45, semilla=31, unico=False)
        for bonito in (False, True):
            for numeros in (False, True):
                with self.subTest(bonito=bonito, numeros=numeros):
                    txt = pz.a_texto(bonito=bonito, numeros=numeros)
                    self.assertEqual(Tablero.desde_texto(txt).celdas, pz.celdas)

    def test_las_dos_notaciones_coinciden(self):
        sol = generar_solucion(semilla=32)
        a = Tablero.desde_texto(sol.a_texto())
        b = Tablero.desde_texto(sol.a_texto(numeros=True))
        self.assertEqual(a.celdas, b.celdas)

    def test_notacion_numerica_acepta_comas(self):
        sol = generar_solucion(semilla=33)
        con_comas = sol.a_texto(numeros=True).replace(" ", ",").replace("\n", ",")
        self.assertEqual(Tablero.desde_texto(con_comas).celdas, sol.celdas)

    def test_valor_16_sobrevive_la_ida_y_vuelta(self):
        """El 16 es el caso delicado: dos dígitos, y 'G' en la compacta."""
        sol = generar_solucion(semilla=34)
        self.assertIn(16, sol.celdas)
        self.assertIn("G", sol.a_texto())
        self.assertIn("16", sol.a_texto(numeros=True))
        self.assertEqual(Tablero.desde_texto(sol.a_texto(numeros=True)).celdas, sol.celdas)

    def test_texto_mal_formado(self):
        with self.assertRaises(ValueError):
            Tablero.desde_texto("123")
        with self.assertRaises(ValueError):
            Tablero.desde_texto("Z" * (N * N))


class PruebasGenerador(unittest.TestCase):

    def test_solucion_valida(self):
        for semilla in (1, 2, 3):
            with self.subTest(semilla=semilla):
                self.assertTrue(generar_solucion(semilla=semilla).es_solucion_valida())

    def test_semilla_reproducible(self):
        self.assertEqual(generar_solucion(semilla=9).celdas,
                         generar_solucion(semilla=9).celdas)

    def test_semillas_distintas_dan_rejillas_distintas(self):
        self.assertNotEqual(generar_solucion(semilla=1).celdas,
                            generar_solucion(semilla=2).celdas)

    def test_semilla_patologica_termina(self):
        # La semilla 103 atoraba al generador antes de los reinicios
        # aleatorios. Esta prueba existe para que no vuelva a pasar.
        self.assertTrue(generar_solucion(semilla=103).es_solucion_valida())

    def test_puzzle_conserva_pistas(self):
        sol = generar_solucion(semilla=4)
        pz, quitadas = generar_puzzle(sol, 40, semilla=4, unico=False)
        self.assertEqual(pz.num_vacias(), quitadas)
        # Las pistas que quedan deben coincidir con la solución.
        for i, v in enumerate(pz.celdas):
            if v:
                self.assertEqual(v, sol.celdas[i])

    def test_unicidad(self):
        sol = generar_solucion(semilla=5)
        pz, _ = generar_puzzle(sol, 50, semilla=5, unico=True)
        n, agotado = contar_soluciones(pz, tope=2)
        self.assertFalse(agotado)
        self.assertEqual(n, 1)

    def test_tablero_vacio_tiene_muchas_soluciones(self):
        n, _ = contar_soluciones(Tablero(), tope=2)
        self.assertEqual(n, 2)


class PruebasBusqueda(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.solucion = generar_solucion(semilla=11)
        cls.puzzle, _ = generar_puzzle(cls.solucion, 60, semilla=11, unico=True)

    def _comprobar(self, solucion, m):
        self.assertEqual(m.estado, RESUELTO)
        self.assertIsNotNone(solucion)
        self.assertTrue(solucion.es_solucion_valida())
        # Como la instancia tiene solución única, debe recuperar la original.
        self.assertEqual(solucion.celdas, self.solucion.celdas)

    def test_bfs(self):
        s, m, _ = resolver_bfs(self.puzzle, max_nodos=200_000,
                               max_frontera=100_000, max_segundos=60)
        self._comprobar(s, m)

    def test_dfs_orden_fijo(self):
        s, m, _ = resolver_dfs(self.puzzle, seleccion="primera",
                               max_nodos=200_000, max_segundos=60)
        self._comprobar(s, m)

    def test_dfs_mrv(self):
        s, m, _ = resolver_dfs(self.puzzle, seleccion="mrv",
                               max_nodos=200_000, max_segundos=60)
        self._comprobar(s, m)

    def test_dfs_mrv_propagacion(self):
        s, m, _ = resolver_dfs(self.puzzle, seleccion="mrv", propagacion=True,
                               max_nodos=200_000, max_segundos=60)
        self._comprobar(s, m)

    def test_mrv_visita_menos_nodos(self):
        _, m_fijo, _ = resolver_dfs(self.puzzle, seleccion="primera",
                                    max_nodos=200_000, max_segundos=60)
        _, m_mrv, _ = resolver_dfs(self.puzzle, seleccion="mrv",
                                   max_nodos=200_000, max_segundos=60)
        self.assertLessEqual(m_mrv.nodos_generados, m_fijo.nodos_generados)

    def test_frontera_de_dfs_esta_acotada(self):
        """La garantía de DFS: nunca sostiene más que la rama actual.

        Es una cota dura del algoritmo, no un resultado empírico: vale para
        cualquier instancia.
        """
        _, m_dfs, _ = resolver_dfs(self.puzzle, seleccion="primera",
                                   max_nodos=200_000, max_segundos=60)
        self.assertLessEqual(m_dfs.pico_frontera, self.puzzle.num_vacias())

    def test_bfs_gasta_mas_memoria_en_instancias_dificiles(self):
        """En una instancia apretada BFS pide órdenes de magnitud más memoria.

        Ojo con la comparación: `pico_frontera` no mide lo mismo en los dos
        algoritmos. En BFS cuenta tableros completos en la cola (cientos de
        bytes cada uno); en DFS cuenta celdas apiladas en la rama viva (unos
        cuantos bytes). Por eso se comparan los bytes y no los conteos: en una
        instancia muy restringida BFS puede tener una cola corta y aun así no
        significa que gaste menos.
        """
        dificil, _ = generar_puzzle(generar_solucion(semilla=21), 120,
                                    semilla=21, unico=False)
        _, m_bfs, _ = resolver_bfs(dificil, max_nodos=60_000,
                                   max_frontera=40_000, max_segundos=60)
        _, m_dfs, _ = resolver_dfs(dificil, seleccion="mrv",
                                   max_nodos=200_000, max_segundos=60)
        self.assertGreater(m_bfs.memoria_pico_bytes, m_dfs.memoria_pico_bytes)

    def test_no_modifica_el_tablero_original(self):
        antes = list(self.puzzle.celdas)
        resolver_dfs(self.puzzle, max_nodos=200_000, max_segundos=60)
        resolver_bfs(self.puzzle, max_nodos=50_000, max_frontera=20_000, max_segundos=60)
        self.assertEqual(self.puzzle.celdas, antes)

    def test_respeta_el_tope_de_nodos(self):
        # Un tablero casi vacío no se resuelve con 50 nodos: debe cortarse
        # limpiamente en vez de colgarse.
        _, m, _ = resolver_dfs(Tablero(), seleccion="primera", max_nodos=50)
        self.assertEqual(m.estado, "cortado")
        self.assertTrue(m.motivo_corte)

    def test_detecta_sin_solucion(self):
        sol = generar_solucion(semilla=12)
        t = sol.copia()
        t.quitar(0, 0)
        t.quitar(0, 1)
        # Forzar una contradicción: repetir en la fila un valor ya presente.
        valor_ajeno = sol.valor(0, 5)
        celdas = list(t.celdas)
        celdas[0] = valor_ajeno
        with self.assertRaises(ValueError):
            Tablero(celdas)


class PruebasArbol(unittest.TestCase):

    def test_registro_y_camino(self):
        sol = generar_solucion(semilla=13)
        pz, _ = generar_puzzle(sol, 30, semilla=13, unico=True)
        s, m, arbol = resolver_dfs(pz, seleccion="mrv", max_nodos=50_000,
                                   registrar_arbol=True)
        self.assertIsNotNone(s)
        self.assertGreater(len(arbol), 1)
        # El camino hasta el último nodo debe ser una secuencia de decisiones.
        camino = arbol.camino_hasta(len(arbol) - 1)
        self.assertTrue(all(len(paso) == 3 for paso in camino))

    def test_truncado(self):
        pz, _ = generar_puzzle(generar_solucion(semilla=14), 90,
                               semilla=14, unico=False)
        _, _, arbol = resolver_bfs(pz, max_nodos=20_000, max_frontera=10_000,
                                   registrar_arbol=True, max_nodos_arbol=50)
        self.assertLessEqual(len(arbol), 50)
        self.assertTrue(arbol.truncado)

    def test_exporta_csv_y_dot(self):
        import tempfile
        sol = generar_solucion(semilla=15)
        pz, _ = generar_puzzle(sol, 25, semilla=15, unico=True)
        _, _, arbol = resolver_dfs(pz, max_nodos=20_000, registrar_arbol=True)
        with tempfile.TemporaryDirectory() as carpeta:
            csv_ = arbol.a_csv(os.path.join(carpeta, "a.csv"))
            dot_ = arbol.a_dot(os.path.join(carpeta, "a.dot"), mostrar_orden=True)
            self.assertTrue(os.path.getsize(csv_) > 0)
            with open(dot_, encoding="utf-8") as f:
                contenido = f.read()
            self.assertIn("digraph", contenido)
            self.assertIn("->", contenido)


if __name__ == "__main__":
    unittest.main(verbosity=2)
