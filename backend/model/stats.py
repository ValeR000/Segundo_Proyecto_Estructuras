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
