# Fab: tests of the dynamic bridges (Fab's task 8). They run without Pygame:
#   python -m unittest discover tests -v     (from the root of the project)
# The towers are created by hand, so these tests do not depend on the tower selection.

import unittest

from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from backend.errors import InvalidOperationError
from tests.test_clock import small_scenario


def make_game(edges, extra_vertices, rebuild_soldiers, infantry=6):
    """Fab. Builds a scenario with base B (0, 0), towers T1 (10, 0) and T2 (20, 0) and the vertices and edges
        asked for. Base rebuild time: 5 s (from small_scenario)."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    vertices = [
        {"id": "B", "x": 0, "y": 0, "vertex_type": "base", "watch_radius": None, "height": None},
        dict({"id": "T1", "x": 10, "y": 0}, **candidate),
        dict({"id": "T2", "x": 20, "y": 0}, **candidate),
    ]
    for vertex_id, x, y in extra_vertices:
        vertices.append(dict({"id": vertex_id, "x": x, "y": y}, **candidate))
    data["elevated_graph"]["vertices"] = vertices
    data["elevated_graph"]["edges"] = edges
    data["soldiers"] = {"infantry": infantry, "sniper": 0, "artillery": 0}
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(rebuild_soldiers)
    tower_ids = []
    for vertex in vertices:
        if vertex["id"] != "B":
            tower_ids.append(vertex["id"])
    use_manual_towers(game, tower_ids)
    return game


def edge(edge_id, a, b, walk, moto, resistance=None):
    """Fab. GE edge for the JSON; if a resistance is given, it is a bridge."""
    return {"id": edge_id, "a": a, "b": b, "walk_time": walk, "moto_time": moto,
            "is_bridge": resistance is not None, "max_resistance": resistance}


def bridge_game(rebuild_soldiers=2):
    """Fab. Bridge e1 B-T1 (on foot 4, motorcycle 2, resistance 2) and another way B-T2 (20 / 5) + T2-T1 (3 / 1)."""
    edges = [edge("e1", "B", "T1", 4, 2, 2), edge("e4", "B", "T2", 20, 5), edge("e2", "T1", "T2", 3, 1)]
    return make_game(edges, [], rebuild_soldiers)


def route_game(rebuild_soldiers):
    """Fab. B-T1 (4 / 2); bridge e2 T1-T2 (3 / 1, resistance 1); B-T2 (20 / 10); bridge e5 T1-T3 (3 / 1,
        resistance 1). T3 (10, 10) can only be reached by the bridge e5."""
    edges = [edge("e1", "B", "T1", 4, 2), edge("e2", "T1", "T2", 3, 1, 1),
             edge("e4", "B", "T2", 20, 10), edge("e5", "T1", "T3", 3, 1, 1)]
    return make_game(edges, [("T3", 10, 10)], rebuild_soldiers)


class TestWear(unittest.TestCase):  # Checks the wear and the destruction

    def test_moto_wears_foot_does_not(self):
        """A motorcycle that crosses takes 1; a soldier on foot takes nothing."""
        game = bridge_game()
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1", "infantry_2"], "T1")  # one motorcycle with two soldiers: it takes 1
        game.send_on_foot("infantry_3", "T1")
        game.start()
        game.update(4.0)
        self.assertEqual(bridge.current_resistance, 1)
        self.assertTrue(bridge.enabled)

    def test_destroy_and_rebuild(self):
        """Two motorcycles leave the bridge at 0: it is destroyed and the rebuild starts with the first 2
                free soldiers of the base. It takes 5 / 2 = 2.5 s and at the end the bridge is like new."""
        game = bridge_game(rebuild_soldiers=2)
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        self.assertEqual(bridge.current_resistance, 0)
        self.assertFalse(bridge.enabled)
        self.assertEqual(game.get_rebuilds()[0]["soldiers"], ["infantry_3", "infantry_4"])
        self.assertEqual(game.soldiers["infantry_3"].status, "rebuilding")
        self.assertEqual(game.soldiers["infantry_3"].location_id, "B")
        game.update(2.4)
        self.assertFalse(bridge.enabled)
        game.update(0.1)                                     # 4.5 s = 2.0 + 2.5
        self.assertTrue(bridge.enabled)
        self.assertEqual(bridge.current_resistance, 2)
        self.assertEqual(game.soldiers["infantry_3"].status, "base")
        self.assertEqual(game.get_rebuilds(), [])

    def test_started_crossing_finishes(self):
        """Three motorcycles cross at the same time: the second one destroys it and the third one, that had already entered,
                finishes crossing without taking more (the resistance does not go below 0)."""
        game = bridge_game(rebuild_soldiers=5)               # nobody rebuilds: there are 3 free
        bridge = game.elevated_graph.get_edge("e1")
        for soldier_id in ("infantry_1", "infantry_2", "infantry_3"):
            game.send_by_motorcycle([soldier_id], "T1")
        game.start()
        game.update(2.0)
        self.assertEqual(bridge.current_resistance, 0)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)

    def test_rebuilding_soldier_is_busy(self):
        """A soldier that is rebuilding can not leave to another place."""
        game = bridge_game(rebuild_soldiers=2)
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_3", "T2")


class TestQueue(unittest.TestCase):  # Checks the rebuild queue

    def test_waits_for_soldiers(self):
        """With N = 5 and only 4 free, the bridge waits in the queue. When one more is bought, the rebuild
                starts in the next step and takes 5 / 5 = 1 s from there (the waiting does not count)."""
        game = bridge_game(rebuild_soldiers=5)
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(3.0)
        self.assertEqual(game.get_rebuild_queue(), ["e1"])
        self.assertEqual(game.get_rebuilds(), [])
        game.buy_soldier("infantry")
        game.update(0.1)                                     # 3.1 s: it starts
        self.assertEqual(game.get_rebuild_queue(), [])
        self.assertEqual(len(game.get_rebuilds()[0]["soldiers"]), 5)
        game.update(0.9)
        self.assertFalse(bridge.enabled)
        game.update(0.1)                                     # 4.1 s = 3.1 + 1
        self.assertTrue(bridge.enabled)


class TestReroute(unittest.TestCase):  # Checks the new route, the stop and the retry

    def test_reroute_with_alternative(self):
        """On foot from B to T2 (by e1 + e2 = 7 s). A motorcycle destroys e2 at 3 s: the soldier on foot, who goes
                by e1, finishes that part and goes on by T1-B-T2 (4 + 4 + 20): it arrives at 28 s."""
        game = route_game(rebuild_soldiers=10)               # nobody rebuilds
        game.send_on_foot("infantry_1", "T2")
        game.send_by_motorcycle(["infantry_2"], "T2")
        game.start()
        game.update(3.0)
        self.assertFalse(game.elevated_graph.get_edge("e2").enabled)
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T1", "B", "T2"])
        game.update(24.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.soldiers["infantry_1"].location_id, "T2")

    def test_stop_and_retry(self):
        """On foot from B to T3 (e1 + e5). A motorcycle destroys e5 at 3 s and T3 has no other path: the soldier
                finishes e1 and stops at T1 (it stays in transit and keeps its place in T3). With N = 1 the bridge
                is rebuilt at 8 s (3 + 5); the stopped soldier tries again, goes on by e5 and arrives at 11 s."""
        game = route_game(rebuild_soldiers=1)
        game.send_on_foot("infantry_1", "T3")
        game.send_by_motorcycle(["infantry_2"], "T3")
        game.start()
        game.update(4.0)
        self.assertEqual(game.get_stopped_soldiers(), [("infantry_1", "T1")])
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("transit", None))
        self.assertEqual(game.get_soldier_position("infantry_1"), (10, 0))
        self.assertIn("infantry_1", game.towers["T3"].reserved)
        game.update(3.9)                                     # 7.9 s: still stopped
        self.assertEqual(game.get_stopped_soldiers(), [("infantry_1", "T1")])
        game.update(0.1)                                     # 8.0 s: rebuilt, it tries again
        self.assertEqual(game.get_stopped_soldiers(), [])
        game.update(2.9)
        self.assertEqual(soldier.status, "transit")
        game.update(0.1)                                     # 11.0 s
        self.assertEqual((soldier.status, soldier.location_id), ("tower", "T3"))

    def test_reset_clears_bridges_state(self):
        """reset_fab_state clears the rebuilds and the queue."""
        game = bridge_game()
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        game.reset_fab_state()
        self.assertEqual(game.get_rebuilds(), [])
        self.assertEqual(game.get_rebuild_queue(), [])


if __name__ == "__main__":
    unittest.main()
