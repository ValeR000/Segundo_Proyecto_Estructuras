# Tablas fijas con las estadísticas de soldados y mquinas (valores del enunciado) son completamente FIJOS
#NOSE SI  MAS ADELANTE CAMBIARLOS SI ALCANZO LOS VUELVO DINAMICOS Y Q SE PUEDAN CAMBIAR

SOLDIER_STATS = {
    "infantry": {"cost": 100, "damage": 10, "base_range": 5, "frequency": 1},
    "sniper": {"cost": 300, "damage": 50, "base_range": 20, "frequency": 0.5},
    "artillery": {"cost": 500, "damage": 100, "base_range": 15, "frequency": 0.2},
}

MACHINE_STATS = {
    "tank": {"max_health": 200, "reward": 150},
    "truck": {"max_health": 100, "reward": 100},
    "robot": {"max_health": 50, "reward": 50},
}


# --- Alcance efectivo de un soldado (Fab, tarea 3). Contrato con Valery (D73): no cambiar nombre ni parámetros ---

import math
from backend.errors import InvalidDataError


def _is_number(value):
    """Revisa que el valor sea un número real y finito (no texto, no None, no True/False)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def effective_range(base_range, beta, height):
    """Calcula el alcance efectivo Ref = Rbase · (1 + β·z) del PDF (sección 5).
    base_range es el alcance base del soldado (Rbase), beta el β del escenario y height la altura z
    de la torre. Los tres deben ser números >= 0; si no, lanza InvalidDataError con el valor malo.
    Lo usan el combate de Fab y el cálculo de peligro de Valery (F16)."""
    for value in (base_range, beta, height):
        if not _is_number(value) or value < 0:
            raise InvalidDataError(value)

    return base_range * (1 + beta * height)
