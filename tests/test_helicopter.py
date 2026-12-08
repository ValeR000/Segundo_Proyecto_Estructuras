# Fab: tests of the helicopters (Fab's task 6). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)
# The towers are created by hand, so these tests do not depend on the tower selection.

import unittest

from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario


def heli_game(budget=1000, helicopters=1, max_uses=3, towers=("T1", "T2", "T4")):
    """Fab. Scenario for flights. Helicopters with speed 10 and cost 50; 6 infantry soldiers at the base B (0, 0).
        Distances: B->T1 (6, 8) = 10 (1 s); T1->T2 (12, 8) = 6; T1->T4 (0, 8) = 6 (tie with T2);
        B->H (helipad 0, 10) = 10 (1 s). T3 is a candidate without tower and X is a transit vertex."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    plain = {"watch_radius": None, "height": None}
    data["elevated_graph"]["vertices"] = [
        dict({"id": "B", "x": 0, "y": 0, "vertex_type": "base"}, **plain),
        dict({"id": "T1", "x": 6, "y": 8}, **candidate),
        dict({"id": "T2", "x": 12, "y": 8}, **candidate),
        dict({"id": "T3", "x": 30, "y": 30}, **candidate),
        dict({"id": "T4", "x": 0, "y": 8}, **candidate),
        dict({"id": "H", "x": 0, "y": 10, "vertex_type": "helipad"}, **plain),
        dict({"id": "X", "x": 3, "y": 3, "vertex_type": "transit"}, **plain),
    ]
    data["elevated_graph"]["edges"] = [
        {"id": "e1", "a": "B", "b": "T1", "walk_time": 4, "moto_time": 2,
         "is_bridge": False, "max_resistance": None},
    ]
    data["soldiers"] = {"infantry": 6, "sniper": 0, "artillery": 0}
    data["helicopters"] = {"count": helicopters, "speed": 10, "cost": 50, "max_uses": max_uses}
    data["parameters"]["initial_budget"] = budget
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    use_manual_towers(game, towers)
    for helicopter in game.helicopters.values():
        helicopter.location_id = "B"  # these tests measure the times leaving from the base (D118 would put them at H)
    return game


class TestHelicopterFlight(unittest.TestCase):  # Checks a whole flight, payment, uses and positions

    def test_basic_flight(self):
        """Flight B -> T1 with 2 infantry soldiers: when it is ordered, the money and the places are reserved; when it arrives they get off;
                when it gets to its final helipad (H, the closest one to T1) the money is spent and it is free."""
        game = heli_game()
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "B", "T1")
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 50})
        self.assertEqual(heli.uses, 1)
        self.assertFalse(heli.available)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1", "infantry_2"])
        self.assertEqual(game.get_helicopter_passengers("helicopter_1"), ["infantry_1", "infantry_2"])

        game.start()
        game.update(0.5)
        x, y = game.get_helicopter_position("helicopter_1")
        self.assertAlmostEqual(x, 3)
        self.assertAlmostEqual(y, 4)

        game.update(0.5)                                   # 1 s: it gets to T1
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1", "infantry_2"])
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.get_helicopter_passengers("helicopter_1"), [])

        game.update(1.0)                                   # T1 -> H: sqrt(40) / 10 = 0.63 s
        self.assertTrue(heli.available)
        self.assertEqual(heli.location_id, "H")
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_no_move_before_start(self):
        """A flight can be ordered before the start, but it only moves while the battle is running."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game.update(5)
        self.assertEqual(game.get_helicopter_position("helicopter_1"), (0, 0))

    def test_excess_to_nearest_tower(self):
        """T1 already has 2: 1 gets off and the other 3 go to the closest tower with space.
                T2 and T4 are at the same distance (6): the smaller id wins, T2."""
        game = heli_game()
        put_in_tower_at(game, "infantry_5", "T1")
        put_in_tower_at(game, "infantry_6", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3", "infantry_4"], "B", "T1")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1"])
        game.start()
        game.update(1.0)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)
        self.assertEqual(game.towers["T2"].reserved, ["infantry_2", "infantry_3", "infantry_4"])
        game.update(0.6)                                   # T1 -> T2: 0.6 s
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_2", "infantry_3", "infantry_4"])
        self.assertEqual(game.towers["T4"].soldiers, [])
        self.assertEqual(game.helicopters["helicopter_1"].uses, 1)   # everything in only one use

    def test_leftovers_return_to_base(self):
        """If they do not fit in any tower, they go back to the base. Here H has no path on foot to the base:
                the helicopter flies them T1 -> H (0.63 s) -> B (1 s) and then goes back to H (1 s)."""
        game = heli_game(towers=("T1",))
        put_in_tower_at(game, "infantry_5", "T1")
        put_in_tower_at(game, "infantry_6", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "T1")
        game.start()
        game.update(3.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_5", "infantry_6", "infantry_1"])
        for soldier_id in ("infantry_2", "infantry_3"):
            self.assertEqual(game.soldiers[soldier_id].status, "base")
            self.assertEqual(game.soldiers[soldier_id].location_id, "B")
        self.assertFalse(game.helicopters["helicopter_1"].available)   # it still goes from B to H
        game.update(0.7)
        self.assertTrue(game.helicopters["helicopter_1"].available)
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "H")
        self.assertEqual(game.helicopters["helicopter_1"].uses, 1)   # everything in only one use

    def test_helipad_destination_and_pickup(self):
        """At a helipad all of them get off (status "helipad"). The helicopter stays at H (its closest
                helipad). Then they are picked up there and go to T1, in only one operation."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "H")
        game.start()
        game.update(1.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("helipad", "H"))
        self.assertTrue(game.helicopters["helicopter_1"].available)    # it ends at H
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "H")

        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "H", "T1")
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.7)                                   # H -> T1: sqrt(40) / 10 = 0.63 s
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1", "infantry_2"])
        self.assertEqual(game.helicopters["helicopter_1"].uses, 2)
        self.assertEqual(game.get_budget()["available"], 900)

    def test_pickup_from_tower(self):
        """Picking up at a tower frees the place, and the soldier stops attacking when it gets on."""
        game = heli_game()
        put_in_tower_at(game, "infantry_1", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1"], "T1", "T2")
        self.assertEqual(game.towers["T1"].soldiers, [])
        self.assertNotIn("infantry_1", game.next_attack)
        game.start()
        game.update(1.6)                                   # B -> T1 (1 s) and T1 -> T2 (0.6 s)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1"])

    def test_simultaneous_flights_respect_reservations(self):
        """Two flights to T1: the first one reserves the 3 places; the second one does not overfill the tower
                and its soldier ends in another tower."""
        game = heli_game(helicopters=2)
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "T1")
        game.send_helicopter("helicopter_2", ["infantry_4"], "B", "T1")
        self.assertEqual(game.towers["T1"].free_slots(), 0)
        game.start()
        game.update(1.6)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_4"])

    def test_reset_clears_flights(self):
        """reset_fab_state clears the flights in progress."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game.reset_fab_state()
        self.assertEqual(game.flights, {})


class TestHelicopterErrors(unittest.TestCase):  # Checks each error and that nothing changes if it fails

    def assert_nothing_changed(self, game):
        """Checks that a rejected flight did not change money, uses, soldiers or towers."""
        self.assertEqual(game.get_budget(), {"available": 1000, "reserved": 0})
        self.assertEqual(game.helicopters["helicopter_1"].uses, 0)
        self.assertTrue(game.helicopters["helicopter_1"].available)
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        self.assertEqual(game.towers["T1"].reserved, [])
        self.assertEqual(game.flights, {})

    def test_errors(self):
        """Each invalid case raises its error and leaves everything the same."""
        game = heli_game()
        cases = [
            (NotFoundError, ("helicopter_9", ["infantry_1"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", [], "B", "T1")),
            (InvalidDataError, ("helicopter_1", ["infantry_1", "infantry_2", "infantry_3", "infantry_4",
                                                 "infantry_5"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", ["infantry_1", "infantry_1"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", "infantry_1", "B", "T1")),
            (NotFoundError, ("helicopter_1", ["infantry_1"], "B", "ZZ")),
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "B", "T3")),   # candidate without tower
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "X", "T1")),   # transit
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "B", "B")),    # base as destination
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "T1", "T1")),  # same place
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "T1", "T2")),  # it is not at T1
            (NotFoundError, ("helicopter_1", ["ghost"], "B", "T1")),
        ]
        for error, args in cases:
            with self.assertRaises(error, msg=str(args)):
                game.send_helicopter(*args)
            self.assert_nothing_changed(game)

    def test_no_money(self):
        """Without money for the cost of the flight: error and nothing changes."""
        game = heli_game(budget=30)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        self.assertEqual(game.get_budget(), {"available": 30, "reserved": 0})

    def test_busy_and_out_of_uses(self):
        """Busy in a flight or without uses left: it can not fly."""
        game = heli_game(max_uses=1)
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_2"], "B", "T1")   # busy
        game.start()
        game.update(2.0)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_2"], "B", "T1")   # no uses left

    def test_soldier_in_transit(self):
        """A soldier that is already in a flight can not get on another one."""
        game = heli_game(helicopters=2)
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_2", ["infantry_1"], "B", "T2")

    def test_no_scenario_and_game_over(self):
        """Without a scenario, or when the game is over, a flight can not be ordered."""
        with self.assertRaises(InvalidOperationError):
            Simulation().send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game = heli_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")


def put_in_tower_at(game, soldier_id, vertex_id):
    """Fab. Puts a soldier present in the tower asked for (reserve + arrive), as if it had already arrived."""
    game.towers[vertex_id].reserve(soldier_id)
    game._arrive_at_tower(soldier_id, vertex_id)


if __name__ == "__main__":
    unittest.main()
