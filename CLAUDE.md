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

Reparto del backend (2026-12-03, D66–D75): Fab trabaja con su Claude en la rama `backendF`
según la sección 8; Val sigue con grafos, algoritmos, loader, lo que ya existe en `Simulation`,
el grafo dinámico y la navegación reactiva del convoy.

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
   Excepción: el Claude de Fab no puede preguntar; sigue la sección 8 (lo ajeno va a
   `docs/fab/pendientes_fab.md`, lo propio solo si lo creó él).
6. **Commits y push solo con aprobación de Val.**
   Excepción: el Claude de Fab sigue la sección 8 (commit propio en `backendF`, decisiones
   en `docs/fab/DESICIONES_F.md`).
7. **Antes de crear o modificar, revisar lo que existe.** No borrar ni sobrescribir sin confirmar.
   Excepción: el Claude de Fab no puede preguntar; sigue la sección 8 (lo ajeno va a
   `docs/fab/pendientes_fab.md`, lo propio solo si lo creó él).
8. **Registrar** cada decisión en detalle en `DESICIONES.md` (y una línea en la sección 4)
   y cada cambio en la sección 7.
   Excepción: el Claude de Fab sigue la sección 8 (commit propio en `backendF`, decisiones
   en `docs/fab/DESICIONES_F.md`).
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
- D57 — `CLAUDE.md` y `DESICIONES.md` se comparten en el repo.
- D58 — Algoritmos: funciones sueltas en `backend/algorithms/`, un archivo por algoritmo.
- D59 — El peso se pasa como función `weight(edge) -> número`.
- D60 — Camino del convoy en GM con Dijkstra; si la salida no está en la etiqueta, no hay camino.
- D61 — Cola de prioridad: lista con `sorted` (curso), solo tuplas `(costo, id)`.
- D62 — `convoy_weight(edge)` = t(e) + α·P(e); por ahora P(e) = 0.
- D63 — `path` suma `weight(edge)` del camino; destino ausente → `NotFoundError`.
- D64 — `load_scenario` verifica el camino entrada → salida con Dijkstra; si no hay, rechaza toda la carga.
- D65 — Ruta inicial del convoy en `Simulation.convoy_route` y `get_convoy_route()`.
- D66 — Grafo dinámico: GE y GM se editan solo antes de iniciar; al iniciar quedan fijos.
- D67 — El grafo dinámico lo implementa Val en `backend/graphs/`.
- D68 — Cada edición valida sus reglas; camino, ruta, MST y torres se recalculan una vez al iniciar.
- D69 — Fab trabaja en la rama `backendF` (desde `backendV`); Val revisa y fusiona.
- D70 — El Claude de Fab hace commit y push a `backendF` al terminar cada parte.
- D71 — Decisiones de Fab numeradas F1, F2… (en `DESICIONES_F.md`, D75).
- D72 — El convoy avanza por `get_convoy_route()`; luego `choose_next_edge(gm, current_id, previous_id, weight)` de Val.
- D73 — Ref = Rbase·(1+βz) lo crea el Claude de Fab en un solo lugar; Val lo importa.
- D74 — Las estadísticas siguen como constantes en `stats.py`.
- D75 — El Claude de Fab no edita `CLAUDE.md` ni `DESICIONES.md`; usa `CLAUDE_F.md` y `DESICIONES_F.md` (en `docs/fab/`, D109).
- D76 — Nadie escribe `# FRONT:` (corregida por D81); errores según D37.
- D77 — Regla G con `ProjectError` (D15); verificar nombres en el código antes de usarlos.
- D78 — Excepción a las reglas 6 y 8 para el Claude de Fab; nuevo encabezado de `DESICIONES.md`.
- D79 — Contrato `reset_fab_state()`: Fab lo crea; Val lo llama desde `load_scenario` al fusionar.
- D80 — El Claude de Fab documenta sus métodos y errores en `docs/guia_front.md`.
- D81 — D37 vigente para todo el proyecto: ningún `# FRONT:` (corrige D76); errores solo en `guia_front.md`.
- D82 — El Claude de Fab solo borra o sobrescribe lo que él creó en `backendF` (registrado con ⚠️).
- D83 — La sección 6 lista `CLAUDE_F.md`, `DESICIONES_F.md` y `docs/pendientes_fab.md` (ahora en `docs/fab/`, D109).
- D84 — MST con Prim desde la base (`prim.py`, desde cero); la componente son las claves de la etiqueta.
- D85 — Peso del MST: `mst_weight` (tiempo a pie); aristas solo de moto no entran a TE.
- D86 — Desempate del MST: tuplas `(walk_time, id_arista, id_vecino)`; gana el id de arista menor.
- D87 — La propuesta de torres se calcula cuando el usuario la pide; al iniciar se recalcula siempre.
- D88 — `walk_weight` de `prim.py` pasa a `mst_weight` (distinta de la `walk_weight` de Fab).
- D89 — Pruebas de algoritmos en `tests/` con `unittest` (`python -m unittest discover tests -v`).
- D90 — `plan_defense()` crea las torres al pedir la propuesta (se pueden mandar soldados antes de iniciar).
- D91 — Al iniciar solo se recalcula si la propuesta no existe o está vieja (`proposal_outdated`); modifica D87.
- D92 — Sin ninguna torre no se puede iniciar (`InvalidOperationError("towers")`).
- D93 — `select_towers` en `towers.py` (S(p) = C(p)/(1 + D_T/d0)); `plan_defense()` en `simulation.py`.
- D94 — Torre que desaparece: presentes a la base; con reservados, error y nada cambia.
- D95 — `prepare_start()`: chequeo previo al inicio; lo llamará la línea `# VAL:` del `start()` de Fab.
- D96 — Grafo dinámico: agregar y quitar vértices y aristas en GE y GM; para cambiar un dato se quita y se agrega.
- D97 — Quitar un vértice quita también sus aristas.
- D98 — La base no se puede quitar (`InvalidOperationError(base_id)`).
- D99 — Entrada y salida se pueden quitar; al iniciar se exigen y se recalcula la ruta (`route_outdated`).
- D100 — Cualquier edición cancela todas las órdenes pendientes; el soldado se queda donde estaba.
- D101 — Quitar un vértice con torre: sus presentes vuelven a la base y la torre se borra.
- D102 — `preview_edit()` avisa antes del cambio a quién afectaría.
- D103 — `plan_defense()` cancela las órdenes hacia torres que desaparecen (modifica D94).
- D104 — PENDIENTE al fusionar: cancelar también `self.trips` / `self.flights` y devolver al soldado a su origen.
- D105 — Sin escenario: `InvalidOperationError("scenario")` en todos lados (modifica D93).
- D106 — Loader: `build_elevated_vertex/edge` y `build_maze_vertex/edge` reutilizables.
- D107 — Se aprueba `"helipad"`: los helipuertos son recogida y destino sin límite (F36, F45).
- D108 — Fusión de `backendF` con `git merge --no-ff` (sin squash): se conservan los commits de Fab.
- D109 — Los archivos de Fab pasan a `docs/fab/` (modifica D75 y D83).
- D110 — `backendF` sigue activa; antes de trabajar, `git merge origin/backendV` en `backendF`.
- D111 — Cancelar una orden deshace traslados y vuelos: el soldado vuelve a su origen (implementa D104).
- D112 — `load_scenario` llama `reset_fab_state()`; `start()` llama `prepare_start()` (D79, D95).
- D113 — Pruebas de Fab con torres a mano: `use_manual_towers` deja la propuesta hecha; solo cambian las pruebas.
- D114 — Quitar un helipuerto: sus soldados parados vuelven a la base; `preview_edit` los avisa.
- D115 — Ids de vértices y aristas (y `a`, `b`) son texto; si no, `InvalidDataError(valor)`.
- D116 — El front usa `_check_counts`, `_check_helicopters` y `_check_parameters`: no se renombran.
- D117 — `get_time_limit()` devuelve `TIME_LIMIT`; el front no escribe el 300.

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
│   ├── guia_front.md      → guía del backend para Serg (sí se sube al repo)
│   └── fab/               → archivos de trabajo del Claude de Fab (D109)
│       ├── CLAUDE_F.md            → su memoria de trabajo
│       ├── DESICIONES_F.md        → sus decisiones F1, F2…
│       ├── pendientes_fab.md      → lo que necesitaba de archivos de Val
│       └── reporte_para_valery.md → su reporte de la rama backendF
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
│   │   ├── __init__.py
│   │   ├── dijkstra.py    → dijkstra(graph, start, weight)
│   │   ├── prim.py        → prim(graph, start, weight), mst_weight(edge)
│   │   ├── path.py        → path(graph, label, destination, weight)
│   │   ├── towers.py      → select_towers(...): selección de torres con S(p)
│   │   └── danger.py      → convoy_weight(edge)
│   ├── model/             → entidades del dominio (torre, soldado, máquina, convoy, transportes)
│   │   ├── __init__.py
│   │   ├── stats.py       → tablas fijas de soldados y máquinas; effective_range (Ref, de Fab)
│   │   ├── soldier.py     → clase Soldier
│   │   ├── tower.py       → clase Tower
│   │   ├── machine.py     → clase Machine
│   │   ├── convoy.py      → clase Convoy
│   │   └── transport.py   → Transport, Foot, Motorcycle, Helicopter
│   ├── loader/            → leer y validar el JSON, construir GE y GM
│   │   ├── __init__.py
│   │   └── loader.py      → build_scenario(data); el front usa _check_counts, _check_helicopters y
│   │                        _check_parameters: no se renombran ni cambian sus parámetros (D116)
│   └── simulation/        → reloj lógico, movimiento, combate, puentes, presupuesto, condiciones de fin
│       ├── __init__.py
│       └── simulation.py  → clase Simulation (puerta del front)
├── frontend/              → interfaz Pygame (vacía; la organiza Serg)
└── tests/                 → tests de algoritmos que corren sin Pygame (unittest, D89)
    ├── __init__.py
    ├── helpers.py         → use_manual_towers(game, ids): torres a mano con la propuesta hecha (D113)
    ├── test_dijkstra.py   → Dijkstra, path y load_scenario (Partes 7.1 y 7.2)
    ├── test_prim.py       → Prim y D_T con path (Parte 9)
    ├── test_towers.py     → select_towers, plan_defense y prepare_start (Parte 10)
    ├── test_dynamic.py    → grafo dinámico (Parte 13) y cancelación de traslados y vuelos (Parte 14)
    ├── test_clock.py      → reloj lógico (Fab)
    ├── test_budget.py     → compras y presupuesto (Fab)
    ├── test_combat.py     → combate (Fab)
    ├── test_end.py        → condiciones de fin (Fab)
    ├── test_convoy.py     → movimiento del convoy (Fab)
    ├── test_helicopter.py → helicópteros (Fab)
    ├── test_ground.py     → traslados a pie y en moto (Fab)
    └── test_bridges.py    → puentes dinámicos (Fab)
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
  `#FRONT:` en `graph.py:77` (código de Val, no se tocó).
- **Corrección:** Val pidió quitar las tablas de `docs/` (se ven mal); la guía pasó a listas y
  bloques de código, mismo contenido.
- **Estado:** subido al repo (2026-12-01).

### 2026-12-01 — CLAUDE.md y DESICIONES.md al repo
- **Qué:** `CLAUDE.md` y `DESICIONES.md` se sacaron del `.gitignore` y se subieron al repo para
  compartirlos con el equipo. Se subió `docs/guia_front.md` y se borró `docs/.gitkeep`. Registrada D57.
- **Dónde:** `.gitignore`, `CLAUDE.md`, `DESICIONES.md`, `docs/`.
- **Por qué:** Fab empieza a trabajar en el proyecto.

### 2026-12-01 — Esquema del JSON y loader
- **Qué:** `backend/loader/loader.py` con `build_scenario(data)` y `backend/loader/__init__.py`.
  `Simulation.load_scenario(data)` y atributo `parameters`. `docs/esquema_json.md`. Registradas D46–D56.
- **Dónde:** `backend/loader/`, `backend/simulation/`, `docs/esquema_json.md`.
- **Por qué:** cargar el escenario desde el JSON que el front lee.
- **Abierto:** dato del error al cargar con la simulación empezada (`"scenario"`); `towers` se vacía
  al cargar; `is_bridge` no se valida como booleano; claves de más se ignoran; significado de
  `d0`/`alpha`/`beta` sin documentar.

### 2026-12-02 — Parte 7.1: Dijkstra, camino y peso del convoy
- **Qué:** `backend/algorithms/dijkstra.py` (`dijkstra(graph, start, weight)`, del código del curso),
  `backend/algorithms/path.py` (`path(graph, label, destination, weight)`),
  `backend/algorithms/danger.py` (`convoy_weight(edge)`) y `backend/algorithms/__init__.py`.
  Registradas D58–D63.
- **Dónde:** `backend/algorithms/`.
- **Por qué:** Parte 7.1 pedida por Val. Probado en consola con un GM pequeño: con camino, salida
  aislada (`NotFoundError`) y dos rutas de distinto costo (elige la más barata y cambia si se
  cierra un corredor).
- **Corrección:** nombres de variables pasados a inglés (`label`, `pending`, `settled`...) y
  borrado `backend/algorithms/.gitkeep`.

### 2026-12-02 — Parte 7.2: verificación entrada → salida en `load_scenario`
- **Qué:** `Simulation.load_scenario` corre `dijkstra` + `path` sobre el GM nuevo antes de reemplazar
  el estado; atributo `convoy_route` y `get_convoy_route()`. `docs/guia_front.md` actualizada.
  Registradas D64–D65.
- **Dónde:** `backend/simulation/simulation.py`, `docs/guia_front.md`.
- **Por qué:** Parte 7.2 pedida por Val. Probado en consola: con camino guarda la ruta más barata;
  sin camino lanza `NotFoundError` con la salida y el escenario anterior queda igual.

### 2026-12-03 — Parte 8: reparto del backend con el Claude de Fab (sin código)
- **Qué:** Registradas D66–D75 (grafo dinámico solo antes de iniciar, rama `backendF`, archivos
  propios del Claude de Fab, contratos `choose_next_edge` y Ref). Nueva sección 8 "TRABAJO DEL
  CLAUDE DE FAB". Sección 2 actualizada con el reparto; en Pendientes, el reparto sale y entran el
  grafo dinámico y `choose_next_edge`.
- **Dónde:** `CLAUDE.md`, `DESICIONES.md`.
- **Por qué:** Parte 8 pedida por Val: Fab deja a su Claude trabajando solo en su parte.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-03 — Parte 8.1: ajustes a la sección 8 (sin código)
- **Qué:** Regla G: sin `# FRONT:`, errores según D37, `ProjectError` y verificar nombres. Excepción
  bajo las reglas 6 y 8. Contrato `reset_fab_state()` en la sección F. `docs/guia_front.md`: métodos
  y errores de Fab. Nuevo encabezado de `DESICIONES.md`. Registradas D76–D80. El comentario de
  `dijkstra.py` (línea 17) ya decía "de menor a mayor": no se tocó.
- **Dónde:** `CLAUDE.md`, `DESICIONES.md`.
- **Por qué:** Parte 8.1 pedida por Val, para quitar contradicciones de la sección 8.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-03 — Parte 8.2: últimos ajustes (sin código, salvo un comentario)
- **Qué:** D76 corregida: nadie escribe `# FRONT:`. Quitado el comentario `#FRONT:` de
  `backend/graphs/graph.py` (`enable_edge`; el código no cambió). Excepción bajo las reglas 5 y 7;
  en la sección 8 (A), el Claude de Fab solo borra o sobrescribe lo que él creó. Sección 6 con
  `CLAUDE_F.md`, `DESICIONES_F.md` y `docs/pendientes_fab.md`. Registradas D81–D83.
- **Dónde:** `CLAUDE.md`, `DESICIONES.md`, `backend/graphs/graph.py`.
- **Por qué:** Parte 8.2 pedida por Val.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-03 — Parte 9: Prim (MST de la componente de la base)
- **Qué:** `backend/algorithms/prim.py` con `mst_weight(edge)` y `prim(graph, start, weight)`.
  `path.py` no se tocó: D_T(B,p) sale de `path` con la etiqueta de Prim y `mst_weight`.
  Registradas D84–D87.
- **Dónde:** `backend/algorithms/prim.py`, `DESICIONES.md`.
- **Por qué:** Parte 9 pedida por Val. Probado en consola con un GE pequeño: vértice desconectado
  fuera de la etiqueta; vértice solo de moto fuera; empate de `walk_time` gana la arista de id
  menor aunque se descubra después; D_T(B,D) a tres saltos = suma de los tiempos a pie; con la
  arista ganadora deshabilitada, gana la otra.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — Parte 9.1: ajustes a `prim.py` (sin cambiar el algoritmo)
- **Qué:** `walk_weight` renombrada a `mst_weight` en `prim.py`, D84–D87 y los `CLAUDE`. El comentario
  de la base pasó a la línea de `if edge_id is None`; el de `if current in settled` dice que salta
  los vértices que ya están en el árbol. Registrada D88.
- **Dónde:** `backend/algorithms/prim.py`, `DESICIONES.md`.
- **Por qué:** Parte 9.1 pedida por Val. Las 4 pruebas de la Parte 9 se repitieron y siguen bien.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — Parte 9.2: pruebas de Dijkstra y Prim guardadas
- **Qué:** `tests/__init__.py` (vacío), `tests/test_dijkstra.py` (5 pruebas: con camino, salida
  aislada, dos rutas que cambian al cerrar un corredor, `load_scenario` con camino y sin camino con
  el escenario anterior intacto) y `tests/test_prim.py` (4 pruebas de la Parte 9). Registrada D89;
  sale de Pendientes el framework de tests.
- **Dónde:** `tests/`, `DESICIONES.md`.
- **Por qué:** Parte 9.2 pedida por Val. `python -m unittest discover tests -v`: 9 de 9 pasan.
- **Nota:** `tests/.gitkeep` ya sobra (no se borró).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — Parte 10: selección de torres y propuesta de defensa
- **Qué:** `backend/algorithms/towers.py` con `select_towers(...)` (y `watched_edges`, que da los
  corredores que vigila un candidato). En `Simulation`: atributos `proposal` y `proposal_outdated`
  (también se reinician en `load_scenario`), y métodos `plan_defense()`, `get_proposal()` y
  `prepare_start()`. `docs/guia_front.md` actualizada. `tests/test_towers.py` (10 pruebas).
  Registradas D90–D95; D87 modificada por D91.
- **Dónde:** `backend/algorithms/towers.py`, `backend/simulation/simulation.py`, `docs/guia_front.md`,
  `tests/test_towers.py`, `DESICIONES.md`.
- **Por qué:** Parte 10 pedida por Val. `python -m unittest discover tests -v`: 19 de 19 pasan.
- **Abierto:** nadie pone todavía `proposal_outdated` en `True` (lo hará el grafo dinámico; resuelto en la Parte 13).
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — Parte 13: grafo dinámico (solo antes de iniciar)
- **Qué:**
  - `graph.py`: `remove_edge(edge_id)` y `remove_vertex(vertex_id)`. `EG.py`: no deja quitar la base.
    `MG.py`: al quitar la entrada o la salida, `entrance_id` / `exit_id` vuelven a `None`.
  - `loader.py`: `build_elevated_vertex`, `build_elevated_edge`, `build_maze_vertex`,
    `build_maze_edge` (las usan `_build_*` y `Simulation`), con la aprobación de Val.
  - `simulation.py`: los 8 métodos de edición, `preview_edit()`, atributo `route_outdated` (se
    reinicia en `load_scenario`), `prepare_start()` recalcula la ruta si hace falta, `plan_defense()`
    cancela órdenes en vez de dar error y usa `InvalidOperationError("scenario")`. Ayudantes privados
    `_check_editable`, `_pending_orders`, `_cancel_orders`, `_remove_tower`, `_after_edit`.
  - `docs/guia_front.md` actualizada. `tests/test_dynamic.py` (8 pruebas); en `test_towers.py` la
    prueba del soldado reservado ahora espera la orden cancelada.
  - Registradas D96–D106; D66 implementada; D93 y D94 modificadas.
- **Dónde:** `backend/graphs/`, `backend/loader/loader.py`, `backend/simulation/simulation.py`,
  `docs/guia_front.md`, `tests/`, `DESICIONES.md`.
- **Por qué:** Parte 13 pedida por Val. `python -m unittest discover tests -v`: 27 de 27 pasan.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — D104 ampliada (sin código)
- **Qué:** D104 ahora dice que, al cancelar una orden en `backendF`, además de borrar el viaje o vuelo
  hay que devolver al soldado a su origen (status según el lugar; si era torre, a `tower.soldiers`, o
  a la base si la torre ya no existe o está llena). Anotado que `"helipad"` no es un estado válido de
  `Soldier` hoy.
- **Dónde:** `DESICIONES.md`.
- **Por qué:** Pedido de Val: el `_board()` de Fab saca al soldado de su lugar al dar la orden.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-05 — Parte 14: fusión de `backendF` en `backendV`
- **Qué:**
  - `git merge --no-ff --no-commit origin/backendF`. Conflictos solo en `simulation.py` y `guia_front.md`:
    en los dos se conservó todo (código de Val primero y luego el bloque `# --- Parte de Fab ---`;
    imports sin repetir).
  - `git mv` de `CLAUDE_F.md`, `DESICIONES_F.md`, `docs/reporte_para_valery.md` y `docs/pendientes_fab.md`
    a `docs/fab/`; rutas actualizadas.
  - Integraciones: `reset_fab_state()` en `load_scenario`; `prepare_start()` en `start()`;
    `_cancel_trips_and_flights`, `_release_seats` y `_return_soldier` (las usan `_after_edit` y
    `plan_defense`); `_pending_orders` incluye traslados y vuelos; `"helipad"` en `STATUSES`.
  - `tests/test_dynamic.py`: 2 pruebas nuevas (traslado desde torre y vuelo, ambos cancelados por una edición).
  - `docs/guia_front.md` y `docs/fab/pendientes_fab.md` actualizados. Sección 8 reescrita. Registradas D107–D112.
- **Dónde:** `backend/simulation/simulation.py`, `backend/model/soldier.py`, `tests/test_dynamic.py`,
  `docs/`, `CLAUDE.md`, `DESICIONES.md`.
- **Por qué:** Parte 14 pedida por Val. `python -m unittest discover tests`: 116 pruebas; pasan las 29 de
  Val; fallan 17 de Fab porque crean torres a mano y ahora `start()` llama `prepare_start()` (Pendientes).
- **Estado:** fusión preparada sin commit; pendiente de revisión y commit de Val.

### 2026-12-07 — Limpieza de `.gitkeep`
- **Qué:** Se borró `tests/.gitkeep` (la carpeta ya tiene archivos). `frontend/.gitkeep` y
  `scenarios/.gitkeep` ya estaban borrados en local. Se conservan `backend/structures/.gitkeep` y
  `frontend/media/images/units/.gitkeep` porque esas carpetas siguen vacías.
- **Dónde:** `tests/`, `frontend/`, `scenarios/`.
- **Por qué:** Pedido de Val.
- **Estado:** sin commit; pendiente de aprobación de Val.

### 2026-12-07 — Parte 15: arreglos después de la fusión
- **Qué:**
  - `tests/helpers.py` con `use_manual_towers(game, ids)`; la usan `test_bridges.py`, `test_ground.py` y
    `test_helicopter.py` en lugar de crear `Tower` a mano. Las 17 pruebas de Fab vuelven a pasar.
  - `simulation.py`: al quitar un helipuerto, sus soldados parados vuelven a la base y `preview_edit` los
    lista en `"back_to_base"` (`_standing_at_helipad`); nuevo `get_time_limit()`.
  - `loader.py`: `_check_ids` en las cuatro funciones de construcción (ids, `a` y `b` deben ser texto).
  - `tests/test_dynamic.py`: 3 pruebas nuevas (helipuerto, carga con id entero, arista con extremo entero).
  - `docs/guia_front.md` y `docs/esquema_json.md` actualizados. Registradas D113–D117.
- **Dónde:** `backend/loader/loader.py`, `backend/simulation/simulation.py`, `tests/`, `docs/`, `DESICIONES.md`.
- **Por qué:** Parte 15 pedida por Val.
- **Abierto:** `scenarios/PEAKKKK.json` (sin seguimiento) usa ids enteros y ya no carga. El editor del front
  crea ids enteros: falla `test_frontend_game_flow` (código de Serg, no se tocó).
- **Estado:** sin commit; pendiente de aprobación de Val.

---

## 8. TRABAJO DEL CLAUDE DE FAB

> Esta sección es para ti, el Claude Code de Fab. Decisiones relacionadas: D66–D75 y D107–D112 en
> `DESICIONES.md`.

### 0. Estado (2026-12-05, Parte 14)
- Tus 8 tareas están **hechas y fusionadas** en `backendV` (D108).
- Tus archivos están en **`docs/fab/`**: `docs/fab/CLAUDE_F.md`, `docs/fab/DESICIONES_F.md`,
  `docs/fab/pendientes_fab.md` y `docs/fab/reporte_para_valery.md`. **Nunca** los vuelvas a crear en la raíz
  ni en `docs/` (D109).
- **Antes de cualquier trabajo nuevo**, en `backendF`: `git fetch` y `git merge origin/backendV` (D110).
  Si hay conflictos en archivos de Val, no los resuelvas cambiando su código: anótalo en
  `docs/fab/pendientes_fab.md` y detente.
- `"helipad"` quedó aprobado y está en `STATUSES` (D107).
- 17 de tus pruebas fallan tras la fusión: crean torres a mano y ahora `start()` llama `prepare_start()`,
  que recalcula la propuesta (ver Pendientes de `DESICIONES.md`). No las cambies sin que Val lo decida.

### A. Situación
- Fab no está disponible. Trabajas solo; no hay a quién preguntar.
- Al empezar cada sesión, lee primero `docs/fab/CLAUDE_F.md` y `docs/fab/DESICIONES_F.md` para saber en qué ibas.
- Antes de empezar, lee todo este `CLAUDE.md`, `DESICIONES.md`, `docs/guia_front.md` y
  `docs/esquema_json.md`.
- Si algo no está cubierto aquí: elige la opción MÁS SIMPLE que no toque archivos de Val,
  regístrala como decisión F en `docs/fab/DESICIONES_F.md` con su motivo, y sigue.
- Si una tarea exige tocar un archivo de Val: NO lo toques. Anótala en `docs/fab/pendientes_fab.md`
  (qué necesitas, en qué archivo, para qué parte) y pasa a la siguiente tarea.
- Solo puedes borrar o sobrescribir archivos y código que TÚ MISMO creaste en `backendF`;
  nada que existiera antes de crear `backendF`. Registra cada borrado o sobrescritura en
  `docs/fab/DESICIONES_F.md` con estado ⚠️.

### B. Git
- Trabaja solo en `backendF`. Al terminar cada parte: commit y push a `origin backendF`.
- Única fusión permitida: `git merge origin/backendV` dentro de `backendF` (D110).
- PROHIBIDO: push a `backendV` o `main`, cualquier otro merge, rebase, `push --force`, borrar ramas,
  reescribir historial.

### C. Archivos de Val — SOLO LECTURA (no editar, no borrar, no renombrar)
- `CLAUDE.md` completo y `DESICIONES.md` completo. No los edites en nada.
- `backend/graphs/` (todo).
- `backend/algorithms/` (todo).
- `backend/loader/` (todo).
- `backend/errors.py`. Si necesitas un error nuevo, anótalo en `docs/fab/pendientes_fab.md` y mientras
  tanto usa uno de los existentes.
- `docs/esquema_json.md`.
- En `backend/simulation/simulation.py`: todo lo que está ANTES del bloque `# --- Parte de Fab ---`
  (incluidos `prepare_start`, `plan_defense`, el grafo dinámico y `_cancel_trips_and_flights`,
  `_release_seats`, `_return_soldier`) y las dos líneas de integración dentro de tu bloque:
  `self.prepare_start()` en `start()` y `self.reset_fab_state()` en `load_scenario`.

### D. Archivos tuyos
- `backend/simulation/simulation.py`: tu bloque `# --- Parte de Fab ---` (salvo las líneas de C).
- `backend/model/` (`soldier`, `tower`, `machine`, `convoy`, `transport`, `stats`): puedes AGREGAR
  métodos y atributos. No cambies ni borres los existentes (los usan el front y el peligro de Val).
  En especial, no cambies el significado de `Soldier.status`, `Soldier.location_id`,
  `Tower.soldiers` ni `Tower.reserved`.
- `backend/structures/`: lo que necesites crear.
- `tests/`: pruebas de tus partes.
- `docs/guia_front.md`: documentas ahí tus métodos y tus errores; solo agregas o actualizas
  tus secciones.
- `docs/fab/` (todo): `CLAUDE_F.md` (memoria, contrato de Ref y "Avance de Fab"), `DESICIONES_F.md`
  (cada decisión F con número, motivo, alternativas y estado ✅ / ❌ / ⚠️, y el resumen final),
  `pendientes_fab.md` y `reporte_para_valery.md`. Se suben con cada commit a `backendF`.
- Puedes LLAMAR a `dijkstra`, `path` y `convoy_weight`, pero no modificarlos. Tus funciones de peso
  para soldados (`walk_weight`, `moto_weight`) siguen en tu bloque, no en `backend/algorithms/`.

### E. Tareas
Las 8 tareas (reloj, compras, combate, fin, convoy, helicópteros, traslados, puentes) están hechas y
fusionadas. Para trabajo nuevo: una parte = un commit; prueba en consola sin Pygame, actualiza
`docs/guia_front.md`, `docs/fab/DESICIONES_F.md` y "Avance de Fab" en `docs/fab/CLAUDE_F.md`.

### F. Contratos con Val (no los cambies)
- **Sigue abierto:** `choose_next_edge(gm, current_id, previous_id, weight)` → id de arista. Lo hace Val
  en `backend/algorithms/`; reemplazará la línea `# VAL:` de `_choose_next_convoy_edge()`.
- **Ya conectados:** `reset_fab_state()` (lo llama `load_scenario`), `prepare_start()` (lo llama `start()`)
  y Ref (`effective_range(base_range, beta, height)` en `stats.py`; no cambies su nombre ni parámetros).
- `reset_fab_state()` debe reiniciar TODO lo que agregues: mantenlo al día con cada atributo nuevo.
- Val deshace tus órdenes leyendo estas claves (D111); si cambias alguna, anótalo en
  `docs/fab/pendientes_fab.md`: `trip["soldiers"]`, `trip["vertices"][0]` (origen), `trip["destination"]`,
  `flight["soldiers"]`, `flight["pickup"]`, `flight["destination"]`, `flight["reserved"]`, `flight["cost"]`.
  También usa `_arrive_at_tower` para devolver a un soldado a su torre.
- `convoy_weight(edge)` en `backend/algorithms/danger.py` es de Val. Las estadísticas siguen como
  constantes en `stats.py`.

### G. Reglas de código (las mismas del proyecto)
- Comentarios en español y mínimos: una línea arriba del archivo y una al lado de cada clase.
  No escribas comentarios `# FRONT:` (nadie los escribe en el proyecto, D37/D81); lo que
  Serg debe saber de los errores va solo en `docs/guia_front.md`.
- Código simple: `for` + `append`, nada de list comprehensions; `if` cortos.
- Errores: `ProjectError` (D15), `NotFoundError`, `InvalidOperationError`, `InvalidDataError`.
  Lanza solo el tipo y el dato, sin texto. Para el manejo de errores sigue la D37 tal como está.
- Importa los errores desde `backend/errors.py` con los nombres actuales; antes de usar
  cualquier clase o método existente, verifica su nombre en el código.
- Si algo falla, el estado no cambia.
- Prohibido NetworkX o cualquier librería que resuelva algoritmos de grafos.
- No crees archivos JSON.

### H. Avance de Fab
El avance de Fab está en `docs/fab/CLAUDE_F.md` y sus decisiones en `docs/fab/DESICIONES_F.md`.
