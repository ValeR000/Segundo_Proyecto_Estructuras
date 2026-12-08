# Fab: tests of buying soldiers and the budget (Fab's task 2). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)

import unittest

from backend.simulation.simulation import Simulation
from backend.errors import InvalidDataError, InvalidOperationError
from tests.test_clock import small_scenario


def loaded_game(budget=1000):
    """Fab. Creates a simulation with the small scenario loaded and the money asked for (not started)."""
    data = small_scenario()
    data["parameters"]["initial_budget"] = budget
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    return game


class TestBuySoldier(unittest.TestCase):  # Checks valid purchases, errors, and that nothing changes if they fail

    def test_buy_ok(self):
        """Buying infantry: it appears at the base, with the next id, and 100 is paid."""
        game = loaded_game()
        soldier_id = game.buy_soldier("infantry")
        self.assertEqual(soldier_id, "infantry_2")  # the scenario already has infantry_1
        soldier = game.soldiers[soldier_id]
        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")
        self.assertEqual(game.get_budget(), {"available": 900, "reserved": 0})

    def test_ids_continue(self):
        """The ids follow the order by type: sniper_1, sniper_2."""
        game = loaded_game()
        self.assertEqual(game.buy_soldier("sniper"), "sniper_1")
        self.assertEqual(game.buy_soldier("sniper"), "sniper_2")
        self.assertEqual(game.get_budget()["available"], 400)

    def test_exact_budget(self):
        """With the exact money it can be bought and the money stays at 0, never negative."""
        game = loaded_game(500)
        game.buy_soldier("artillery")
        self.assertEqual(game.get_budget()["available"], 0)

    def test_not_enough_money(self):
        """Without enough money there is an error and nothing is created or paid."""
        game = loaded_game(250)
        before = len(game.soldiers)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("sniper")
        self.assertEqual(len(game.soldiers), before)
        self.assertEqual(game.get_budget()["available"], 250)

    def test_invalid_type(self):
        """A type that does not exist (or that is not text) raises InvalidDataError."""
        game = loaded_game()
        for bad in ("tank", "", None, 5, ["infantry"]):
            with self.assertRaises(InvalidDataError):
                game.buy_soldier(bad)
        self.assertEqual(game.get_budget()["available"], 1000)

    def test_no_scenario(self):
        """Without a scenario nothing can be bought."""
        with self.assertRaises(InvalidOperationError):
            Simulation().buy_soldier("infantry")

    def test_buy_during_battle(self):
        """Soldiers can also be bought during the battle."""
        game = loaded_game()
        game.start()
        game.update(1)
        self.assertEqual(game.buy_soldier("infantry"), "infantry_2")

    def test_no_buy_after_end(self):
        """When the game is over nothing can be bought and nothing changes."""
        game = loaded_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")
        self.assertEqual(game.get_budget()["available"], 1000)


class TestBudget(unittest.TestCase):  # Checks money reservations and rewards

    def test_reserve_and_spend(self):
        """Reserving moves money to reserved; spending it takes it out of reserved."""
        game = loaded_game()
        game._reserve_money(50)
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 50})
        game._spend_reserved(50)
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_reserve_too_much(self):
        """More than the available money can not be reserved, and nothing changes."""
        game = loaded_game(40)
        with self.assertRaises(InvalidOperationError):
            game._reserve_money(50)
        self.assertEqual(game.get_budget(), {"available": 40, "reserved": 0})

    def test_reserved_money_cannot_buy(self):
        """The reserved money can not be used to buy soldiers."""
        game = loaded_game(150)
        game._reserve_money(100)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")

    def test_collect_reward(self):
        """Destroying the tank adds 150 to the available money."""
        game = loaded_game(0)
        tank = game.convoy.machines[0]
        killed = tank.take_damage(tank.max_hp)
        self.assertTrue(killed)
        game._collect_reward(tank)
        self.assertEqual(game.get_budget()["available"], 150)


if __name__ == "__main__":
    unittest.main()
