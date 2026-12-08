# Scenario file schema (JSON)

A scenario is a JSON file with **six blocks**. All blocks and all keys are **required**: if a value does not apply, write `null`; do not leave the key out.

If anything is wrong, the **whole** load is rejected and the scenario that was already loaded does not change.

---

## General structure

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

## 1. `elevated_graph` — elevated graph (GE)

Roads and bridges the soldiers move along. It has two lists: `vertices` and `edges`.

### Each vertex

- **`id`** — text (not a number). Unique within GE.
- **`x`**, **`y`** — number, ≥ 0.
- **`vertex_type`** — text, one of:
  - `"base"` — the soldiers' starting point. There must be **exactly one**.
  - `"tower_candidate"` — a place where a tower can be built.
  - `"transit"` — a waypoint.
  - `"helipad"` — a helipad.
- **`watch_radius`** — watch radius.
  - If it is a `"tower_candidate"`: number > 0.
  - Otherwise: `null`.
- **`height`** — height.
  - If it is a `"tower_candidate"`: number ≥ 0.
  - Otherwise: `null`.

### Each edge

- **`id`** — text (not a number). Unique within GE.
- **`a`**, **`b`** — ids (text) of two different GE vertices.
- **`walk_time`** — time on foot: number > 0, or `null` if it cannot be walked.
- **`moto_time`** — time by motorcycle: number > 0, or `null` if it cannot be ridden.
  - At least one of the two (`walk_time` or `moto_time`) must be a number.
- **`is_bridge`** — `true` if the edge is a bridge, `false` if not.
- **`max_resistance`** — bridge resistance.
  - If it is a bridge: integer > 0.
  - Otherwise: `null`.

Edges have no direction: they can be traveled both ways.

---

## 2. `maze_graph` — maze graph (GM)

Corridors the convoy moves along. It has two lists: `vertices` and `edges`.

### Each vertex

- **`id`** — text (not a number). Unique within GM.
- **`x`**, **`y`** — number.
- **`vertex_type`** — one of:
  - `"entrance"` — the convoy's entrance. There must be **exactly one**.
  - `"exit"` — the exit. There must be **exactly one**.
  - `null` — an ordinary intersection.

### Each edge

- **`id`** — text (not a number). Unique within GM.
- **`a`**, **`b`** — ids (text) of two different GM vertices.
- **`length`** — corridor length: number > 0.
- **`speed`** — convoy speed in that corridor: number > 0.

GE and GM use the same coordinates, but there are no edges between them.

All ids (`id`, `a`, `b`) must be text, for example `"1"` and not `1`. If any of them is not, the load
fails with `InvalidDataError` and the data is that value. Reason: tie-breaks compare ids as text.

---

## 3. `convoy` — enemy machines

Number of machines of each type. Each value is an **integer ≥ 0**, and there must be **at least one machine** in total.

- **`tank`** — tanks (health 200, reward 150).
- **`truck`** — trucks (health 100, reward 100).
- **`robot`** — robots (health 50, reward 50).

Ids are generated automatically: `tank_1`, `tank_2`, `truck_1`... The convoy starts at the GM entrance.

---

## 4. `soldiers` — initial soldiers

These are the "units" the resistance starts with. They appear at the base and **do not cost budget**. Each value is an **integer ≥ 0**.

- **`infantry`** — infantry.
- **`sniper`** — snipers.
- **`artillery`** — artillery.

Ids are generated automatically: `infantry_1`, `sniper_1`...

---

## 5. `helicopters` — helicopters

All helicopters are identical: a single configuration and the quantity are given. They start at the base.

- **`count`** — quantity: integer ≥ 0.
- **`speed`** — speed: number > 0.
- **`cost`** — cost per use: number ≥ 0.
- **`max_uses`** — maximum uses of each helicopter: integer ≥ 1.

Ids are generated automatically: `helicopter_1`, `helicopter_2`...

---

## 6. `parameters` — match parameters

- **`max_towers`** — maximum number of towers that can be built: integer ≥ 1.
- **`d0`** — parameter from the assignment: number > 0.
- **`alpha`** — parameter from the assignment: number ≥ 0.
- **`beta`** — parameter from the assignment: number ≥ 0.
- **`initial_budget`** — initial budget: number ≥ 0.
- **`rebuild_base_time`** — base time to rebuild a bridge: number > 0.

---

## What the load does not check

- That there is a path from the entrance to the exit in GM. That is checked afterwards with a traversal algorithm.

---

## Small example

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
