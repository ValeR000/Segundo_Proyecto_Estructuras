# Fab: tests of the logical clock (Fab's task 1). They run without Pygame:
#   python -m unittest tests.test_clock -v     (from the root of the project)

import unittest

from backend.simulation.simulation import Simulation, TIME_LIMIT
from backend.errors import InvalidDataError, InvalidOperationError


def small_scenario():
    """Fab. Returns a small valid scenario as a dict (the same format as the JSON, without creating files).
    Many test files use it."""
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
            "edges": [{"id": "c1", "a": "IN", "b": "OUT", "length": 1000, "speed": 1}],  # 1000 s: it does not arrive in 300 s
        },
        "convoy": {"tank": 1, "truck": 0, "robot": 0},
        "soldiers": {"infantry": 1, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 0, "speed": 10, "cost": 50, "max_uses": 1},
        "parameters": {"max_towers": 1, "d0": 10, "alpha": 1, "beta": 0.5,
                       "initial_budget": 1000, "rebuild_base_time": 5},
    }


def started_game():
    """Fab. Creates a simulation with the small scenario loaded and started."""
    game = Simulation()
    game.load_scenario(small_scenario())
    game.set_rebuild_soldiers(1)
    game.start()
    return game


class TestClock(unittest.TestCase):  # Checks the start, the fixed steps and the end by time

    def test_reset_in_init(self):
        """When Simulation is created, Fab's attributes already exist and are at zero."""
        game = Simulation()
        self.assertEqual(game.ticks, 0)
        self.assertEqual(game.pending_time, 0.0)

    def test_start_without_scenario(self):
        """Without a scenario the game can not start."""
        game = Simulation()
        with self.assertRaises(InvalidOperationError):
            game.start()
        self.assertFalse(game.started)

    def test_start_without_rebuild_soldiers(self):
        """Without the N of rebuilding the game can not start and nothing changes."""
        game = Simulation()
        game.load_scenario(small_scenario())
        with self.assertRaises(InvalidOperationError):
            game.start()
        self.assertFalse(game.started)

    def test_start_twice(self):
        """Starting twice is an error."""
        game = started_game()
        with self.assertRaises(InvalidOperationError):
            game.start()

    def test_update_before_start_does_nothing(self):
        """Before the start, update does not move the clock."""
        game = Simulation()
        game.load_scenario(small_scenario())
        game.update(5)
        self.assertEqual(game.get_clock(), 0)

    def test_invalid_dt(self):
        """A negative, infinite, text or boolean dt raises InvalidDataError and nothing changes."""
        game = started_game()
        for dt in (-1, float("inf"), float("nan"), "1", True, None):
            with self.assertRaises(InvalidDataError):
                game.update(dt)
        self.assertEqual(game.get_clock(), 0)
        self.assertEqual(game.pending_time, 0.0)

    def test_small_dt_accumulates(self):
        """Two frames of 0.05 s make one step of 0.1 s."""
        game = started_game()
        game.update(0.05)
        self.assertEqual(game.get_clock(), 0)
        game.update(0.05)
        self.assertEqual(game.get_clock(), 0.1)

    def test_independent_of_fps(self):
        """2 s at 30, 60 and 144 FPS, or in only one update, leave the same clock."""
        for fps in (30, 60, 144):
            game = started_game()
            for _ in range(2 * fps):
                game.update(1 / fps)
            self.assertEqual(game.get_clock(), 2.0, fps)
        game = started_game()
        game.update(2)
        self.assertEqual(game.get_clock(), 2.0)

    def test_victory_by_resistance(self):
        """At 300 s the resistance wins and the clock stops."""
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
        """One huge update does not go past 300 s."""
        game = started_game()
        game.update(1000)
        self.assertEqual(game.get_clock(), 300.0)
        self.assertEqual(game.get_result(), "victory_resistance")

    def test_load_after_start_rejected(self):
        """When the game started, another scenario can not be loaded (Valery's rule, D56)."""
        game = started_game()
        with self.assertRaises(InvalidOperationError):
            game.load_scenario(small_scenario())


if __name__ == "__main__":
    unittest.main()
