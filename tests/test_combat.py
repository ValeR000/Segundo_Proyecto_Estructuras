# Fab: tests of the combat (Fab's task 3). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)
# The towers are created by hand, so these tests do not depend on the tower selection.

import unittest

from backend.simulation.simulation import Simulation
from backend.model.stats import effective_range
from backend.model.tower import Tower
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario


def combat_game(convoy, soldiers, beta=0.5):
    """Fab. Creates a simulation with the tower T1 (x=5, y=5, height 3) built and the convoy at IN (0, 10).
        The distance from T1 to the convoy is sqrt(50) = 7.07. With beta 0.5: infantry reaches 12.5.
        convoy and soldiers are dicts of amounts by type, like in the JSON."""
    data = small_scenario()
    data["convoy"] = {"tank": 0, "truck": 0, "robot": 0}
    data["soldiers"] = {"infantry": 0, "sniper": 0, "artillery": 0}
    data["convoy"].update(convoy)
    data["soldiers"].update(soldiers)
    data["parameters"]["beta"] = beta
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    game.towers["T1"] = Tower("T1")
    return game


def put_in_tower(game, soldier_id):
    """Fab. Reserves a place in T1 and makes the soldier arrive (like the trips do)."""
    game.towers["T1"].reserve(soldier_id)
    game._arrive_at_tower(soldier_id, "T1")


def machine(game, machine_id):
    """Fab. Looks for a machine of the convoy by its id."""
    for m in game.convoy.machines:
        if m.id == machine_id:
            return m
    return None


class TestEffectiveRange(unittest.TestCase):  # Checks the formula Ref = Rbase * (1 + beta * z)

    def test_formula(self):
        """5 * (1 + 0.5 * 3) = 12.5; with beta 0 or height 0 it is the base range."""
        self.assertEqual(effective_range(5, 0.5, 3), 12.5)
        self.assertEqual(effective_range(20, 0, 7), 20)
        self.assertEqual(effective_range(15, 2, 0), 15)

    def test_invalid_values(self):
        """Negative numbers, text, None or booleans raise InvalidDataError."""
        for args in ((-1, 0, 0), (5, -0.1, 0), (5, 0, -2), ("5", 0, 0), (5, None, 0), (5, 0, True)):
            with self.assertRaises(InvalidDataError):
                effective_range(*args)


class TestArrive(unittest.TestCase):  # Checks the arrival of a soldier at a tower

    def test_arrive_ok(self):
        """When it arrives it becomes present, with status tower and its vertex."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        soldier = game.soldiers["infantry_1"]
        self.assertEqual(soldier.status, "tower")
        self.assertEqual(soldier.location_id, "T1")
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])

    def test_arrive_errors(self):
        """Tower or soldier that do not exist, or no reserved place: error and nothing changes."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        with self.assertRaises(NotFoundError):
            game._arrive_at_tower("infantry_1", "B")
        with self.assertRaises(NotFoundError):
            game._arrive_at_tower("ghost", "T1")
        with self.assertRaises(InvalidOperationError):
            game._arrive_at_tower("infantry_1", "T1")  # no reserved place
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        self.assertNotIn("infantry_1", game.next_attack)


class TestCombat(unittest.TestCase):  # Checks turns, targets, artillery and rewards

    def test_attacks_next_instant_and_frequency(self):
        """Infantry does not attack in the same step it arrives; it attacks in the next one and then every 1 s."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.start()
        tank = machine(game, "tank_1")
        game.update(0.1)                   # step 1: first attack
        self.assertEqual(tank.current_hp, 190)
        game.update(0.9)                   # steps 2 to 10: it waits
        self.assertEqual(tank.current_hp, 190)
        game.update(0.1)                   # step 11: second attack
        self.assertEqual(tank.current_hp, 180)

    def test_arrive_during_battle(self):
        """A soldier that arrives at 0.5 s attacks in the next step (0.6 s)."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        game.start()
        game.update(0.5)
        put_in_tower(game, "infantry_1")
        self.assertEqual(machine(game, "tank_1").current_hp, 200)
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 190)

    def test_soldier_in_base_does_not_attack(self):
        """A soldier that is not in a tower does not attack."""
        game = combat_game({"tank": 1}, {"sniper": 1})
        game.start()
        game.update(5)
        self.assertEqual(machine(game, "tank_1").current_hp, 200)

    def test_out_of_range_then_ready(self):
        """Out of range it does not attack; when the convoy enters its range it shoots right away.
                To simulate it, beta is changed (the convoy movement is tested in test_convoy)."""
        game = combat_game({"tank": 1}, {"infantry": 1}, beta=0)  # range 5 < 7.07
        put_in_tower(game, "infantry_1")
        game.start()
        game.update(2)
        self.assertEqual(machine(game, "tank_1").current_hp, 200)
        game.parameters["beta"] = 0.5                              # range 12.5
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 190)

    def test_lowest_hp_target(self):
        """Infantry attacks the live machine with the least life (the robot, 50)."""
        game = combat_game({"tank": 1, "truck": 1, "robot": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.start()
        game.update(0.1)
        self.assertEqual(machine(game, "robot_1").current_hp, 40)
        self.assertEqual(machine(game, "truck_1").current_hp, 100)

    def test_tie_by_text_id(self):
        """Same life: the smaller id in text order. robot_1 before robot_10, and robot_10 before robot_2."""
        game = combat_game({"robot": 10}, {"sniper": 1})
        put_in_tower(game, "sniper_1")
        game.start()
        game.update(0.1)                                   # 50 of damage destroys robot_1
        self.assertFalse(machine(game, "robot_1").is_alive())
        game.update(2)                                     # second shot of the sniper
        self.assertFalse(machine(game, "robot_10").is_alive())
        self.assertTrue(machine(game, "robot_2").is_alive())

    def test_artillery_hits_all(self):
        """The artillery hurts every live machine: it destroys the robot and the truck and leaves the tank at 100."""
        game = combat_game({"tank": 1, "truck": 1, "robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")
        game.start()
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 100)
        self.assertFalse(machine(game, "truck_1").is_alive())
        self.assertFalse(machine(game, "robot_1").is_alive())
        self.assertEqual(game.get_budget()["available"], 1000 + 100 + 50)

    def test_reward_once_and_no_attack_on_dead(self):
        """Two infantry soldiers in the same step: the first one destroys the robot (10 of life) and the second one
                attacks the tank, not the dead robot. The reward of the robot comes in only once."""
        game = combat_game({"tank": 1, "robot": 1}, {"infantry": 2})
        machine(game, "robot_1").take_damage(40)
        put_in_tower(game, "infantry_1")
        put_in_tower(game, "infantry_2")
        game.start()
        game.update(0.1)
        self.assertFalse(machine(game, "robot_1").is_alive())
        self.assertEqual(machine(game, "tank_1").current_hp, 190)
        self.assertEqual(game.get_budget()["available"], 1050)
        game.update(3)
        self.assertEqual(game.get_budget()["available"], 1050)

    def test_no_error_when_convoy_destroyed(self):
        """When all the machines are destroyed, the soldiers stop attacking without errors."""
        game = combat_game({"robot": 1}, {"artillery": 1, "sniper": 1})
        put_in_tower(game, "artillery_1")
        put_in_tower(game, "sniper_1")
        game.start()
        game.update(10)
        self.assertTrue(game.convoy.is_destroyed())
        self.assertEqual(game.get_budget()["available"], 1050)

    def test_reset_clears_turns(self):
        """reset_fab_state clears the attack turns."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.reset_fab_state()
        self.assertEqual(game.next_attack, {})


if __name__ == "__main__":
    unittest.main()
