// Núcleo del solucionador, versión JavaScript.
//
// Es una traducción directa del paquete sudoku16/ en Python: misma
// representación con máscaras de bits, mismos algoritmos y mismos criterios
// de selección de celda. La versión de Python es la de referencia (es la que
// produce los números del reporte); esta existe para poder animar la
// búsqueda en el navegador sin necesidad de un servidor.
//
// Que las dos coincidan no se asume: la página compara en vivo el número de
// nodos que reporta esta implementación contra el que dejó registrado la de
// Python, y avisa si difieren.

const N = 16;
const B = 4;
const TODOS = (1 << N) - 1;
const ALFABETO = "123456789ABCDEFG";

const cajaDe = (r, c) => ((r / B) | 0) * B + ((c / B) | 0);
const contarBits = (m) => { let n = 0; while (m) { m &= m - 1; n++; } return n; };

function bitsAValores(m) {
  const vs = [];
  for (let v = 1; v <= N; v++) if ((m >> (v - 1)) & 1) vs.push(v);
  return vs;
}

// ---------------------------------------------------------------------
// Tablero
// ---------------------------------------------------------------------
function crearTablero(celdas) {
  const t = {
    celdas: Int8Array.from(celdas),
    filas: new Int32Array(N),
    cols: new Int32Array(N),
    cajas: new Int32Array(N),
  };
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const v = t.celdas[r * N + c];
      if (v) {
        const bit = 1 << (v - 1);
        t.filas[r] |= bit;
        t.cols[c] |= bit;
        t.cajas[cajaDe(r, c)] |= bit;
      }
    }
  }
  return t;
}

const clonar = (t) => ({
  celdas: Int8Array.from(t.celdas),
  filas: Int32Array.from(t.filas),
  cols: Int32Array.from(t.cols),
  cajas: Int32Array.from(t.cajas),
});

const candidatos = (t, r, c) =>
  TODOS & ~(t.filas[r] | t.cols[c] | t.cajas[cajaDe(r, c)]);

function poner(t, r, c, v) {
  const bit = 1 << (v - 1);
  t.celdas[r * N + c] = v;
  t.filas[r] |= bit;
  t.cols[c] |= bit;
  t.cajas[cajaDe(r, c)] |= bit;
}

function quitar(t, r, c) {
  const v = t.celdas[r * N + c];
  if (!v) return;
  const bit = ~(1 << (v - 1));
  t.celdas[r * N + c] = 0;
  t.filas[r] &= bit;
  t.cols[c] &= bit;
  t.cajas[cajaDe(r, c)] &= bit;
}

function primeraVacia(t) {
  for (let i = 0; i < N * N; i++) if (!t.celdas[i]) return [(i / N) | 0, i % N];
  return null;
}

// Celda vacía con menos candidatos. Si alguna se quedó sin candidatos la
// devuelve de inmediato con máscara 0, para cortar la rama cuanto antes.
function celdaMRV(t) {
  let mejor = null, menos = N + 1;
  for (let i = 0; i < N * N; i++) {
    if (t.celdas[i]) continue;
    const r = (i / N) | 0, c = i % N;
    const m = candidatos(t, r, c);
    const n = contarBits(m);
    if (n < menos) { menos = n; mejor = [r, c, m]; if (n <= 1) break; }
  }
  return mejor;
}

function numVacias(t) {
  let n = 0;
  for (let i = 0; i < N * N; i++) if (!t.celdas[i]) n++;
  return n;
}

function esSolucionValida(t) {
  for (let r = 0; r < N; r++) {
    let m = 0;
    for (let c = 0; c < N; c++) {
      const v = t.celdas[r * N + c];
      if (!v) return false;
      m |= 1 << (v - 1);
    }
    if (m !== TODOS) return false;
  }
  for (let c = 0; c < N; c++) {
    let m = 0;
    for (let r = 0; r < N; r++) m |= 1 << (t.celdas[r * N + c] - 1);
    if (m !== TODOS) return false;
  }
  for (let br = 0; br < N; br += B) {
    for (let bc = 0; bc < N; bc += B) {
      let m = 0;
      for (let i = 0; i < B; i++)
        for (let j = 0; j < B; j++)
          m |= 1 << (t.celdas[(br + i) * N + bc + j] - 1);
      if (m !== TODOS) return false;
    }
  }
  return true;
}

// ---------------------------------------------------------------------
// Propagación de restricciones: llena en cadena las celdas forzadas
// ---------------------------------------------------------------------
function propagar(t) {
  const puestas = [];
  for (;;) {
    const forzadas = [];
    for (let i = 0; i < N * N; i++) {
      if (t.celdas[i]) continue;
      const r = (i / N) | 0, c = i % N;
      const m = candidatos(t, r, c);
      const n = contarBits(m);
      if (n === 0) return { puestas, consistente: false };
      if (n === 1) forzadas.push([r, c, bitsAValores(m)[0]]);
    }
    if (!forzadas.length) return { puestas, consistente: true };
    for (const [r, c, v] of forzadas) {
      if (t.celdas[r * N + c]) continue;
      if (!((candidatos(t, r, c) >> (v - 1)) & 1)) {
        return { puestas, consistente: false };
      }
      poner(t, r, c, v);
      puestas.push([r, c]);
    }
  }
}

// ---------------------------------------------------------------------
// DFS (backtracking). Generador: cede un evento por paso para poder animar.
// ---------------------------------------------------------------------
function* dfsPasos(celdasIniciales, opciones = {}) {
  const { seleccion = "mrv", propagacion = false, maxNodos = 2e6 } = opciones;
  const t = crearTablero(celdasIniciales);
  const m = { generados: 1, expandidos: 0, profundidadMax: 0, picoFrontera: 0 };
  let cortado = false;

  function* bajar(prof) {
    if (m.generados > maxNodos) { cortado = true; return false; }
    m.expandidos++;
    if (prof > m.profundidadMax) m.profundidadMax = prof;
    // La frontera de DFS es la rama viva, así que su pico es la mayor
    // profundidad alcanzada. Se mantiene al día en cada nivel para que el
    // panel no muestre 0 mientras corre.
    m.picoFrontera = m.profundidadMax;

    let puestas = [];
    let profActual = prof;
    if (propagacion) {
      const res = propagar(t);
      puestas = res.puestas;
      // Cada celda forzada es un nivel más del árbol, igual que en la
      // versión de Python: si no se contaran, la profundidad y el pico de
      // frontera quedarían subestimados.
      for (const [r, c] of puestas) {
        profActual++;
        m.generados++;
        yield { tipo: "poner", r, c, v: t.celdas[r * N + c], prof: profActual, forzada: true, m };
      }
      if (profActual > m.profundidadMax) m.profundidadMax = profActual;
      m.picoFrontera = m.profundidadMax;
      if (!res.consistente) {
        for (let i = puestas.length - 1; i >= 0; i--) {
          const [r, c] = puestas[i];
          quitar(t, r, c);
          yield { tipo: "quitar", r, c, m };
        }
        return false;
      }
    }

    const objetivo = seleccion === "mrv"
      ? celdaMRV(t)
      : (() => { const p = primeraVacia(t); return p ? [p[0], p[1], candidatos(t, p[0], p[1])] : null; })();

    if (objetivo === null) {
      yield { tipo: "solucion", m };
      return true;
    }
    const [r, c, mascara] = objetivo;
    const valores = bitsAValores(mascara);

    for (const v of valores) {
      m.generados++;
      poner(t, r, c, v);
      yield { tipo: "poner", r, c, v, prof: profActual + 1, forzada: false, m };
      const ok = yield* bajar(profActual + 1);
      if (ok) return true;
      if (cortado) return false;
      quitar(t, r, c);
      yield { tipo: "quitar", r, c, m };   // el backtracking
    }

    for (let i = puestas.length - 1; i >= 0; i--) {
      const [rr, cc] = puestas[i];
      quitar(t, rr, cc);
      yield { tipo: "quitar", r: rr, c: cc, m };
    }
    return false;
  }

  const ok = yield* bajar(0);
  m.picoFrontera = m.profundidadMax;
  yield { tipo: "fin", resuelto: ok, cortado, m, celdas: Int8Array.from(t.celdas) };
}

// ---------------------------------------------------------------------
// BFS. La frontera es una cola de tableros completos.
// ---------------------------------------------------------------------
function* bfsPasos(celdasIniciales, opciones = {}) {
  const {
    seleccion = "primera",
    maxNodos = 300000,
    maxFrontera = 60000,
  } = opciones;

  const inicial = crearTablero(celdasIniciales);
  const m = { generados: 1, expandidos: 0, profundidadMax: 0, picoFrontera: 1 };
  let frontera = [[Int8Array.from(inicial.celdas), 0]];
  let cabeza = 0;
  let motivo = "";

  while (cabeza < frontera.length) {
    if (m.generados > maxNodos) { motivo = "tope de nodos"; break; }
    if (frontera.length - cabeza > maxFrontera) { motivo = "tope de frontera"; break; }

    const [celdas, prof] = frontera[cabeza++];
    if (cabeza > 50000) { frontera = frontera.slice(cabeza); cabeza = 0; }

    m.expandidos++;
    if (prof > m.profundidadMax) m.profundidadMax = prof;
    const t = crearTablero(celdas);

    // Mostrar el estado que se está expandiendo. Aquí se ve la diferencia
    // con DFS: BFS salta entre tableros parecidos pero distintos en vez de
    // avanzar sobre uno solo.
    yield { tipo: "estado", celdas, prof, frontera: frontera.length - cabeza, m };

    const objetivo = seleccion === "mrv"
      ? celdaMRV(t)
      : (() => { const p = primeraVacia(t); return p ? [p[0], p[1], candidatos(t, p[0], p[1])] : null; })();

    if (objetivo === null) {
      yield { tipo: "solucion", m };
      yield { tipo: "fin", resuelto: true, cortado: false, m, celdas };
      return;
    }

    const [r, c, mascara] = objetivo;
    const valores = bitsAValores(mascara);

    for (const v of valores) {
      const hijo = Int8Array.from(celdas);
      hijo[r * N + c] = v;
      m.generados++;

      if (numVaciasArr(hijo) === 0) {
        const tt = crearTablero(hijo);
        if (esSolucionValida(tt)) {
          yield { tipo: "estado", celdas: hijo, prof: prof + 1, frontera: frontera.length - cabeza, m };
          yield { tipo: "solucion", m };
          yield { tipo: "fin", resuelto: true, cortado: false, m, celdas: hijo };
          return;
        }
      }
      frontera.push([hijo, prof + 1]);
    }
    const viva = frontera.length - cabeza;
    if (viva > m.picoFrontera) m.picoFrontera = viva;
  }

  yield {
    tipo: "fin",
    resuelto: false,
    cortado: Boolean(motivo),
    motivo,
    m,
    celdas: Int8Array.from(inicial.celdas),
  };
}

function numVaciasArr(celdas) {
  let n = 0;
  for (let i = 0; i < celdas.length; i++) if (!celdas[i]) n++;
  return n;
}

// ---------------------------------------------------------------------
// Texto
// ---------------------------------------------------------------------
function desdeTexto(texto) {
  const limpio = [...texto.toUpperCase()].filter(ch => !" \t\n\r|-+".includes(ch));
  if (limpio.length !== N * N) {
    throw new Error(`se esperaban ${N * N} símbolos y llegaron ${limpio.length}`);
  }
  return limpio.map(ch => {
    if (".0_".includes(ch)) return 0;
    const i = ALFABETO.indexOf(ch);
    if (i < 0) throw new Error(`símbolo no reconocido: ${ch}`);
    return i + 1;
  });
}

const aTexto = (celdas) =>
  [...celdas].map(v => (v ? ALFABETO[v - 1] : ".")).join("");

// Generador de instancias nuevas, en el navegador. Mismo esquema que el de
// Python: rejilla completa con reinicios aleatorios y después perforación.
function generarSolucion(maxNodosIntento = 20000) {
  for (let intento = 0; intento < 200; intento++) {
    const t = crearTablero(new Array(N * N).fill(0));
    let nodos = 0;
    const rellenar = () => {
      if (++nodos > maxNodosIntento) throw "reiniciar";
      const obj = celdaMRV(t);
      if (obj === null) return true;
      const [r, c, mascara] = obj;
      if (!mascara) return false;
      const vs = bitsAValores(mascara);
      for (let i = vs.length - 1; i > 0; i--) {
        const j = (Math.random() * (i + 1)) | 0;
        [vs[i], vs[j]] = [vs[j], vs[i]];
      }
      for (const v of vs) {
        poner(t, r, c, v);
        if (rellenar()) return true;
        quitar(t, r, c);
      }
      return false;
    };
    try { if (rellenar()) return t; } catch (e) { if (e !== "reiniciar") throw e; }
  }
  throw new Error("no se pudo generar una rejilla");
}

function generarPuzzle(huecos) {
  const sol = generarSolucion();
  const t = clonar(sol);
  const pos = [];
  for (let i = 0; i < N * N; i++) pos.push(i);
  for (let i = pos.length - 1; i > 0; i--) {
    const j = (Math.random() * (i + 1)) | 0;
    [pos[i], pos[j]] = [pos[j], pos[i]];
  }
  for (let k = 0; k < huecos && k < pos.length; k++) {
    const i = pos[k];
    quitar(t, (i / N) | 0, i % N);
  }
  return { puzzle: Int8Array.from(t.celdas), solucion: Int8Array.from(sol.celdas) };
}
