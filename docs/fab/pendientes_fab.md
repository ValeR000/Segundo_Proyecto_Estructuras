# Pendientes de Fab sobre archivos de Valery

Lo que necesito de archivos de Valery o lo que encontré en ellos. Detalle completo en `docs/fab/reporte_para_valery.md`.

## Resuelto al fusionar `backendF` (Parte 14 de Val, 2026-12-05)
- ✅ **`reset_fab_state()` en `load_scenario`** (D79) — lo llama junto a `clock`, `started` y `result` (D112).
- ✅ **Línea `# VAL:` de `start()`** — reemplazada por `self.prepare_start()`, antes de `self.started = True` (D112).
- ✅ **Contrato Ref (D73)** — cerrado: `effective_range(base_range, beta, height)` en `backend/model/stats.py`.
  Val lo importará para el peligro P(e).
- ✅ **Estado nuevo `"helipad"`** — aprobado y agregado a `STATUSES` en `backend/model/soldier.py` (D107).
- ✅ **Uso de los helipuertos** (F36) — aprobado: recogida y destino sin límite (D107).
- ✅ **Elección de torres** (MST y S(p)) — la hizo Val: `plan_defense()` y `select_towers` (Parte 10, D90–D95).
- ✅ **Cancelar órdenes con viajes y vuelos** — al editar el grafo o al replanificar, Val deshace tus traslados y
  vuelos pendientes (D111). Usa las claves `trip["soldiers"]`, `trip["vertices"][0]`, `trip["destination"]`,
  `flight["soldiers"]`, `flight["pickup"]`, `flight["destination"]`, `flight["reserved"]`, `flight["cost"]` y el
  método `_arrive_at_tower`. Si los cambias, anótalo aquí.

## Abierto
- **Navegación reactiva** — `choose_next_edge(gm, current_id, previous_id, weight)` de Val reemplazará la línea
  `# VAL:` de `_choose_next_convoy_edge()`.
- **17 pruebas tuyas fallan tras la fusión** (`test_bridges.py`, `test_ground.py`, `test_helicopter.py`): crean
  torres a mano sin pedir la propuesta, y ahora `start()` llama `prepare_start()`, que corre `plan_defense()`.
  En esos escenarios ningún candidato vigila el laberinto, así que no queda ninguna torre. Val decide el arreglo.

## Limpieza (archivos de Val, sigue abierta)
- Queda un comentario `# FRONT:` en el `raise` de `path` (contradice D81) — `backend/algorithms/path.py`.
- La primera línea empieza con "pasa#" en vez de "#" — `docs/esquema_json.md`.
- "Lo que no revisa la carga" está desactualizado: D64 ya verifica el camino entrada → salida — `docs/esquema_json.md`.
