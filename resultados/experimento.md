# Resultados experimentales

Python 3.13.18 · Linux x86_64 · 2026-12-04 01:09  
topes por corrida: 400,000 nodos · frontera 250,000 · 45 s

## 00-demo-arbol — 110 celdas vacías de 256 · 2.47 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | resuelto | 2,795 | 2,794 | 222 | 452.7 KB | 0.18 s |
| BFS + MRV | resuelto | 111 | 110 | 1 | 2.0 KB | 0.01 s |
| DFS | resuelto | 2,299 | 2,299 | 110 | 880 B | 0.00 s |
| DFS + MRV | resuelto | 111 | 111 | 110 | 880 B | 0.00 s |
| DFS + MRV + propag. | resuelto | 111 | 1 | 110 | 880 B | 0.00 s |

## 01-muy-facil — 60 celdas vacías de 256 · 1.58 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | resuelto | 77 | 76 | 4 | 8.2 KB | 0.00 s |
| BFS + MRV | resuelto | 61 | 60 | 1 | 2.0 KB | 0.00 s |
| DFS | resuelto | 67 | 67 | 60 | 480 B | 0.00 s |
| DFS + MRV | resuelto | 61 | 61 | 60 | 480 B | 0.00 s |
| DFS + MRV + propag. | resuelto | 61 | 1 | 60 | 480 B | 0.00 s |

## 02-facil — 90 celdas vacías de 256 · 2.33 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | resuelto | 3,797 | 3,796 | 756 | 1.5 MB | 0.23 s |
| BFS + MRV | resuelto | 91 | 90 | 1 | 2.0 KB | 0.01 s |
| DFS | resuelto | 2,090 | 2,090 | 90 | 720 B | 0.00 s |
| DFS + MRV | resuelto | 91 | 91 | 90 | 720 B | 0.00 s |
| DFS + MRV + propag. | resuelto | 91 | 1 | 90 | 720 B | 0.00 s |

## 03-medio — 120 celdas vacías de 256 · 3.10 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | cortado (más de 400,000 nodos) | 400,002 | 248,691 | 151,311 | 301.3 MB | 15.92 s |
| BFS + MRV | resuelto | 130 | 129 | 2 | 4.1 KB | 0.01 s |
| DFS | resuelto | 11,105 | 11,105 | 120 | 960 B | 0.03 s |
| DFS + MRV | resuelto | 130 | 130 | 120 | 960 B | 0.00 s |
| DFS + MRV + propag. | resuelto | 128 | 3 | 120 | 960 B | 0.00 s |

## 04-dificil — 140 celdas vacías de 256 · 4.01 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | cortado (más de 400,000 nodos) | 400,001 | 216,966 | 183,035 | 364.5 MB | 13.02 s |
| BFS + MRV | resuelto | 2,145 | 2,144 | 65 | 132.5 KB | 0.21 s |
| DFS | cortado (más de 400,000 nodos) | 400,001 | 400,000 | 64 | 512 B | 0.99 s |
| DFS + MRV | resuelto | 1,360 | 1,360 | 140 | 1.1 KB | 0.01 s |
| DFS + MRV + propag. | resuelto | 1,194 | 154 | 140 | 1.1 KB | 0.02 s |

## 05-muy-dificil — 147 celdas vacías de 256 · 4.44 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | cortado (más de 400,000 nodos) | 400,001 | 276,497 | 123,504 | 245.9 MB | 13.89 s |
| BFS + MRV | resuelto | 77,634 | 77,633 | 2,850 | 5.7 MB | 4.84 s |
| DFS | cortado (más de 400,000 nodos) | 400,001 | 400,000 | 56 | 448 B | 0.89 s |
| DFS + MRV | resuelto | 27,656 | 27,656 | 147 | 1.1 KB | 0.26 s |
| DFS + MRV + propag. | resuelto | 25,017 | 4,595 | 147 | 1.1 KB | 0.50 s |

## 06-extremo — 175 celdas vacías de 256 · 6.64 candidatos promedio

| Algoritmo | Estado | Nodos generados | Nodos expandidos | Pico de frontera | Memoria mínima | Tiempo |
|---|---|---:|---:|---:|---:|---:|
| BFS | cortado (frontera mayor a 250,000) | 327,413 | 77,412 | 250,001 | 497.8 MB | 3.81 s |
| BFS + MRV | cortado (más de 400,000 nodos) | 400,002 | 235,469 | 164,533 | 327.6 MB | 18.45 s |
| DFS | cortado (más de 400,000 nodos) | 400,001 | 400,000 | 130 | 1.0 KB | 1.01 s |
| DFS + MRV | cortado (más de 400,000 nodos) | 400,001 | 400,000 | 93 | 744 B | 6.95 s |
| DFS + MRV + propag. | cortado (más de 400,000 nodos) | 400,002 | 109,888 | 92 | 736 B | 11.19 s |

