# Fab: tests of the ground trips (Fab's task 7). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)
# The towers are created by hand, so these tests do not depend on the tower selection.

import unittest

from backend.simulation.simulation import Simulation, walk_weight, moto_weight
from tests.helpers import use_manual_towers
from backend.graphs.edge import Edge
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario
from tests.test_helicopter import put_in_tower_at


def ground_game():
    """Fab. Test GE (times on foot / by motorcycle):
        B -e1(4 / 2)- T1 -e2(3 / no motorcycle)- T2 ;  B -e4(20 / 5)- T2 ;  B -e3(5 / 1)- H (helipad).
        T3 is an isolated tower (no paths) and X a transit vertex. 4 infantry soldiers at the base."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    plain = {"watch_radius": None, "height": None}
    data["elevated_graph"]["vertices"] = [
        dict({"id": "B", "x": 0, "y": 0, "vertex_type": "base"}, **plain),
        dict({"id": "T1", "x": 10, "y": 0}, **candidate),
        dict({"id": "T2", "x": 20, "y": 0}, **candidate),
        dict({"id": "T3", "x": 40, "y": 0}, **candidate),
        dict({"id": "H", "x": 0, "y": 10, "vertex_type": "helipad"}, **plain),
        dict({"id": "X", "x": 5, "y": 5, "vertex_type": "transit"}, **plain),
    ]

    def edge(edge_id, a, b, walk, moto):
        """Builds the dict of a GE edge (not a bridge) for the JSON."""
        return {"id": edge_id, "a": a, "b": b, "walk_time": walk, "moto_time": moto,
                "is_bridge": False, "max_resistance": None}

    data["elevated_graph"]["edges"] = [
        edge("e1", "B", "T1", 4, 2),
        edge("e2", "T1", "T2", 3, None),
        edge("e3", "B", "H", 5, 1),
        edge("e4", "B", "T2", 20, 5),
        edge("e5", "B", "X", 1, 1),
    ]
    data["soldiers"] = {"infantry": 4, "sniper": 0, "artillery": 0}
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    use_manual_towers(game, ("T1", "T2", "T3"))
    return game


class TestWeights(unittest.TestCase):  # Checks the weight functions on foot and by motorcycle

    def test_weights(self):
        """They return the time of the transport, or infinity if the edge does not allow it."""
        both = Edge("a", "B", "T1", walk_time=4, moto_time=2)
        foot_only = Edge("b", "B", "T1", walk_time=3, moto_time=None)
        self.assertEqual(walk_weight(both), 4)
        self.assertEqual(moto_weight(both), 2)
        self.assertEqual(moto_weight(foot_only), float("inf"))


class TestGroundTrips(unittest.TestCase):  # Checks routes, times, arrivals and positions

    def test_on_foot_to_tower(self):
        """On foot from B to T1 (4 s): it leaves in transit with a reserved place and arrives present in the tower."""
        game = ground_game()
        trip_id = game.send_on_foot("infantry_1", "T1")
        self.assertEqual(trip_id, "trip_1")
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1"])
        game.start()
        game.update(2.0)
        x, y = game.get_soldier_position("infantry_1")
        self.assertAlmostEqual(x, 5)
        self.assertAlmostEqual(y, 0)
        game.update(2.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.trips, {})

    def test_foot_takes_shortest_route(self):
        """On foot from B to T2: B-T1-T2 costs 7 and B-T2 costs 20. It arrives at 7 s, not before."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T2")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T1", "T2"])
        game.start()
        game.update(6.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1"])

    def test_moto_avoids_foot_only_path(self):
        """By motorcycle, e2 can not be used: two soldiers go together by B-T2 and take 5 s."""
        game = ground_game()
        game.send_by_motorcycle(["infantry_1", "infantry_2"], "T2")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T2"])
        game.start()
        game.update(5.0)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1", "infantry_2"])

    def test_destroyed_bridge_is_avoided(self):
        """With e1 disabled, on foot from B to T1 it goes by B-T2-T1 (20 + 3 = 23 s)."""
        game = ground_game()
        game.elevated_graph.disable_edge("e1")
        game.send_on_foot("infantry_1", "T1")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T2", "T1"])
        game.start()
        game.update(22.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")

    def test_tower_to_base(self):
        """A soldier leaves T1 and goes back to the base: it frees its place and stops attacking when it leaves."""
        game = ground_game()
        put_in_tower_at(game, "infantry_1", "T1")
        game.send_on_foot("infantry_1", "B")
        self.assertEqual(game.towers["T1"].soldiers, [])
        self.assertNotIn("infantry_1", game.next_attack)
        game.start()
        game.update(4.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("base", "B"))

    def test_helipad_and_back(self):
        """On foot to a helipad (5 s) it becomes "helipad"; from there to T1 by H-B-T1 (5 + 4 = 9 s)."""
        game = ground_game()
        game.send_on_foot("infantry_1", "H")
        game.start()
        game.update(5.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("helipad", "H"))
        game.send_on_foot("infantry_1", "T1")
        game.update(9.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])

    def test_trip_ids_increase(self):
        """Each trip gets a new id."""
        game = ground_game()
        self.assertEqual(game.send_on_foot("infantry_1", "T1"), "trip_1")
        self.assertEqual(game.send_on_foot("infantry_2", "T1"), "trip_2")

    def test_position_standing(self):
        """A soldier that is not moving is at the coordinates of its vertex; one that does not exist raises NotFoundError."""
        game = ground_game()
        self.assertEqual(game.get_soldier_position("infantry_1"), (0, 0))
        with self.assertRaises(NotFoundError):
            game.get_soldier_position("ghost")

    def test_reset_clears_trips(self):
        """reset_fab_state clears the trips and resets the counter."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T1")
        game.reset_fab_state()
        self.assertEqual(game.trips, {})
        self.assertEqual(game.trip_counter, 0)


class TestGroundErrors(unittest.TestCase):  # Checks each error and that nothing changes if it fails

    def test_errors(self):
        """Each invalid case raises its error and leaves everything the same."""
        game = ground_game()
        put_in_tower_at(game, "infantry_3", "T1")
        cases = [
            (InvalidDataError, game.send_by_motorcycle, (["infantry_1", "infantry_2", "infantry_4"], "T1")),
            (InvalidDataError, game.send_by_motorcycle, ([], "T1")),
            (InvalidDataError, game.send_by_motorcycle, (["infantry_1", "infantry_1"], "T1")),
            (InvalidDataError, game.send_by_motorcycle, ("infantry_1", "T1")),
            (NotFoundError, game.send_on_foot, ("ghost", "T1")),
            (NotFoundError, game.send_on_foot, ("infantry_1", "ZZ")),
            (InvalidOperationError, game.send_on_foot, ("infantry_1", "X")),     # transit
            (InvalidOperationError, game.send_on_foot, ("infantry_1", "B")),     # same place
            (InvalidOperationError, game.send_by_motorcycle, (["infantry_1", "infantry_3"], "T2")),  # different places
            (NotFoundError, game.send_on_foot, ("infantry_1", "T3")),            # isolated tower: no route
        ]
        for error, method, args in cases:
            with self.assertRaises(error, msg=str(args)):
                method(*args)
            self.assertEqual(game.trips, {})
            self.assertEqual(game.soldiers["infantry_1"].status, "base")
            self.assertEqual(game.towers["T1"].reserved, [])

    def test_no_route_for_moto(self):
        """If the only path does not allow motorcycles (infinite cost), there is no route."""
        game = ground_game()
        game.elevated_graph.disable_edge("e4")
        game.elevated_graph.disable_edge("e1")
        game.elevated_graph.add_edge(Edge("e6", "B", "T1", walk_time=1, moto_time=None))
        with self.assertRaises(NotFoundError):
            game.send_by_motorcycle(["infantry_1"], "T2")

    def test_tower_without_space(self):
        """T1 with 2 present: 2 more do not fit by motorcycle (error), but 1 on foot does."""
        game = ground_game()
        put_in_tower_at(game, "infantry_3", "T1")
        put_in_tower_at(game, "infantry_4", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_by_motorcycle(["infantry_1", "infantry_2"], "T1")
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        game.send_on_foot("infantry_1", "T1")
        self.assertEqual(game.towers["T1"].free_slots(), 0)

    def test_soldier_already_traveling(self):
        """A soldier on the way can not leave in another trip or in a helicopter."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_1", "T2")

    def test_no_scenario_and_game_over(self):
        """Without a scenario, or when the game is over, a trip can not be ordered."""
        with self.assertRaises(InvalidOperationError):
            Simulation().send_on_foot("infantry_1", "T1")
        game = ground_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_1", "T1")


if __name__ == "__main__":
    unittest.main()
