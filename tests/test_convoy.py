# Fab: tests of the movement of the convoy (Fab's task 5). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)

import unittest

from backend.simulation.simulation import Simulation
from backend.model.tower import Tower
from tests.test_clock import small_scenario
from tests.test_combat import put_in_tower


def two_corridor_game():
    """Fab. Maze IN (0,10) -> M (5,10) -> OUT (10,10). Each corridor: length 10, speed 3 = 3.333... s.
        One tank and no soldiers in towers."""
    data = small_scenario()
    data["maze_graph"] = {
        "vertices": [
            {"id": "IN", "x": 0, "y": 10, "vertex_type": "entrance"},
            {"id": "M", "x": 5, "y": 10, "vertex_type": None},
            {"id": "OUT", "x": 10, "y": 10, "vertex_type": "exit"},
        ],
        "edges": [
            {"id": "c1", "a": "IN", "b": "M", "length": 10, "speed": 3},
            {"id": "c2", "a": "M", "b": "OUT", "length": 10, "speed": 3},
        ],
    }
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    return game


class TestConvoyMovement(unittest.TestCase):  # Checks times, position and arrival of the convoy

    def test_no_move_before_start(self):
        """Before the start the convoy stays at the entrance."""
        game = two_corridor_game()
        game.update(5)
        self.assertEqual(game.convoy.current_vertex_id, "IN")
        self.assertEqual(game.get_convoy_position(), (0, 10))

    def test_first_corridor_time(self):
        """The first corridor takes 3.33 s: at 3.3 s it is still inside; at 3.4 s it is already at M."""
        game = two_corridor_game()
        game.start()
        game.update(0.1)
        self.assertEqual(game.convoy_edge_id, "c1")
        game.update(3.2)
        self.assertEqual(game.convoy.current_vertex_id, "IN")
        game.update(0.1)
        self.assertEqual(game.convoy.current_vertex_id, "M")
        self.assertEqual(game.convoy.previous_vertex_id, "IN")
        self.assertEqual(game.convoy_edge_id, "c2")  # it chose the next corridor in the intersection

    def test_leftover_time_carries(self):
        """The time that is left goes to the next corridor: it gets to the exit at 6.7 s (not at 6.8) and we lose."""
        game = two_corridor_game()
        game.start()
        game.update(6.6)
        self.assertIsNone(game.get_result())
        game.update(0.1)
        self.assertEqual(game.convoy.current_vertex_id, "OUT")
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 6.7)

    def test_position_in_middle(self):
        """At 5 s of a 10 s corridor the convoy is at its middle point."""
        game = Simulation()
        data = small_scenario()
        data["maze_graph"]["edges"][0]["length"] = 10
        game.load_scenario(data)
        game.set_rebuild_soldiers(1)
        game.start()
        game.update(5)
        x, y = game.get_convoy_position()
        self.assertAlmostEqual(x, 5)
        self.assertAlmostEqual(y, 10)

    def test_no_position_without_scenario(self):
        """Without a scenario there is no position."""
        self.assertIsNone(Simulation().get_convoy_position())

    def test_reset_clears_movement(self):
        """reset_fab_state clears the current corridor and the progress."""
        game = two_corridor_game()
        game.start()
        game.update(1)
        game.reset_fab_state()
        self.assertIsNone(game.convoy_edge_id)
        self.assertEqual(game.convoy_progress, 0.0)


class TestCombatWhileMoving(unittest.TestCase):  # Checks that the towers attack by the real position

    def test_enters_range_while_moving(self):
        """Tower at (8.05, 10), height 0, beta 0: infantry reaches 5. The convoy moves 1 unit per
                second from (0, 10), so it enters the range after 3.05 s: first attack at 3.1 s.
                Then it gets to the exit at 10 s with the tank alive: defeat."""
        data = small_scenario()
        data["maze_graph"]["edges"][0]["length"] = 10
        data["elevated_graph"]["vertices"][1]["x"] = 8.05
        data["elevated_graph"]["vertices"][1]["y"] = 10
        data["elevated_graph"]["vertices"][1]["height"] = 0
        data["parameters"]["beta"] = 0
        game = Simulation()
        game.load_scenario(data)
        game.set_rebuild_soldiers(1)
        game.towers["T1"] = Tower("T1")
        put_in_tower(game, "infantry_1")
        tank = game.convoy.machines[0]
        game.start()
        game.update(3.0)
        self.assertEqual(tank.current_hp, 200)
        game.update(0.1)
        self.assertEqual(tank.current_hp, 190)
        game.update(10)
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 10.0)
        self.assertTrue(tank.is_alive())


if __name__ == "__main__":
    unittest.main()
