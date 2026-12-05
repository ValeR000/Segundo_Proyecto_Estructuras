# Reporte de Fab para Valery — rama `backendF`

Fecha: 2026-12-03. Resume en qué quedó el backend después de mi parte (sección 8 de `CLAUDE.md`), qué cambié y
qué necesitas para seguir con la tuya. El detalle de cada decisión está en `DESICIONES_F.md` (F1, F2…) y mi
memoria de trabajo en `CLAUDE_F.md`.

---

## 1. Resumen

- Terminé las **8 tareas** de la sección 8: reloj, compras, combate, fin del juego, movimiento del convoy,
  helicópteros, traslados a pie y en moto, y puentes dinámicos.
- Hay **87 pruebas** en `tests/` y todas pasan **sin Pygame**:
  `python -m unittest discover tests -v` desde la raíz.
- De tus archivos solo toqué **dos lugares**, y en ambos solo agregué:
  - una línea en `Simulation.__init__` (`self.reset_fab_state()`);
  - la función `effective_range` al final de `backend/model/stats.py`.
- Dejé marcados con `# VAL:` los dos lugares donde entra tu código.
- **Necesito tu aprobación** para un estado nuevo de soldado, `"helipad"` (sección 5).

---

## 2. Estado actual del backend

- **Tuyo, hecho:** errores, `Vertex`, `Edge`, `Graph`, GE y GM, modelo, loader, `dijkstra`, `path` y la ruta
  inicial del convoy.
- **Mío, hecho:** todo lo de la sección 8 (detalle en la sección 3).
- **Tuyo, pendiente:**
  - grafo dinámico (D66–D68);
  - navegación reactiva, `choose_next_edge` (D72);
  - peligro P(e): hoy `convoy_weight` devuelve solo `t(e)`.
- **Sin responsable:** elección de torres con MST y puntuación S(p) (sección 4 del PDF). Ver la sección 6.
- **Serg:** el front. Todo lo que puede llamar está documentado en `docs/guia_front.md`.

---

## 3. Lo que hice, tarea por tarea

Todo está en `backend/simulation/simulation.py`, debajo del bloque `# --- Parte de Fab (rama backendF) ---`.
Los métodos que empiezan con `_` son internos; los demás son para el front.

**Tarea 1 — Reloj lógico**
- `start()`, `update(dt)`, `is_running()` y `reset_fab_state()`.
- El reloj avanza en **pasos fijos de 0,1 s** (`TIME_STEP`), así que la partida es igual con cualquier FPS.
- Cada paso, en este orden: movimientos → ataques → victoria por eliminación → derrota en la salida → límite de 300 s.
- `start()` exige escenario cargado y `set_rebuild_soldiers(n)`. Si ya inició, da error.
- Antes de `start()` o con el juego terminado, `update()` no hace nada.

**Tarea 2 — Compras y presupuesto**
- `buy_soldier(soldier_type)` funciona antes y durante la batalla; el soldado aparece en la base.
- El costo de un vuelo de helicóptero pasa a **reservado** al autorizarlo y se gasta al terminar
  (`_reserve_money` / `_spend_reserved`).
- `_collect_reward(machine)` suma la recompensa una sola vez, gracias a tu `take_damage` (D39).

**Tarea 3 — Combate**
- `effective_range(base_range, beta, height)` en `stats.py` (contrato de D73, sección 4).
- Cada soldado tiene su propio turno: ataca en el paso siguiente a llegar a la torre y después cada 1 s
  (infantería), 2 s (francotirador) o 5 s (artillero). Si no hay blancos, queda listo para disparar.
- La distancia se mide en 2D desde la torre hasta el convoy, y cuenta si es ≤ Ref.
- Infantería y francotirador atacan a la máquina con menos vida; si empatan, a la de menor id en **orden de
  texto** (`robot_10` antes que `robot_2`). El artillero daña a todas.
- `_arrive_at_tower(soldier_id, vertex_id)` es el único lugar donde un soldado llega a una torre.

**Tarea 4 — Condiciones de fin**
- `_check_elimination()` y `_check_exit()`. La derrota cuenta cuando el convoy **termina** el último corredor.
- Los empates siguen el orden del PDF: ataques → salida → tiempo.

**Tarea 5 — Movimiento del convoy**
- El convoy avanza solo, corredor por corredor, con `t(e) = longitud / velocidad`. El tiempo sobrante pasa al
  corredor siguiente.
- Llama a tu `convoy.move_to()` solo al **terminar** cada corredor.
- La elección del siguiente corredor está en un solo lugar, `_choose_next_convoy_edge()`, con tu línea `# VAL:`.
  Hoy sigue la ruta inicial con `_next_route_edge()`.
- `get_convoy_position()` da la posición en medio del corredor, que es la que usan el combate y el front.

**Tarea 6 — Helicópteros**
- `send_helicopter(helicopter_id, soldier_ids, pickup_id, destination_id)`, con 1 a 4 soldados.
- **Recogida:** base, torre o helipuerto. Si el helicóptero está en otro lado, primero vuela vacío hasta allá.
- **Destino:** torre o helipuerto.
- Al autorizar se reservan los cupos libres de la torre destino. Al llegar, los que sobran van a la torre con
  espacio más cercana (empate por id). Si no caben en ninguna, regresan a la base.
- El helicóptero **siempre vuelve a la base** y toda la operación gasta **un solo uso**.
- Lecturas: `get_helicopter_position(id)` y `get_helicopter_passengers(id)`.

**Tarea 7 — Traslados a pie y en moto**
- `send_on_foot(soldier_id, destino)` y `send_by_motorcycle([ids], destino)`, con 1 o 2 soldados en moto.
- Uso tu `dijkstra` y tu `path` con dos funciones de peso mías, `walk_weight` y `moto_weight`. Devuelven
  infinito si la arista no permite ese medio; si el costo final es infinito, no hay ruta.
- Si la torre destino no tiene cupo para todos, da error.
- Lectura: `get_soldier_position(id)`.

**Tarea 8 — Puentes dinámicos**
- **Desgaste:** cada moto que termina de cruzar resta 1 (una vez por moto); a pie no desgasta.
- **Destrucción:** en 0 se usa tu `disable_edge`. Quien ya iba cruzando termina.
- **Reconstrucción (D34):**
  - con los N primeros soldados libres de la base, que quedan en `"rebuilding"`;
  - tarda `rebuild_base_time / N` desde que se asignan;
  - si no hay N libres, el puente espera en una cola;
  - al terminar, `enable_edge` y resistencia al máximo.
- **Recálculo:** los traslados que iban a usar el puente caído recalculan su ruta desde el siguiente vértice.
  Si no hay otra, se **detienen** ahí (siguen en `"transit"` con `location_id = None`, como D36) y reintentan
  cuando se reconstruye un puente.
- Lecturas: `get_rebuilds()`, `get_rebuild_queue()` y `get_stopped_soldiers()`.

**Atributos míos** (todos los reinicia `reset_fab_state()`): `ticks`, `pending_time`, `next_attack`,
`convoy_edge_id`, `convoy_target_id`, `convoy_progress`, `convoy_route_index`, `flights`, `trips`,
`trip_counter`, `rebuilds` y `rebuild_queue`.

---

## 4. Lo que necesitas hacer al fusionar `backendF`

1. **Llamar `self.reset_fab_state()` en `load_scenario`** (D79), junto a donde reinicias `clock`, `started` y
   `result`. Si no, al cargar otro escenario quedarían vuelos, traslados y turnos viejos.
2. **`start()`:** la línea `# VAL: aquí va la validación y recálculo previos al inicio (grafo dinámico)` va justo
   antes de `self.started = True`. Si recalculas ahí `convoy_route`, no hace falta nada más: el contador
   `convoy_route_index` empieza en 0.
3. **`_choose_next_convoy_edge()`:** cambia `return self._next_route_edge()` por
   `return choose_next_edge(self.maze_graph, self.convoy.current_vertex_id, self.convoy.previous_vertex_id, <peso>)`.
   Debe devolver el **id** de la arista. Después, `_next_route_edge` y `convoy_route_index` dejan de usarse.
4. **Peligro P(e):** importa el alcance con `from backend.model.stats import effective_range`.
   - **Firma:** `effective_range(base_range, beta, height)` → `base_range * (1 + beta * height)`.
   - **Error:** `InvalidDataError(valor)` si un valor no es un número ≥ 0.
   - **Datos que necesitas, todos en `Simulation`:**
     - torres y soldados presentes: `self.towers[vertex_id].soldiers`;
     - de cada soldado: `damage`, `frequency` y `base_range`;
     - altura de la torre: `self.elevated_graph.get_vertex(vertex_id).height`;
     - β: `self.parameters["beta"]`.
   - **Ojo:** hoy `convoy_weight(edge)` solo recibe la arista, así que no ve las torres. Para P(e) vas a necesitar
     que el peso tenga acceso al estado de la simulación (por ejemplo, armar la función dentro de `Simulation`).
     Esa decisión es tuya; el lugar donde se pasa el peso ya está listo.
5. **`"helipad"` en `STATUSES`** de `soldier.py`, si apruebas el uso de helipuertos (sección 5).

---

## 5. Decisiones mías que te tocan o necesitan tu visto bueno

- **Estado `"helipad"` (F36).**
  - El PDF solo nombra el tipo "helipuerto" y tú no le diste uso (D18). Decidí usarlos como punto de recogida y
    destino del helicóptero y como origen y destino de los traslados terrestres, sin límite de soldados (F37).
  - Un soldado parado ahí queda con `status = "helipad"` y `location_id` igual al helipuerto. No toqué
    `soldier.py`: `Soldier` solo valida el estado al crearse, así que `Simulation` lo asigna después.
  - **Si no lo apruebas**, se quitan los helipuertos de `_check_flight_point`, `_drop_soldiers`,
    `_send_by_ground` y `_end_trip`.
- **Línea en `__init__` (F6).** Es la única línea que agregué en código tuyo existente. Sin ella, `update()`
  fallaría en un `Simulation()` recién creado.
- **Comentarios (F4).** En mi código cada función tiene una descripción breve en español. Me aparto de D17
  (comentarios mínimos) para que se entienda sin leer cada línea. No toqué tus comentarios.
- **`CLAUDE_F.md` y `DESICIONES_F.md` (F3).** Estuvieron en `.gitignore` mientras trabajaba; ahora los subo a
  `backendF` para que los revises.
- **Los soldados suben al autorizar el vuelo (F39).** Desde que se ordena el vuelo quedan en `"transit"`, aunque
  el helicóptero todavía vaya en camino a recogerlos.

---

## 6. Cosas abiertas o a tener en cuenta

- **Elección de torres (P10).** Nadie la tiene asignada y es obligatoria en el PDF (sección 4).
  - Hoy no hay ningún método que cree torres; las pruebas las crean a mano con
    `game.towers[vertex_id] = Tower(vertex_id)`.
  - Todo mi código supone que `self.towers` es un dict `vertex_id → Tower`, armado **antes** de `start()`.
  - `start()` todavía no exige que haya torres.
- **Grafo dinámico.** Mi código no edita GE ni GM. Lo único que hago sobre GE durante la batalla es
  `disable_edge` / `enable_edge` en puentes, con tus métodos.
- **Convoy provisional.** Mientras no exista `choose_next_edge`, el convoy no hace navegación reactiva ni aplica la
  regla de no retroceder.
- **Limpieza en archivos tuyos** (también en `docs/fab/pendientes_fab.md`):
  - queda un `# FRONT:` en el `raise` de `backend/algorithms/path.py`, que contradice D81;
  - la primera línea de `docs/esquema_json.md` empieza con "pasa#";
  - la sección "Lo que no revisa la carga" de ese archivo está desactualizada, porque D64 ya verifica el camino.

---

## 7. Archivos que creé o cambié en `backendF`

- `backend/simulation/simulation.py`: agregados (más la línea de F6).
- `backend/model/stats.py`: `effective_range` al final.
- `tests/`: `__init__.py`, `test_clock.py`, `test_budget.py`, `test_combat.py`, `test_end.py`, `test_convoy.py`,
  `test_helicopter.py`, `test_ground.py` y `test_bridges.py`.
- `docs/guia_front.md`: mis secciones (reloj, compras, combate, convoy, helicópteros, traslados, puentes y fin
  de la partida) con sus errores.
- `docs/fab/pendientes_fab.md`, `docs/fab/reporte_para_valery.md`, `CLAUDE_F.md` y `DESICIONES_F.md`.
- `.gitignore`: agregué y luego quité `CLAUDE_F.md` y `DESICIONES_F.md`.

No modifiqué `CLAUDE.md`, `DESICIONES.md`, `backend/graphs/`, `backend/algorithms/`, `backend/loader/`,
`backend/errors.py` ni `docs/esquema_json.md`.
