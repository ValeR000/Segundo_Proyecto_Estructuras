# Pruebas del reloj lógico (tarea 1 de Fab). Se ejecutan sin Pygame:
#   python -m unittest tests.test_clock -v     (desde la raíz del proyecto)

import unittest

from backend.simulation.simulation import Simulation, TIME_LIMIT
from backend.errors import InvalidDataError, InvalidOperationError


def small_scenario():
    """Devuelve un escenario mínimo válido como dict (el mismo formato del JSON, sin crear archivos)."""
    return {
        "elevated_graph": {
            "vertices": [
                {"id": "B", "x": 0, "y": 0, "vertex_type": "base", "watch_radius": None, "height": None},
                {"id": "T1", "x": 5, "y": 5, "vertex_type": "tower_candidate", "watch_radius": 8, "height": 3},
            ],
            "edges": [
                {"id": "e1", "a": "B", "b": "T1", "walk_time": 4, "moto_time": 2,
                 "is_bridge": False, "max_resistance": None},
            ],
        },
        "maze_graph": {
            "vertices": [
                {"id": "IN", "x": 0, "y": 10, "vertex_type": "entrance"},
                {"id": "OUT", "x": 10, "y": 10, "vertex_type": "exit"},
            ],
            "edges": [{"id": "c1", "a": "IN", "b": "OUT", "length": 1000, "speed": 1}],  # 1000 s: no llega en 300 s
        },
        "convoy": {"tank": 1, "truck": 0, "robot": 0},
        "soldiers": {"infantry": 1, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 0, "speed": 10, "cost": 50, "max_uses": 1},
        "parameters": {"max_towers": 1, "d0": 10, "alpha": 1, "beta": 0.5,
                       "initial_budget": 1000, "rebuild_base_time": 5},
    }


def started_game():
    """Crea una simulación con el escenario mínimo cargada e iniciada."""
    game = Simulation()
    game.load_scenario(small_scenario())
    game.set_rebuild_soldiers(1)
    game.start()
    return game


class TestClock(unittest.TestCase):  # Comprueba inicio, avance por pasos fijos y fin por tiempo

    def test_reset_in_init(self):
        """Al crear Simulation ya existen los atributos de Fab en cero."""
        game = Simulation()
        self.assertEqual(game.ticks, 0)
        self.assertEqual(game.pending_time, 0.0)

    def test_start_without_scenario(self):
        """Sin escenario no se puede iniciar."""
        game = Simulation()
        with self.assertRaises(InvalidOperationError):
            game.start()
        self.assertFalse(game.started)

    def test_start_without_rebuild_soldiers(self):
        """Sin N de reconstrucción no se puede iniciar y nada cambia."""
        game = Simulation()
        game.load_scenario(small_scenario())
        with self.assertRaises(InvalidOperationError):
            game.start()
        self.assertFalse(game.started)

    def test_start_twice(self):
        """Iniciar dos veces es un error."""
        game = started_game()
        with self.assertRaises(InvalidOperationError):
            game.start()

    def test_update_before_start_does_nothing(self):
        """Antes de iniciar, update no mueve el reloj."""
        game = Simulation()
        game.load_scenario(small_scenario())
        game.update(5)
        self.assertEqual(game.get_clock(), 0)

    def test_invalid_dt(self):
        """dt negativo, infinito, texto o booleano lanza InvalidDataError y no cambia nada."""
        game = started_game()
        for dt in (-1, float("inf"), float("nan"), "1", True, None):
            with self.assertRaises(InvalidDataError):
                game.update(dt)
        self.assertEqual(game.get_clock(), 0)
        self.assertEqual(game.pending_time, 0.0)

    def test_small_dt_accumulates(self):
        """Dos frames de 0,05 s completan un paso de 0,1 s."""
        game = started_game()
        game.update(0.05)
        self.assertEqual(game.get_clock(), 0)
        game.update(0.05)
        self.assertEqual(game.get_clock(), 0.1)

    def test_independent_of_fps(self):
        """2 s a 30, 60 y 144 FPS, o en un solo update, dejan el mismo reloj."""
        for fps in (30, 60, 144):
            game = started_game()
            for _ in range(2 * fps):
                game.update(1 / fps)
            self.assertEqual(game.get_clock(), 2.0, fps)
        game = started_game()
        game.update(2)
        self.assertEqual(game.get_clock(), 2.0)

    def test_victory_by_resistance(self):
        """Al llegar a 300 s gana la resistencia y el reloj se detiene."""
        game = started_game()
        game.update(TIME_LIMIT - 0.1)
        self.assertIsNone(game.get_result())
        self.assertTrue(game.is_running())
        game.update(0.1)
        self.assertEqual(game.get_result(), "victory_resistance")
        self.assertEqual(game.get_clock(), 300.0)
        self.assertFalse(game.is_running())
        game.update(50)
        self.assertEqual(game.get_clock(), 300.0)

    def test_big_dt_stops_at_limit(self):
        """Un solo update enorme no pasa de 300 s."""
        game = started_game()
        game.update(1000)
        self.assertEqual(game.get_clock(), 300.0)
        self.assertEqual(game.get_result(), "victory_resistance")

    def test_load_after_start_rejected(self):
        """Con la simulación iniciada no se carga otro escenario (regla de Valery, D56)."""
        game = started_game()
        with self.assertRaises(InvalidOperationError):
            game.load_scenario(small_scenario())


if __name__ == "__main__":
    unittest.main()
