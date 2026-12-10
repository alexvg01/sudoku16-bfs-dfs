# Sudoku 16×16 con BFS y DFS

Implementación y comparación experimental de búsqueda en amplitud (BFS) y
búsqueda en profundidad (DFS) para resolver Sudokus de 16×16.

**Tarea 8 — Sistemas Inteligentes**
Licenciatura en Matemáticas Aplicadas y Computación
Facultad de Estudios Superiores Acatlán, UNAM
Alejandro Villalobos · Grupo 1754 · Semestre 2027-1
Profesor: Javier Rosas Hernández

**Demostración en vivo:** https://alexvg01.github.io/sudoku16-bfs-dfs/

**Trabajo hermano:** el mismo problema atacado con algoritmos genéticos en
[sudoku16-genetico](https://github.com/alexvg01/sudoku16-genetico).

---

## Qué hay aquí

| Lo que pide el enunciado | Dónde está |
|---|---|
| Documentación de la solución | Este README y el documento de entrega |
| Árbol de búsqueda según la estrategia | `resultados/arboles/*.png` y `*.dot` |
| Código: generar el árbol (o lista nodo) | `sudoku16/arbol.py`, salida en `*.csv` |
| Código: nueva solución Sudoku | `sudoku16/generador.py` |
| Ejecución | `resultados/experimento.txt` y la página web |

---

## Uso rápido

No hay dependencias que instalar: todo es biblioteca estándar de Python 3.8+.
Graphviz es opcional y solo se usa para convertir el árbol a imagen.

```bash
git clone https://github.com/alexvg01/sudoku16-bfs-dfs
cd sudoku16-bfs-dfs

python3 scripts/resolver.py puzzles/04-dificil.txt       # resolver una instancia
python3 scripts/resolver.py --nuevo 140                  # generar y resolver
python3 scripts/generar_puzzles.py                       # rehacer el banco
python3 scripts/experimento.py                           # tabla comparativa
python3 scripts/exportar_arbol.py puzzles/00-demo-arbol.txt --algoritmo dfs-mrv
python3 tests/test_sudoku16.py                           # pruebas
```

### Notación del tablero

Un 16×16 necesita dieciséis símbolos distintos por fila, columna y caja, y los
dígitos del 1 al 9 solo alcanzan para nueve. Se usan dos notaciones:

| | Ejemplo | Para qué |
|---|---|---|
| **Compacta** (por omisión) | `9F.C8…` | `.` vacía, `1`–`9` y `A`–`G` para 1 a 16. Cada celda ocupa un carácter, así que un tablero cabe en 16 líneas sin separadores. |
| **Numérica** | `9 15 . 12 8 …` | Los valores del 1 al 16 separados por espacios o comas. |

La notación es **solo presentación**: internamente los valores siempre son los
enteros del 1 al 16. La lectura acepta las dos indistintamente, y se puede
cambiar la salida con `--numeros`:

```bash
python3 scripts/resolver.py puzzles/04-dificil.txt --numeros
```

En la página web el menú «Notación» hace lo mismo, y se puede cambiar a media
corrida sin reiniciarla.

No se eligió la convención hexadecimal (`0`–`F`) porque el `0` se confundiría
con la celda vacía. En rejillas mayores la convención con letras deja de ser
opcional: en un 25×25 se usa de la `A` a la `Y`.

Se ignoran espacios, saltos de línea, los bordes `|`, `-`, `+` y las líneas que
empiezan con `#`.

---

## Modelado del problema

Para poder aplicar algoritmos de búsqueda hay que plantear el Sudoku como un
problema de espacio de estados:

* **Estado.** Una asignación parcial del tablero: las pistas iniciales más los
  valores colocados hasta ese punto.
* **Estado inicial.** El puzzle tal como viene, con sus celdas vacías.
* **Operador.** Escribir un valor legal en una celda vacía. «Legal» significa
  que ese valor no aparece ya en su fila, su columna ni su caja de 4×4.
* **Costo.** Uno por cada valor colocado; todos los operadores cuestan lo mismo.
* **Prueba de meta.** El tablero está lleno y cumple las tres restricciones.

De este modelado salen dos consecuencias que deciden todo lo demás.

**El espacio es un árbol, no un grafo.** La celda que se va a llenar se decide
a partir del tablero (la primera vacía en orden de lectura, o la de menos
candidatos). Como la regla es determinista, cada estado se alcanza por un único
camino desde la raíz. No hace falta lista de visitados ni detección de ciclos,
y eso ahorra la estructura de datos que normalmente domina la memoria.

**Todas las soluciones están a la misma profundidad.** Un recorrido termina
cuando se llenaron las *k* celdas vacías del puzzle, así que cualquier solución
está exactamente en el nivel *k*. Esto vacía de contenido la garantía de BFS:
no existe una solución «más corta» que encontrar. Lo único que queda de su
optimalidad es el costo en memoria que se paga por ella.

---

## Los algoritmos

El código de los dos es casi el mismo; la diferencia está en cómo se administra
la frontera.

### BFS — `sudoku16/bfs.py`

Cola FIFO. Agota por completo el nivel *k* antes de tocar el *k+1*, así que
para sostener un nivel necesita todos sus estados en memoria al mismo tiempo.
Cada estado es un tablero de 256 celdas.

### DFS — `sudoku16/dfs.py`

Backtracking: baja por una rama colocando valores y, al topar con una
contradicción, deshace la última decisión y prueba la siguiente. La frontera
nunca pasa del largo de la rama actual. Tiene tres variantes:

* **Sin heurística** (`seleccion='primera'`): siempre la primera celda vacía en
  orden de lectura. Es el DFS de libro de texto.
* **MRV** (`seleccion='mrv'`): elige la celda con menos candidatos. Falla
  temprano, que es justo lo que conviene: si una celda tiene un solo candidato,
  resolverla primero evita construir subárboles que de todos modos iban a morir.
* **Propagación** (`propagacion=True`): antes de ramificar, llena en cadena
  todas las celdas que tengan un único candidato. No cambia el resultado,
  reduce el tamaño del árbol.

---

## Representación y por qué importa

El tablero se guarda como 256 enteros, pero los candidatos de cada celda no se
recalculan recorriendo fila, columna y caja. Se mantienen tres arreglos de
máscaras de bits —una por fila, una por columna, una por caja— donde el bit
*i−1* encendido significa «el valor *i* ya está usado». Obtener los candidatos
de una celda es entonces una sola operación de bits:

```python
usados = self._filas[fila] | self._cols[columna] | self._cajas[caja]
candidatos = TODOS & ~usados
```

Esa operación es la que más veces se ejecuta en toda la búsqueda, así que es
donde se decide el rendimiento. Colocar y quitar un valor actualiza las tres
máscaras en tiempo constante, lo que hace que deshacer una decisión —el corazón
del backtracking— sea tan barato como tomarla.

---

## Resultados

La tabla completa está en [`resultados/experimento.md`](resultados/experimento.md)
y se regenera con `python3 scripts/experimento.py`. El banco de instancias va de
60 a 175 celdas vacías de 256.

Lo que muestran los números:

1. **BFS resuelve solo las instancias más restringidas.** En cuanto las celdas
   tienen varios candidatos, la frontera crece hasta volverse impracticable.
2. **DFS sin heurística también falla.** No basta con «usar DFS»: en orden de
   lectura, el algoritmo se atasca probando valores en celdas que no restringen
   nada.
3. **MRV es la diferencia decisiva**, por órdenes de magnitud, no por un margen.
4. **La propagación extiende el alcance** a las instancias más vacías.

### Cuidado al comparar el pico de frontera

La columna «pico de frontera» **no mide lo mismo en los dos algoritmos**:

* en BFS cuenta **tableros completos** guardados a la vez en la cola, de
  cientos de bytes cada uno;
* en DFS cuenta **celdas apiladas** en la rama viva, de unos pocos bytes.

Por eso la comparación justa es la columna de memoria y no la de conteos. En
una instancia muy restringida BFS puede tener una cola corta, y eso no
significa que gaste menos.

---

## Árbol de búsqueda

`scripts/exportar_arbol.py` registra la búsqueda y la exporta en tres formatos:
la lista de nodos en CSV, el árbol en DOT y, si Graphviz está instalado, la
imagen.

Cada nodo guarda de dónde viene y qué decisión representa —«en la celda (f,c)
puse el valor v»— pero no el tablero completo: el estado se reconstruye
siguiendo la cadena de padres. Guardar 256 celdas por nodo haría inviable
registrar árboles grandes.

```bash
python3 scripts/exportar_arbol.py puzzles/00-demo-arbol.txt \
    --algoritmo bfs --profundidad 3 --mostrar-orden
python3 scripts/exportar_arbol.py puzzles/00-demo-arbol.txt \
    --algoritmo dfs --profundidad 3 --mostrar-orden
```

La opción `--mostrar-orden` numera los nodos por orden de visita, y es la que
hace visible la diferencia: **BFS y DFS recorren exactamente el mismo árbol**,
lo que cambia es el orden. Comparar la forma de los dos árboles no muestra
nada, porque es la misma; comparar la numeración lo muestra de inmediato.

Un árbol completo de una instancia difícil tiene cientos de miles de nodos y no
se puede dibujar en una hoja, así que las figuras se recortan por profundidad.
El recorte se anota al pie de cada imagen para no dar una impresión falsa del
tamaño real.

---

## Un problema encontrado: el generador se atoraba

La primera versión de `generar_solucion` usaba backtracking con MRV y orden
aleatorio de valores, sin más. Funcionaba en milisegundos para casi todas las
semillas, pero con algunas —la 103, por ejemplo— no terminaba nunca.

No era un error de lógica sino la patología conocida del backtracking
aleatorizado: para ciertos órdenes la búsqueda entra temprano a un subárbol
enorme sin solución y tarda muchísimo en salir. La distribución del tiempo de
ejecución tiene cola larga.

La solución fue **reinicios aleatorios**: se corta el intento al pasar un
presupuesto de nodos y se vuelve a empezar con otro orden. El peor caso pasó de
no terminar a 0.18 s. La prueba `test_semilla_patologica_termina` existe para
que no vuelva a ocurrir.

---

## Estructura

```
sudoku16/           núcleo
  tablero.py        representación y restricciones con máscaras de bits
  generador.py      rejillas completas, perforado y conteo de soluciones
  bfs.py            búsqueda en amplitud
  dfs.py            búsqueda en profundidad y sus variantes
  arbol.py          registro del árbol y exportación a CSV/DOT
  metricas.py       métricas de una corrida y tablas
scripts/            línea de comandos
puzzles/            banco de instancias con sus soluciones
resultados/         salidas de las corridas y árboles exportados
tests/              32 pruebas, sin dependencias externas
docs/               página web (GitHub Pages)
```

---

## La página web

`docs/` es un sitio estático: no necesita servidor, ni clave de API, ni
servicio externo. El solucionador corre en el navegador, lo que significa que
el enlace sigue funcionando indefinidamente sin mantenimiento.

La página incluye una verificación cruzada: compara el número de nodos que
reporta la implementación en JavaScript contra el que dejó registrado la de
Python en `resultados/experimento.json`, y lo informa en pantalla. Si las dos
implementaciones se separaran, se vería.

---

## Referencias

* Russell, S. y Norvig, P. *Artificial Intelligence: A Modern Approach*,
  capítulo 3, «Solving Problems by Searching».
* Cormen, T. et al. *Introduction to Algorithms*, recorridos en grafos.
* Haralick, R. y Elliott, G. (1980). «Increasing tree search efficiency for
  constraint satisfaction problems». *Artificial Intelligence*, 14(3). Origen
  de la heurística MRV.
* Knuth, D. (2000). «Dancing Links». Algoritmo alternativo para Sudoku por
  cobertura exacta, no implementado aquí.
