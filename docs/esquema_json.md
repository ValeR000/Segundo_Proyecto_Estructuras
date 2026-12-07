pasa# Esquema del archivo de escenario (JSON)

Un escenario es un archivo JSON con **seis bloques**. Todos los bloques y todas las claves son **obligatorios**: si un valor no aplica, se escribe `null`, no se omite la clave.

Si algo está mal, se rechaza **toda** la carga y el escenario que estaba cargado no cambia.

---

## Estructura general

```json
{
  "elevated_graph": { "vertices": [...], "edges": [...] },
  "maze_graph":     { "vertices": [...], "edges": [...] },
  "convoy":         { "tank": 0, "truck": 0, "robot": 0 },
  "soldiers":       { "infantry": 0, "sniper": 0, "artillery": 0 },
  "helicopters":    { "count": 0, "speed": 0, "cost": 0, "max_uses": 0 },
  "parameters":     { "max_towers": 0, "d0": 0, "alpha": 0, "beta": 0,
                      "initial_budget": 0, "rebuild_base_time": 0 }
}
```

---

## 1. `elevated_graph` — grafo elevado (GE)

Caminos y puentes por donde se mueven los soldados. Tiene dos listas: `vertices` y `edges`.

### Cada vértice

- **`id`** — texto (no número). Único dentro de GE.
- **`x`**, **`y`** — número, ≥ 0.
- **`vertex_type`** — texto, uno de:
  - `"base"` — punto de partida de los soldados. Debe haber **exactamente una**.
  - `"tower_candidate"` — lugar donde se puede construir una torre.
  - `"transit"` — punto de paso.
  - `"helipad"` — helipuerto.
- **`watch_radius`** — radio de vigilancia.
  - Si es `"tower_candidate"`: número > 0.
  - Si no: `null`.
- **`height`** — altura.
  - Si es `"tower_candidate"`: número ≥ 0.
  - Si no: `null`.

### Cada arista

- **`id`** — texto (no número). Único dentro de GE.
- **`a`**, **`b`** — ids (texto) de dos vértices distintos de GE.
- **`walk_time`** — tiempo a pie: número > 0, o `null` si no se puede ir a pie.
- **`moto_time`** — tiempo en moto: número > 0, o `null` si no se puede ir en moto.
  - Al menos uno de los dos (`walk_time` o `moto_time`) debe tener un número.
- **`is_bridge`** — `true` si la arista es un puente, `false` si no.
- **`max_resistance`** — resistencia del puente.
  - Si es puente: entero > 0.
  - Si no: `null`.

Las aristas no tienen dirección: se recorren en ambos sentidos.

---

## 2. `maze_graph` — grafo del laberinto (GM)

Corredores por donde avanza el convoy. Tiene dos listas: `vertices` y `edges`.

### Cada vértice

- **`id`** — texto (no número). Único dentro de GM.
- **`x`**, **`y`** — número.
- **`vertex_type`** — uno de:
  - `"entrance"` — entrada del convoy. Debe haber **exactamente una**.
  - `"exit"` — salida. Debe haber **exactamente una**.
  - `null` — intersección normal.

### Cada arista

- **`id`** — texto (no número). Único dentro de GM.
- **`a`**, **`b`** — ids (texto) de dos vértices distintos de GM.
- **`length`** — longitud del corredor: número > 0.
- **`speed`** — velocidad del convoy en ese corredor: número > 0.

GE y GM usan las mismas coordenadas, pero no hay aristas entre ellos.

Todos los ids (`id`, `a`, `b`) deben ser texto, por ejemplo `"1"` y no `1`. Si alguno no lo es, la carga
falla con `InvalidDataError` y el dato es ese valor. Motivo: los desempates comparan ids como texto.

---

## 3. `convoy` — máquinas enemigas

Cantidad de máquinas de cada tipo. Cada valor es un **entero ≥ 0** y debe haber **al menos una máquina** en total.

- **`tank`** — tanques (vida 200, recompensa 150).
- **`truck`** — camiones (vida 100, recompensa 100).
- **`robot`** — robots (vida 50, recompensa 50).

Los ids se generan solos: `tank_1`, `tank_2`, `truck_1`... El convoy empieza en la entrada de GM.

---

## 4. `soldiers` — soldados iniciales

Son las "unidades" con las que empieza la resistencia. Aparecen en la base y **no gastan presupuesto**. Cada valor es un **entero ≥ 0**.

- **`infantry`** — infantería.
- **`sniper`** — francotiradores.
- **`artillery`** — artillería.

Los ids se generan solos: `infantry_1`, `sniper_1`...

---

## 5. `helicopters` — helicópteros

Todos los helicópteros son iguales: se da una sola configuración y la cantidad. Empiezan en la base.

- **`count`** — cantidad: entero ≥ 0.
- **`speed`** — velocidad: número > 0.
- **`cost`** — costo por uso: número ≥ 0.
- **`max_uses`** — usos máximos de cada helicóptero: entero ≥ 1.

Los ids se generan solos: `helicopter_1`, `helicopter_2`...

---

## 6. `parameters` — parámetros de la partida

- **`max_towers`** — máximo de torres que se pueden construir: entero ≥ 1.
- **`d0`** — parámetro del enunciado: número > 0.
- **`alpha`** — parámetro del enunciado: número ≥ 0.
- **`beta`** — parámetro del enunciado: número ≥ 0.
- **`initial_budget`** — presupuesto inicial: número ≥ 0.
- **`rebuild_base_time`** — tiempo base para reconstruir un puente: número > 0.

---

## Lo que no revisa la carga

- Que exista un camino de la entrada a la salida en GM. Eso se revisa después con un algoritmo de recorrido.

---

## Ejemplo pequeño

```json
{
  "elevated_graph": {
    "vertices": [
      {"id": "B",  "x": 0, "y": 0, "vertex_type": "base",            "watch_radius": null, "height": null},
      {"id": "T1", "x": 5, "y": 5, "vertex_type": "tower_candidate", "watch_radius": 8,    "height": 3},
      {"id": "H",  "x": 9, "y": 1, "vertex_type": "helipad",         "watch_radius": null, "height": null}
    ],
    "edges": [
      {"id": "e1", "a": "B",  "b": "T1", "walk_time": 4, "moto_time": 2,    "is_bridge": false, "max_resistance": null},
      {"id": "e2", "a": "T1", "b": "H",  "walk_time": 3, "moto_time": null, "is_bridge": true,  "max_resistance": 5}
    ]
  },
  "maze_graph": {
    "vertices": [
      {"id": "IN",  "x": 0,  "y": 10, "vertex_type": "entrance"},
      {"id": "M",   "x": 5,  "y": 10, "vertex_type": null},
      {"id": "OUT", "x": 10, "y": 10, "vertex_type": "exit"}
    ],
    "edges": [
      {"id": "c1", "a": "IN", "b": "M",   "length": 5, "speed": 1},
      {"id": "c2", "a": "M",  "b": "OUT", "length": 5, "speed": 2}
    ]
  },
  "convoy":      {"tank": 1, "truck": 2, "robot": 0},
  "soldiers":    {"infantry": 2, "sniper": 1, "artillery": 0},
  "helicopters": {"count": 1, "speed": 10, "cost": 50, "max_uses": 3},
  "parameters":  {"max_towers": 2, "d0": 10, "alpha": 1, "beta": 0.5,
                  "initial_budget": 1000, "rebuild_base_time": 5}
}
```
