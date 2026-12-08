# Fab: tests of the end conditions (Fab's task 4). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)
# In some cases the convoy is put at the exit by hand with convoy.move_to, so we do not wait for the whole trip.

import unittest

from backend.errors import InvalidOperationError
from tests.test_combat import combat_game, put_in_tower


class TestEnd(unittest.TestCase):  # Checks the three endings and the ties of the PDF

    def test_victory_elimination(self):
        """The artillery destroys the robot and the truck with one hit: victory by elimination at 0.1 s."""
        game = combat_game({"truck": 1, "robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")
        game.start()
        game.update(0.1)
        self.assertEqual(game.get_result(), "victory_elimination")
        self.assertEqual(game.get_clock(), 0.1)
        game.update(10)
        self.assertEqual(game.get_clock(), 0.1)  # the clock stays frozen

    def test_defeat(self):
        """A live machine at the exit: defeat."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.convoy.move_to("OUT")
        game.update(0.1)
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 0.1)
        self.assertFalse(game.is_running())

    def test_no_defeat_before_start(self):
        """Before the start nothing is checked, even if the convoy is at the exit."""
        game = combat_game({"tank": 1}, {})
        game.convoy.move_to("OUT")
        game.update(1)
        self.assertIsNone(game.get_result())

    def test_tie_attack_before_exit(self):
        """Tie: the convoy is at the exit and the last machine dies in that same step.
                The attacks go first, so the resistance wins (victory by elimination)."""
        game = combat_game({"robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")   # T1 reaches the exit OUT (distance 7.07 < 37.5)
        game.convoy.move_to("OUT")
        game.start()
        game.update(0.1)
        self.assertEqual(game.get_result(), "victory_elimination")

    def test_tie_exit_before_time(self):
        """Tie: the convoy gets to the exit exactly at 300 s. The exit goes before the time: defeat.
                The corridor is made 300 s long so the convoy arrives moving by itself."""
        game = combat_game({"tank": 1}, {})
        game.maze_graph.get_edge("c1").length = 300
        game.start()
        game.update(299.9)
        self.assertIsNone(game.get_result())
        game.update(0.1)
        self.assertEqual(game.get_clock(), 300.0)
        self.assertEqual(game.get_result(), "defeat")

    def test_victory_resistance(self):
        """Without arrival or elimination, at 300 s the resistance wins."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.update(300)
        self.assertEqual(game.get_result(), "victory_resistance")

    def test_no_buy_after_defeat(self):
        """When the game is over nothing can be bought."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.convoy.move_to("OUT")
        game.update(0.1)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")


if __name__ == "__main__":
    unittest.main()
