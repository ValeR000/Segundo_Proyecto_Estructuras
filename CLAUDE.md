# CLAUDE.md — Segundo_Proyecto_Estructuras

> Memoria compartida del proyecto para Claude (Val, Fab y Serg). Leer al iniciar cada sesión y
> mantener actualizado. Está en el repo: registra aquí lo que hagas para que el resto lo vea.

---

## 1. Contexto del proyecto

Segundo proyecto del curso **Estructuras de Datos**: *"La derrota del dictador General P. Tardo"*.

Aplicación con interfaz gráfica que simula la defensa de un corredor estratégico.
De un lado avanza un convoy de máquinas enemigas; del otro, la resistencia humana.

### Dos grafos independientes
- **GE (grafo elevado):** caminos y puentes por donde se mueven nuestros soldados
  (a pie, en moto o en helicóptero). Sobre GE se colocan las torres defensivas.
- **GM (grafo del laberinto):** corredores por donde avanza el convoy desde la
  entrada hasta la salida.
- Ambos grafos comparten el sistema de coordenadas, pero **no hay aristas entre ellos**.
  Solo se relacionan a través del **alcance de las torres**.

### Qué hace el sistema
- **Antes del combate:** elige las torres usando un MST sobre GE y una puntuación de cobertura.
- **Durante la simulación** (reloj lógico en segundos):
  - los soldados se mueven y atacan;
  - el convoy recalcula su ruta en cada intersección según tiempo + peligro;
  - los puentes se desgastan, se destruyen y se reconstruyen;
  - se gestiona presupuesto y recompensas.
- **Fin:** victoria o derrota.
- El escenario se carga desde un **archivo JSON** elegido por el usuario.

### Algoritmos del curso
BFS, DFS, Prim, Kruskal, Borůvka, Dijkstra, Bellman-Ford, Floyd-Warshall, Ford-Fulkerson.

---

## 2. Equipo y responsabilidades

| Persona | Área | Responsabilidad |
|---------|------|-----------------|
| Val | Backend (Python) | Grafos, algoritmos, modelo, carga de escenarios, simulación, tests |
| Fab | Backend (Python) | Grafos, algoritmos, modelo, carga de escenarios, simulación, tests |
| Serg | Frontend (Pygame) | Interfaz gráfica; organiza `frontend/` como prefiera |

El reparto fino entre Val y Fab dentro del backend aún no está definido (ver Decisiones pendientes).

---

## 3. Reglas de trabajo

1. **Sin librerías de grafos.** Prohibido NetworkX o cualquier librería que resuelva
   algoritmos de grafos. Todo se implementa con estructuras propias y POO
   (clases `Vertex`, `Edge`, `Graph`).
2. **Separación back/front.** El backend nunca importa nada del frontend. Los algoritmos
   deben poder probarse sin ejecutar Pygame. Lógica, algoritmos e interfaz van separados.
3. **Nombres en inglés.** Carpetas, archivos, clases, funciones y variables en inglés.
4. **Comentarios:** en español y mínimos durante el desarrollo; se traducen al inglés al
   final (D17). Val documenta: Claude solo comenta lo poco intuitivo, una decisión o algo
   muy complejo; nada de `# FRONT:` (D37).
5. **No tocar el código de otros sin preguntar a Val.** Especialmente `frontend/` (de Serg)
   y lo que haya escrito Fab.
6. **Commits y push solo con aprobación de Val.**
7. **Antes de crear o modificar, revisar lo que existe.** No borrar ni sobrescribir sin confirmar.
8. **Registrar** cada decisión en detalle en `DESICIONES.md` (y una línea en la sección 4)
   y cada cambio en la sección 7.
9. Cada vez que cambie un método público de Simulation o de una clase que lea el front,
   actualiza docs/guia_front.md.

---

## 4. Decisiones

Detalle completo (fecha, motivo, alternativas, qué afecta) y decisiones pendientes en
**`DESICIONES.md`** (raíz, en el repo). Leerlo al iniciar cada sesión.
Aquí solo una línea por decisión.

- D1 — El frontend importa el backend directamente (sin API).
- D2 — Nombres de carpetas, archivos y código en inglés.
- D3 — Comentarios en inglés en el entregable (modificada por D17).
- D4 — Sin NetworkX ni librerías de grafos; POO propia.
- D5 — Separación lógica / algoritmos / interfaz; el backend nunca importa el frontend.
- D6 — Estructura de carpetas.
- D7 — `.gitignore` inicial.
- D8 — Lista de adyacencia; el mismo objeto `Edge` en ambos extremos.
- D9 — Base `Graph` + `ElevatedGraph` (GE) y `MazeGraph` (GM); siempre no dirigido.
- D10 — Un solo `Vertex` y un solo `Edge` para ambos grafos.
- D11 — Aristas deshabilitadas con `enabled = False`; nunca salen de la lista.
- D12 — Puente = atributos de `Edge` (`is_bridge`, resistencias).
- D13 — `Vertex` con `x`, `y`, `vertex_type` explícitos.
- D14 — `snake_case`; `add_vertex` + `add_edge`, sin `insert`.
- D15 — Excepciones propias en `backend/errors.py` (`ProjectError` y 3 hijas).
- D16 — Se parte de la clase Graph/Node anterior de Val.
- D17 — Comentarios en español y mínimos durante el desarrollo; al final se traducen.
- D18 — Tipos de vértice de GE y GM.
- D19 — Errores sin texto: solo el tipo de error y el dato que falló.
- D20 — Entrega: sin mostrar código ni pruebas; explicar en lenguaje simple.
- D21 — Activar/desactivar una arista ya en ese estado → `InvalidOperationError`.
- D22 — Arista de un vértice a sí mismo → `InvalidDataError`.
- D23 — En GE la coordenada 0 se acepta (⚠ se aparta del enunciado).
- D24 — Arista de GE sin `walk_time` ni `moto_time` → `InvalidDataError`.
- D25 — `_is_number` queda copiada en `EG.py` y `MG.py`.
- D26 — Decisiones en detalle en `DESICIONES.md`; aquí solo el resumen.
- D27 — Archivos de los grafos: `EG.py` y `MG.py`.
- D28 — Código simple: sin list comprehensions; `if` cortos, pero `and`/`or` si queda claro.
- D29 — Una sola clase `Soldier` con `soldier_type`.
- D30 — Una sola clase `Machine` con `machine_type`.
- D31 — Candidato = vértice de GE con `watch_radius` y `height`; `Tower` solo en los elegidos.
- D32 — Base `Transport` con `Foot`, `Motorcycle`, `Helicopter`; el convoy va aparte.
- D33 — Estadísticas fijas en `backend/model/stats.py`.
- D34 — Reconstrucción de puentes con N soldados de la base (simulación).
- D35 — `Convoy` con máquinas, vértice actual y anterior.
- D36 — `Soldier(id, soldier_type, location_id, status="base")` con estados validados.
- D37 — Val documenta; sin `# FRONT:`; Claude solo comenta lo poco intuitivo o complejo.
- D38 — `Tower`: 3 cupos = presentes + reservados; la altura se lee del `Vertex`.
- D39 — `Machine`: `take_damage` devuelve `True` solo en el golpe que la mata.
- D40 — `Convoy(machines, entrance_id)`; `move_to` guarda el anterior; no decide su ruta.
- D41 — Transportes en `transport.py`: `Foot` (1), `Motorcycle` (2, desgasta puentes), `Helicopter` (4, usos).
- D42 — La simulación es en 2D: las distancias no usan la altura z.
- D43 — El front crea su propio `game = Simulation()`; sin instancia global ni `state.py` (S1).
- D44 — `Simulation` es la única puerta del front al backend; el front no cambia su código (S2).
- D45 — `Simulation` arranca como esqueleto: atributos, lecturas y `set_rebuild_soldiers` (S3).
- D46 — JSON por bloques: elevated_graph, maze_graph, convoy, soldiers, helicopters, parameters (J1).
- D47 — Base, candidatos, entrada y salida se marcan con `vertex_type` (J2).
- D48 — Vértices y aristas como objetos con nombres de clave (J3).
- D49 — Todas las claves obligatorias; lo que no aplica va en `null` (J4).
- D50 — Helicópteros: una configuración + `count`; empiezan en la base (J5).
- D51 — Si algo falla se rechaza toda la carga; el escenario actual no cambia (J6).
- D52 — El front abre el archivo y pasa un dict; errores de archivo del front (J7).
- D53 — "Unidades" = soldados iniciales en la base, gratis (J8).
- D54 — Convoy y soldados: cantidades por tipo; ids generados (`tank_1`...) (J9).
- D55 — El loader no revisa el camino entrada → salida; va en la Fase 3 (J10).
- D56 — `build_scenario(data)` en el loader; `Simulation.load_scenario(data)` y atributo `parameters`.
- D57 — `CLAUDE.md` y `DESICIONES.md` en el repo; Val guarda `CLAUDE.local.md` y `DESICIONES.local.md`.

---

## 6. Estructura actual

```
Segundo_Proyecto_Estructuras/
├── .gitignore
├── CLAUDE.md              → memoria compartida de Claude (en el repo)
├── DESICIONES.md          → todas las decisiones y su justificación (en el repo)
├── scenarios/             → los 2 escenarios JSON requeridos
├── docs/                  → manual de usuario, manual técnico, esquema JSON, reporte de IA
│   ├── esquema_json.md    → esquema del JSON de escenario (entregable)
│   └── guia_front.md      → guía del backend para Serg (sí se sube al repo)
├── backend/
│   ├── __init__.py
│   ├── errors.py          → excepciones propias (D15)
│   ├── graphs/            → clases Vertex, Edge, Graph (usadas para GE y GM)
│   │   ├── __init__.py
│   │   ├── vertex.py      → clase Vertex
│   │   ├── edge.py        → clase Edge
│   │   ├── graph.py       → clase base Graph
│   │   ├── EG.py          → ElevatedGraph (GE)
│   │   └── MG.py          → MazeGraph (GM)
│   ├── structures/        → estructuras auxiliares (cola de prioridad, cola de eventos)
│   ├── algorithms/        → BFS, DFS, MST, Dijkstra... (funciones que reciben un grafo)
│   ├── model/             → entidades del dominio (torre, soldado, máquina, convoy, transportes)
│   │   ├── __init__.py
│   │   ├── stats.py       → tablas fijas de soldados y máquinas
│   │   ├── soldier.py     → clase Soldier
│   │   ├── tower.py       → clase Tower
│   │   ├── machine.py     → clase Machine
│   │   ├── convoy.py      → clase Convoy
│   │   └── transport.py   → Transport, Foot, Motorcycle, Helicopter
│   ├── loader/            → leer y validar el JSON, construir GE y GM
│   │   ├── __init__.py
│   │   └── loader.py      → build_scenario(data)
│   └── simulation/        → reloj lógico, movimiento, combate, puentes, presupuesto, condiciones de fin
│       ├── __init__.py
│       └── simulation.py  → clase Simulation (puerta del front)
├── frontend/              → interfaz Pygame (vacía; la organiza Serg)
└── tests/                 → tests de algoritmos que corren sin Pygame
```

Las demás carpetas hoja contienen solo `.gitkeep`.

---

## 7. Registro de cambios

### 2026-11-25 — Estructura inicial del repositorio
- **Qué:** Se creó la estructura de carpetas, un `.gitkeep` en cada carpeta vacía,
  `.gitignore` y este `CLAUDE.md`.
- **Dónde:** `scenarios/`, `docs/`, `backend/{graphs,structures,algorithms,model,loader,simulation}/`,
  `frontend/`, `tests/`, `.gitignore`, `CLAUDE.md`.
- **Por qué:** Primera tarea pedida por Val: dejar el esqueleto del proyecto antes de
  empezar a programar. El repo estaba vacío (sin commits ni archivos), así que no se
  modificó ni borró nada existente.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-27 — Fase 2, Parte 1: errores
- **Qué:** Se creó `backend/errors.py` con `GraphProjectError` (base), `NotFoundError`,
  `InvalidOperationError` e `InvalidDataError`. Se crearon `backend/__init__.py` y
  `backend/graphs/__init__.py` (vacíos) para poder importar los paquetes.
  Se registraron las decisiones D8–D16 y tres nuevas decisiones pendientes.
- **Dónde:** `backend/errors.py`, `backend/__init__.py`, `backend/graphs/__init__.py`, `CLAUDE.md`.
- **Por qué:** Primera parte de la Fase 2 pedida por Val (decisión D15).
- **Nota:** `backend/graphs/.gitkeep` sigue ahí; ya no hace falta porque la carpeta tiene
  `__init__.py`, pero no se borró sin confirmar.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-27 — Fase 2, Parte 2: Vertex
- **Qué:** Se creó `backend/graphs/vertex.py` con la clase `Vertex` (solo constructor:
  `id`, `x`, `y`, `vertex_type`, `connections = []`). Se borró `backend/graphs/.gitkeep`
  (sobraba por el `__init__.py`; Val lo aprobó). Se registraron D17 (comentarios en
  español y mínimos) y D18 (tipos de vértice); D3 quedó anotada como modificada por D17.
- **Dónde:** `backend/graphs/vertex.py`, `backend/graphs/.gitkeep` (borrado), `CLAUDE.md`.
- **Por qué:** Parte 2 de la Fase 2 pedida por Val.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-27 — Fase 2, Parte 3: Edge y Graph base
- **Qué:**
  - Corrección en `backend/errors.py`: el ejemplo de `InvalidOperationError` decía
    "duplicate vertex" (eso es `InvalidDataError`, D15). Ahora dice "rebuilding a bridge
    that is not destroyed", y el de `InvalidDataError` menciona "a duplicate id".
  - `backend/graphs/edge.py`: clase `Edge` (`id`, `a`, `b`, `enabled`; GE: `walk_time`,
    `moto_time`, `is_bridge`, `max_resistance`, `current_resistance`; GM: `length`, `speed`)
    con `travel_time()` y `other_end()`. `current_resistance` arranca igual a `max_resistance`.
  - `backend/graphs/graph.py`: clase base `Graph` (`vertices`, `edges`) con `add_vertex`,
    `add_edge`, `get_vertex`, `get_edge`, `neighbors`, `enable_edge`, `disable_edge`.
    `add_vertex`/`add_edge` reciben objetos `Vertex`/`Edge` ya creados.
    `neighbors(id)` devuelve una lista de tuplas `(id_vecino, edge)` solo con aristas habilitadas.
  - Validaciones: id repetido → `InvalidDataError`; arista hacia vértice inexistente o pedir
    algo inexistente → `NotFoundError`. Se valida todo antes de modificar el estado.
- **Dónde:** `backend/errors.py`, `backend/graphs/edge.py`, `backend/graphs/graph.py`, `CLAUDE.md`.
- **Por qué:** Parte 3 de la Fase 2 pedida por Val. Probado en consola, sin crear archivos.
- **Abierto para Val:** `enable_edge`/`disable_edge` no fallan si la arista ya está en ese
  estado; `travel_time()` no valida `speed` (irá en `MazeGraph`); no se impide una arista
  de un vértice a sí mismo.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-27 — Fase 2, Parte 4: ElevatedGraph y MazeGraph
- **Qué:**
  - `backend/graphs/elevated_graph.py`: `ElevatedGraph(Graph)` con `get_base()`,
    `get_candidates()`, `get_helipads()`. Valida al agregar vértice: coordenadas finitas y > 0,
    `vertex_type` válido, una sola base. Al agregar arista: `walk_time`/`moto_time` > 0 si no son
    `None`; si `is_bridge`, `max_resistance` entero > 0.
  - `backend/graphs/maze_graph.py`: `MazeGraph(Graph)` con `get_entrance()`, `get_exit()`.
    Valida al agregar vértice: coordenadas finitas, `vertex_type` en entrance/exit/None, una sola
    entrada y una sola salida. Al agregar arista: `length` y `speed` > 0 (obligatorios).
  - Ambas sobrescriben `add_vertex`/`add_edge`: primero sus validaciones, luego `super()` (que
    valida id repetido y vértices inexistentes). Guardan `base_id` / `entrance_id` / `exit_id`
    solo después de que `super()` agregó el vértice. Errores sin texto (D19).
  - Registradas D19 (errores sin texto) y D20 (forma de entrega); D15 actualizada con el
    renombre a `ProjectError`.
- **Dónde:** `backend/graphs/elevated_graph.py`, `backend/graphs/maze_graph.py`, `CLAUDE.md`.
- **Por qué:** Parte 4 de la Fase 2 pedida por Val.
- **Abierto para Val:** coordenada 0 rechazada en GE ("positivas" estricto); una arista GE con
  `walk_time` y `moto_time` ambos en `None` se acepta; `_is_number` está repetida en los dos
  archivos; `get_edge` en `graph.py` todavía usa mensaje de texto (lo cambia Val).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Respuestas a preguntas abiertas y `DESICIONES.md`
- **Qué:**
  - `graph.py`: `enable_edge`/`disable_edge` lanzan `InvalidOperationError` si la arista ya
    está en ese estado, con comentario `# FRONT:` (D21); `add_edge` rechaza `a == b` con
    `InvalidDataError` (D22).
  - `EG.py`: coordenadas ≥ 0 (D23); rechaza arista con `walk_time` y `moto_time` en `None` (D24).
    Se restauró `self.base_id = None` en `__init__`: faltaba tras el commit `3f06fec` y hacía
    fallar `add_vertex` con `AttributeError`.
  - Se creó `DESICIONES.md` con las secciones 4 y 5 de `CLAUDE.md` (sacadas de aquí) más
    D21–D27; se agregó a `.gitignore`.
- **Dónde:** `backend/graphs/graph.py`, `backend/graphs/EG.py`, `DESICIONES.md`, `.gitignore`, `CLAUDE.md`.
- **Por qué:** Val respondió las preguntas abiertas de las Partes 3 y 4. `get_edge` ya lo
  cambió Val (sin texto); `_is_number` se deja repetida (D25).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Fase 3 (modelo), Parte 1: Vertex, estadísticas y Soldier
- **Qué:**
  - `vertex.py`: nuevos atributos `watch_radius` y `height` (`None` por defecto).
  - `EG.py`: un `tower_candidate` debe tener `watch_radius` número > 0 y `height` número ≥ 0;
    los demás vértices deben tenerlos en `None`. Cada `raise` nuevo con su `# FRONT:`.
  - `backend/model/stats.py`: `SOLDIER_STATS` y `MACHINE_STATS` con los valores del enunciado.
  - `backend/model/soldier.py`: clase `Soldier` (`id`, `soldier_type`, `status`, `location_id`
    y las estadísticas copiadas de la tabla).
  - `backend/model/__init__.py` (vacío).
  - `DESICIONES.md`: D19/D22/D23/D24/D26 ampliadas; nuevas D28–D36; pendientes actualizados.
  - `CLAUDE.md`: sección 4 resumida (una línea por decisión); reglas 4 y 8 actualizadas.
- **Dónde:** `backend/graphs/vertex.py`, `backend/graphs/EG.py`, `backend/model/`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Parte 1 del modelo pedida por Val.
- **Abierto para Val:** `backend/model/.gitkeep` ya sobra (no se borró); los `raise` anteriores
  de `graph.py`, `EG.py` y `MG.py` aún no tienen `# FRONT:` y algunas condiciones largas
  con `or` no siguen D28 (código de Val, no se tocó).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Sin `# FRONT:` y limpieza de `.gitkeep`
- **Qué:** Se quitaron todos los comentarios `# FRONT:` de `graph.py`, `EG.py` y `soldier.py`
  (D37). Se borró `backend/model/.gitkeep` (sobraba por el `__init__.py`; Val lo aprobó).
  No se adaptaron las condiciones largas del código de Val. Registrada D37; D19, D21 y D28
  actualizadas.
- **Dónde:** `backend/graphs/graph.py`, `backend/graphs/EG.py`, `backend/model/soldier.py`,
  `backend/model/.gitkeep` (borrado), `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Pedido de Val.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Menos `if` en la validación de candidatos (EG.py)
- **Qué:** La validación de `watch_radius`/`height` en `ElevatedGraph.add_vertex` pasó de 6 `if`
  a 3, combinando con `or` (mismo comportamiento). D28 aclarada por Val.
- **Dónde:** `backend/graphs/EG.py`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Val veía demasiados `if` en `EG.py`.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Modelo, Parte 2: Tower, Machine y Convoy
- **Qué:** Se crearon `backend/model/tower.py` (`Tower`, `MAX_CAPACITY = 3`),
  `backend/model/machine.py` (`Machine`) y `backend/model/convoy.py` (`Convoy`). Registradas D38–D40.
- **Dónde:** `backend/model/`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Parte 2 del modelo pedida por Val.
- **Resuelto con Val:** `reserve` rechaza a un soldado que ya reservó o ya está presente
  (`InvalidOperationError`); `take_damage` rechaza daño ≤ 0 (`InvalidDataError`).
  `move_to` no valida el vértice (no conoce GM).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-29 — Modelo, Parte 3: transportes
- **Qué:** Se creó `backend/model/transport.py` con `Transport`, `Foot`, `Motorcycle` y
  `Helicopter`. Registrada D41.
- **Dónde:** `backend/model/transport.py`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Parte 3 del modelo pedida por Val (M4).
- **Resuelto con Val:** `wears_bridges` en el padre (aprobado); `_is_number` se deja copiada;
  distancia del helicóptero en 2D (D42). `Helicopter` no valida `location_id`.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-30 — Parte 4: esqueleto de Simulation
- **Qué:** Se creó `backend/simulation/simulation.py` con la clase `Simulation` (atributos, lecturas
  para el front y `set_rebuild_soldiers`) y `backend/simulation/__init__.py` (vacío). Registradas
  D43–D45 (S1–S3); en Pendientes quedan los métodos de acción que faltan.
- **Dónde:** `backend/simulation/`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Parte 4 pedida por Val, para que el front pueda empezar a dibujar.
- **Abierto para Val:** `backend/simulation/.gitkeep` ya sobra (no se borró).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-30 — Parte 5: guía para el front
- **Qué:** Se creó `docs/guia_front.md` (en español, para Serg): cómo crear `Simulation`, regla de
  uso, tabla de lecturas, atributos legibles por clase con sus valores, errores (todos los `raise`
  actuales con mensaje sugerido) y métodos de acción (uno listo, el resto pendientes). Nueva regla 9.
- **Dónde:** `docs/guia_front.md`, `CLAUDE.md`.
- **Por qué:** Parte 5 pedida por Val.
- **Notas:** la clase base se llama `ProjectError` (no `GraphProjectError`); la guía usa el nombre
  real. Como D37 quitó los `# FRONT:`, los mensajes son sugeridos por Claude. Queda un
  `#FRONT:` en `graph.py:77` (código de Val, no se tocó). `docs/.gitkeep` ya sobra (no se borró).
- **Corrección:** Val pidió quitar las tablas de `docs/` (se ven mal); la guía pasó a listas y
  bloques de código, mismo contenido.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-11-30 — Parte 6: esquema del JSON y loader
- **Qué:** `backend/loader/loader.py` con `build_scenario(data)` y `backend/loader/__init__.py`
  (vacío). `Simulation.load_scenario(data)` y atributo `parameters`. `docs/esquema_json.md` (sin
  tablas, con ejemplo dentro del .md). `docs/guia_front.md` actualizada. Registradas D46–D56.
- **Dónde:** `backend/loader/`, `backend/simulation/simulation.py`, `docs/`, `DESICIONES.md`, `CLAUDE.md`.
- **Por qué:** Parte 6 pedida por Val. Probado en consola con dicts (sin crear archivos): carga
  correcta y 13 casos de error; en todos el escenario anterior queda igual.
- **Abierto para Val:** dato del error con la simulación empezada (`"scenario"`); `towers` se vacía al
  cargar; `is_bridge` no se valida como booleano; claves de más se ignoran; significado de
  `d0`/`alpha`/`beta` sin documentar (no está el enunciado en el repo); `backend/loader/.gitkeep`
  ya sobra (no se borró).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-01 — CLAUDE.md y DESICIONES.md al repo; copias personales de Val
- **Qué:** Se crearon `CLAUDE.local.md` y `DESICIONES.local.md` (copias personales de Val, en
  `.gitignore`). `CLAUDE.md` y `DESICIONES.md` se sacaron del `.gitignore` y se subieron al repo
  (commit "archivos"). Se borraron los `.gitkeep` que sobraban en `backend/loader/`,
  `backend/simulation/` y `docs/` (solo en local, sin commit). Registrada D57.
- **Dónde:** `.gitignore`, `CLAUDE.md`, `DESICIONES.md`, `CLAUDE.local.md`, `DESICIONES.local.md`.
- **Por qué:** Pedido de Val: Fab empieza a trabajar en el proyecto.
- **Nota:** el loader, `docs/`, `simulation.py` (cambios) y `tower.py` siguen **sin subir**.
- **Estado:** solo los dos archivos compartidos y `.gitignore` tienen commit y push.
