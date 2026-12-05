# CLAUDE_F.md — Contexto de trabajo de Fab (rama `backendF`)

> Mi memoria de trabajo para la sección 8 de `CLAUDE.md` (D75). Se lee junto con `DESICIONES_F.md`.
> Última actualización: 2026-12-03.
> Desde la Parte 14 de Val (2026-12-05) este archivo y los demás de Fab están en `docs/fab/`
> (D109) y las 8 tareas están fusionadas en `backendV` (D108). Ver la sección 8 de `CLAUDE.md`.

---

## 1. El proyecto
Segundo proyecto de Estructuras de Datos: *"La derrota del dictador General P. Tardo"*. Juego en Python + Pygame
que simula la defensa de un corredor. La guía principal es `ProyectoGrafos.pdf`.

- **GE (grafo elevado):** caminos y puentes de los soldados; aquí van las torres.
- **GM (laberinto):** corredores por donde avanza el convoy, de la entrada a la salida.
- No hay aristas entre GE y GM; se relacionan solo por el alcance de las torres.

**Equipo:** Valery (grafos, algoritmos, loader, grafo dinámico, navegación reactiva), Fab (sección 8: reloj,
compras, combate, fin, convoy, helicópteros, traslados, puentes) y Serg (interfaz Pygame).

---

## 2. Estado del proyecto (2026-12-03)

| Parte | Estado | Responsable |
|---|---|---|
| Errores, grafos GE y GM, modelo, loader | Hecho | Valery |
| `dijkstra`, `path`, ruta inicial del convoy | Hecho | Valery |
| Grafo dinámico y navegación reactiva (`choose_next_edge`) | Pendiente | Valery |
| Peligro P(e) | Pendiente (hoy el peso del convoy es solo el tiempo) | Valery |
| Elección de torres (MST y puntuación S(p)) | Pendiente, sin responsable claro (P10) | Por confirmar |
| **Tareas 1 a 8 de la sección 8** | **Hechas y probadas (87 pruebas)** | **Fab** |
| Interfaz Pygame | `CLAUDE.md` la registra vacía | Serg |
| Escenarios JSON, manuales, video, comentarios en inglés | Sin registro de avance | Equipo |

---

## 3. Mis tareas
Visto bueno: ⬜ pendiente · ✅ completada y probada sin Pygame.

### ✅ Tarea 1 — Reloj lógico
`start()`, `update(dt)`, `is_running()`, `reset_fab_state()`. Pasos fijos de 0,1 s (F5). Cada paso: movimientos →
ataques → eliminación → salida → tiempo (F8). `start()` exige escenario y N (F7) y tiene la línea
`# VAL: aquí va la validación y recálculo previos al inicio (grafo dinámico)`. Pruebas: `tests/test_clock.py`.

### ✅ Tarea 2 — Compras y presupuesto
`buy_soldier(soldier_type)` (F11, F13, F15); `_reserve_money` / `_spend_reserved` (F12); `_collect_reward` (F14).
Pruebas: `tests/test_budget.py`.

### ✅ Tarea 3 — Combate
`effective_range` en `stats.py` (F16). En `simulation.py`: `_resolve_attacks` (F21), `_arrive_at_tower` (F22),
`_attack_period`, `_targets_in_range` (F17), `_attack` (F20), `_hit`. Turnos en `next_attack` (F18, F19).
Pruebas: `tests/test_combat.py`.

### ✅ Tarea 4 — Condiciones de fin
`_check_elimination()` (F24), `_check_exit()` (F25), `_check_time_limit()`. Empates por el orden del paso (F26).
Pruebas: `tests/test_end.py`.

### ✅ Tarea 5 — Movimiento del convoy
`_move_convoy` (F32), `_start_next_convoy_edge`, `_choose_next_convoy_edge` con la línea
`# VAL: reemplazar por choose_next_edge(gm, current_id, previous_id, weight)` (F29), `_next_route_edge`,
`_convoy_position` (F33) y `get_convoy_position()`. Sobrante entre corredores (F31). Pruebas: `tests/test_convoy.py`.

### ✅ Tarea 6 — Helicópteros
`send_helicopter(helicopter_id, soldier_ids, pickup_id, destination_id)` (F35, F42); helipuertos y estado
`"helipad"` (F36, F37); reservas y excedentes (F38); suben al autorizar (F39); siempre vuelve a la base (F41).
Lecturas `get_helicopter_position`, `get_helicopter_passengers`. Pruebas: `tests/test_helicopter.py`.

### ✅ Tarea 7 — Traslados a pie y en moto
`send_on_foot`, `send_by_motorcycle` (F44, F45); pesos `walk_weight` / `moto_weight` con infinito (F46); cupo para
todos o error (F47); `_move_trips`, `_end_trip` (F48); lectura `get_soldier_position`. Pruebas: `tests/test_ground.py`.

### ✅ Tarea 8 — Puentes dinámicos
Desgaste en `_on_edge_crossed` y `_destroy_bridge` (F51); reconstrucción con N soldados de la base (F52), cola
(F53) y tiempo `rebuild_base_time / N` desde la asignación (F54); recálculo y soldados detenidos con `_reroute`
(F55); reintento al reconstruir (F56). Lecturas `get_rebuilds`, `get_rebuild_queue`, `get_stopped_soldiers` (F57).
Pruebas: `tests/test_bridges.py`.

### Atributos que reinicia `reset_fab_state()`
`ticks`, `pending_time`, `next_attack`, `convoy_edge_id`, `convoy_target_id`, `convoy_progress`,
`convoy_route_index`, `flights`, `trips`, `trip_counter`, `rebuilds`, `rebuild_queue`.

### Cómo probar
Desde la raíz: `python -m unittest discover tests -v` (87 pruebas, sin Pygame).

---

## 4. Para Valery al fusionar `backendF`
También está en `docs/fab/pendientes_fab.md`.
1. Llamar `reset_fab_state()` desde `load_scenario` (D79).
2. Reemplazar la línea `# VAL:` de `_choose_next_convoy_edge` por `choose_next_edge(...)` (D72).
3. Llenar la línea `# VAL:` de `start()` con la validación y el recálculo del grafo dinámico (D68).
4. Importar `effective_range` para el peligro D(q) (D73, sección 5 de este archivo).
5. Agregar `"helipad"` a `STATUSES` en `soldier.py` si aprueba el uso de helipuertos (F36).
6. Definir quién hace la elección de torres (P10).

---

## 5. Contrato de Ref
- **Dónde:** `backend/model/stats.py`.
- **Firma:** `effective_range(base_range, beta, height)` → `base_range * (1 + beta * height)`.
- **Errores:** `InvalidDataError(valor)` si algún valor no es un número ≥ 0.
- **Uso:** `from backend.model.stats import effective_range`. No cambia nombre ni parámetros (D73).

---

## 6. Reglas que sigo (tomadas de `CLAUDE.md`)

### Git
- Trabajo solo en `backendF` (creada desde `backendV`). Commit y push al terminar cada parte.
- Nunca: push a `backendV` o `main`, merge, rebase, `push --force`, borrar ramas, reescribir historial.

### Archivos de Valery (no los edito)
`CLAUDE.md`, `DESICIONES.md`, `backend/graphs/`, `backend/algorithms/`, `backend/loader/`, `backend/errors.py`,
`docs/esquema_json.md` y lo que ya existía en `simulation.py` (solo agregué la línea de F6). Lo que necesito de
ellos va en `docs/fab/pendientes_fab.md`.

### Mis archivos
- Agrego sin cambiar lo existente: `backend/simulation/simulation.py` y `backend/model/` (solo `effective_range`).
- Libres: `tests/`, `docs/fab/pendientes_fab.md`, `CLAUDE_F.md`, `DESICIONES_F.md`.
- `docs/guia_front.md`: solo mis secciones.
- No cambio el significado de `Soldier.status`, `Soldier.location_id`, `Tower.soldiers` ni `Tower.reserved`.
- Solo borro o sobrescribo lo que yo creé en `backendF`, y lo registro con ⚠️ (D82).

### Código
- Identificadores en inglés; descripción breve en español en cada clase y función (F4).
- Simple: `for` + `append`, sin list comprehensions, `if` cortos.
- Sin NetworkX ni librerías de grafos; el backend no importa el frontend.
- Errores `ProjectError`, `NotFoundError`, `InvalidOperationError`, `InvalidDataError`: solo tipo y dato, sin texto.
  Sin `# FRONT:`.
- Si algo falla, el estado no cambia. No creo archivos JSON.

### Decisiones de Valery que uso
- D34: reconstrucción con N soldados de la base, tiempo base / N, estado `"rebuilding"`.
- D36: estados `"base"`, `"tower"`, `"transit"`, `"rebuilding"`; en tránsito `location_id = None`. Yo agregué
  `"helipad"` (F36).
- D38: torre con 3 cupos = presentes + reservados.
- D39: `take_damage` devuelve `True` solo en el golpe que destruye la máquina.
- D41: un vuelo completo gasta un solo uso.
- D42: distancias en 2D.

---

## 7. Avance de Fab
Una línea por parte: fecha, parte, commit.
- 2026-12-03 — Tarea 1, reloj lógico — commit en `backendF`.
- 2026-12-03 — Tarea 2, compras y presupuesto — commit en `backendF`.
- 2026-12-03 — Tarea 3, combate — commit en `backendF`.
- 2026-12-03 — Tarea 4, condiciones de fin — commit en `backendF`.
- 2026-12-03 — Tarea 5, movimiento del convoy — commit en `backendF`.
- 2026-12-03 — Tarea 6, helicópteros — commit en `backendF`.
- 2026-12-03 — Tarea 7, traslados terrestres — commit en `backendF`.
- 2026-12-03 — Tarea 8, puentes dinámicos — commit en `backendF`.

---

## 8. Registro de cambios
- 2026-12-03: revisé el PDF y el código; creé `CLAUDE_F.md`, `DESICIONES_F.md` y `docs/fab/pendientes_fab.md`.
  Agregué `CLAUDE_F.md` y `DESICIONES_F.md` a `.gitignore` mientras trabajaba (F3).
- 2026-12-03: tarea 1 — `simulation.py` (solo agregados), `tests/test_clock.py`, `tests/__init__.py`,
  `docs/guia_front.md`. F5–F10.
- 2026-12-03: tarea 2 — `simulation.py`, `tests/test_budget.py`, `docs/guia_front.md`. F11–F15.
- 2026-12-03: tarea 3 — `stats.py`, `simulation.py`, `tests/test_combat.py`, `docs/guia_front.md`,
  `docs/fab/pendientes_fab.md`. F16–F23.
- 2026-12-03: tarea 4 — `simulation.py`, `tests/test_end.py`, `docs/guia_front.md`. F24–F28.
- 2026-12-03: tarea 5 — `simulation.py`, `tests/test_convoy.py`, ajustes en `tests/test_clock.py` y
  `tests/test_end.py`, `docs/guia_front.md`. F29–F34.
- 2026-12-03: tarea 6 — `simulation.py`, `tests/test_helicopter.py`, `docs/guia_front.md`,
  `docs/fab/pendientes_fab.md`. F35–F43.
- 2026-12-03: tarea 7 — `simulation.py`, `tests/test_ground.py`, `docs/guia_front.md`. F44–F50.
- 2026-12-03: tarea 8 — `simulation.py`, `tests/test_bridges.py`, `docs/guia_front.md`, `docs/fab/pendientes_fab.md`.
  F51–F58.
- 2026-12-03: saco `CLAUDE_F.md` y `DESICIONES_F.md` del `.gitignore` para que Valery los revise (F3).
