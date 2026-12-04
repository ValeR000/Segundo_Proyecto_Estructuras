# Pendientes de Fab sobre archivos de Valery

Lo que necesito de archivos de Valery o lo que encontré en ellos. Detalle completo en `docs/reporte_para_valery.md`.

## Al fusionar `backendF`
- **`reset_fab_state()` en `load_scenario`** (D79) — `backend/simulation/simulation.py`. Para que al cargar otro
  escenario se reinicien reloj, turnos, convoy, vuelos, traslados y reconstrucciones.
- **Contrato Ref (D73)** — `backend/algorithms/danger.py`. Ya existe `effective_range(base_range, beta, height)` en
  `backend/model/stats.py`: devuelve `base_range * (1 + beta * height)` y lanza `InvalidDataError` si un valor no
  es un número ≥ 0. Para el peligro D(q): `from backend.model.stats import effective_range`.
- **Estado nuevo `"helipad"`** — `backend/model/soldier.py`. Un soldado parado en un helipuerto queda con
  `status = "helipad"` y `location_id` = id del helipuerto. `Simulation` lo asigna sin tocar `soldier.py`, pero
  conviene agregarlo a `STATUSES` para que `Soldier(...)` también lo acepte.
- **Uso de los helipuertos** (decisión de Fab, F36) — `DESICIONES.md` (D18). El PDF no les da regla: los uso como
  recogida y destino del helicóptero y como origen y destino de los traslados terrestres, sin límite de soldados.
  Revisar si Valery tenía otra idea.

## Por definir
- **Elección de torres** (MST y puntuación S(p), sección 4 del PDF) — `backend/algorithms/`. Confirmar quién la
  implementa. Hoy las pruebas crean las torres a mano.

## Limpieza
- Queda un comentario `# FRONT:` en el `raise` de `path` (contradice D81) — `backend/algorithms/path.py`.
- La primera línea empieza con "pasa#" en vez de "#" — `docs/esquema_json.md`.
- "Lo que no revisa la carga" está desactualizado: D64 ya verifica el camino entrada → salida — `docs/esquema_json.md`.
