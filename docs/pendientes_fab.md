# Pendientes del Claude de Fab sobre archivos de Val

| Qué se necesita o se detectó | Archivo | Para qué parte |
|---|---|---|
| Al fusionar `backendF`, llamar `reset_fab_state()` desde `load_scenario` (D79) | `backend/simulation/simulation.py` | 1 |
| Queda un comentario `# FRONT:` en el `raise` de `path` (contradice D81) | `backend/algorithms/path.py` | Limpieza |
| La primera línea empieza con "pasa#" en vez de "#" | `docs/esquema_json.md` | Limpieza |
| "Lo que no revisa la carga" está desactualizado: D64 ya verifica el camino entrada → salida | `docs/esquema_json.md` | Limpieza |
| Confirmar quién implementa la elección de torres (MST y puntuación S(p), sección 4 del PDF) | `backend/algorithms/` | 3, 6 y 7 |
