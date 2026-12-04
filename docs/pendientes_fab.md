# Pendientes del Claude de Fab sobre archivos de Val

| Qué se necesita o se detectó | Archivo | Para qué parte |
|---|---|---|
| Al fusionar `backendF`, llamar `reset_fab_state()` desde `load_scenario` (D79) | `backend/simulation/simulation.py` | 1 |
| Queda un comentario `# FRONT:` en el `raise` de `path` (contradice D81) | `backend/algorithms/path.py` | Limpieza |
| La primera línea empieza con "pasa#" en vez de "#" | `docs/esquema_json.md` | Limpieza |
| "Lo que no revisa la carga" está desactualizado: D64 ya verifica el camino entrada → salida | `docs/esquema_json.md` | Limpieza |
| Confirmar quién implementa la elección de torres (MST y puntuación S(p), sección 4 del PDF) | `backend/algorithms/` | 3, 6 y 7 |
| **Contrato Ref (D73):** ya existe `effective_range(base_range, beta, height)` en `backend/model/stats.py`; devuelve `base_range * (1 + beta * height)` y lanza `InvalidDataError` si un valor no es número ≥ 0. Importarlo para el peligro D(q): `from backend.model.stats import effective_range` | `backend/algorithms/danger.py` | 3 |
| **Estado nuevo `"helipad"`:** un soldado que baja en un helipuerto queda con `status = "helipad"` y `location_id` = id del helipuerto. `Simulation` lo asigna sin tocar `soldier.py`, pero conviene agregar `"helipad"` a `STATUSES` para que `Soldier(...)` también lo acepte y quede documentado | `backend/model/soldier.py` | 6 |
| **Uso de los helipuertos (decisión de Fab):** el PDF no les da regla. Se usan como punto de recogida y de destino del helicóptero (sin límite de soldados); en la tarea 7 también serán destino terrestre. Revisar si Valery tenía otra idea | `DESICIONES.md` (D18) | 6 |
