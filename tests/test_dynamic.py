# Tests of the dynamic graph: editing GE and GM before the start (Part 13)

import unittest

from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.errors import InvalidDataError, InvalidOperationError
from backend.simulation.simulation import Simulation
from tests.test_towers import scenario_data


class TestGraphRemove(unittest.TestCase):  # remove_edge / remove_vertex of the graph classes

    def test_remove_vertex_removes_its_edges(self):
        """Removing a vertex also removes all its edges, from the graph and from the neighbors."""
        maze = MazeGraph()
        maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
        maze.add_vertex(Vertex("A", 5, 0))
        maze.add_vertex(Vertex("OUT", 10, 0, "exit"))
        maze.add_edge(Edge("c1", "IN", "A", length=5, speed=1))
        maze.add_edge(Edge("c2", "A", "OUT", length=5, speed=1))

        maze.remove_vertex("A")

        self.assertNotIn("A", maze.vertices)
        self.assertNotIn("c1", maze.edges)
        self.assertNotIn("c2", maze.edges)
        self.assertEqual(maze.vertices["IN"].connections, [])
        self.assertEqual(maze.vertices["OUT"].connections, [])


class TestDynamicSimulation(unittest.TestCase):  # Edits from Simulation before the start

    def setUp(self):
        """Every test starts with the scenario of test_towers loaded (2 candidates, a straight maze)."""
        self.game = Simulation()
        self.game.load_scenario(scenario_data(2))  # GE: B, T1, T2; GM: IN - M - N - OUT (same scenario as test_towers)
        self.game.plan_defense()

    def test_remove_base_raises_and_nothing_changes(self):
        """The base can not be removed: InvalidOperationError and the graph stays the same."""
        with self.assertRaises(InvalidOperationError) as error:
            self.game.remove_elevated_vertex("B")

        self.assertEqual(error.exception.args, ("B",))
        self.assertIn("B", self.game.elevated_graph.vertices)
        self.assertIn("e1", self.game.elevated_graph.edges)
        self.assertFalse(self.game.proposal_outdated)

    def test_replace_entrance_route_uses_new_one(self):
        """If the entrance is replaced, at the start the route is calculated again from the new entrance."""
        self.game.remove_maze_vertex("IN")
        self.game.add_maze_vertex({"id": "IN2", "x": 0, "y": 20, "vertex_type": "entrance"})
        self.game.add_maze_edge({"id": "c0", "a": "IN2", "b": "M", "length": 3, "speed": 1})

        self.game.prepare_start()
        vertices, edges, cost = self.game.get_convoy_route()

        self.assertEqual(vertices, ["IN2", "M", "N", "OUT"])
        self.assertEqual(self.game.convoy.current_vertex_id, "IN2")
        self.assertFalse(self.game.route_outdated)

    def test_remove_exit_then_prepare_start_raises(self):
        """Without an exit the graph can be edited, but the game can not start."""
        self.game.remove_maze_vertex("OUT")

        with self.assertRaises(InvalidOperationError) as error:
            self.game.prepare_start()

        self.assertEqual(error.exception.args, ("exit",))

    def test_pending_order_reported_then_cancelled(self):
        """preview_edit reports the soldier with a pending order, and the edit cancels that order."""
        soldier = self.game.soldiers["infantry_1"]
        self.game.towers["T2"].reserve("infantry_1")

        preview = self.game.preview_edit()
        self.assertEqual(preview["cancelled_orders"], ["infantry_1"])
        self.assertEqual(preview["back_to_base"], [])

        self.game.remove_maze_edge("c2")

        self.assertEqual(self.game.towers["T2"].reserved, [])
        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")

    def test_remove_vertex_with_tower_soldier_back_to_base(self):
        """Removing a vertex with a tower removes the tower and sends its soldiers to the base."""
        soldier = self.game.soldiers["infantry_1"]
        self.game.towers["T2"].reserve("infantry_1")
        self.game.towers["T2"].arrive("infantry_1")
        soldier.status = "tower"
        soldier.location_id = "T2"

        preview = self.game.preview_edit("T2")
        self.assertEqual(preview["back_to_base"], ["infantry_1"])

        self.game.remove_elevated_vertex("T2")

        self.assertNotIn("T2", self.game.towers)
        self.assertNotIn("e2", self.game.elevated_graph.edges)
        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")

    def test_edit_after_start_raises_and_nothing_changes(self):
        """After the start the graph can not be edited: error and nothing changes."""
        self.game.started = True

        with self.assertRaises(InvalidOperationError) as error:
            self.game.remove_maze_edge("c2")

        self.assertEqual(error.exception.args, ("started",))
        self.assertIn("c2", self.game.maze_graph.edges)
        self.assertFalse(self.game.proposal_outdated)

    def test_any_edit_marks_proposal_outdated(self):
        """Each of the 8 edit methods marks the proposal (and the route) as old."""
        game = self.game
        edits = [  # (method, data)
            (game.add_elevated_vertex, {"id": "H", "x": 3, "y": 3, "vertex_type": "helipad",
                                        "watch_radius": None, "height": None}),
            (game.add_elevated_edge, {"id": "e3", "a": "B", "b": "H", "walk_time": 2, "moto_time": None,
                                      "is_bridge": False, "max_resistance": None}),
            (game.remove_elevated_edge, "e3"),
            (game.remove_elevated_vertex, "H"),
            (game.add_maze_vertex, {"id": "Z", "x": 5, "y": 5, "vertex_type": None}),
            (game.add_maze_edge, {"id": "c9", "a": "M", "b": "Z", "length": 1, "speed": 1}),
            (game.remove_maze_edge, "c9"),
            (game.remove_maze_vertex, "Z"),
        ]
        for method, data in edits:
            game.plan_defense()
            self.assertFalse(game.proposal_outdated)
            method(data)
            self.assertTrue(game.proposal_outdated)
            self.assertTrue(game.route_outdated)

    def test_pending_trip_from_tower_goes_back(self):  # D104: pending trip + edit
        """A trip from a tower is cancelled by an edit: the soldier goes back into its tower."""
        game = self.game
        soldier = game.soldiers["infantry_1"]
        game.towers["T1"].reserve("infantry_1")
        game._arrive_at_tower("infantry_1", "T1")
        game.send_on_foot("infantry_1", "T2")
        self.assertEqual(soldier.status, "transit")

        preview = game.preview_edit()
        self.assertEqual(preview["cancelled_orders"], ["infantry_1"])

        game.remove_maze_edge("c2")

        self.assertEqual(game.trips, {})
        self.assertEqual(soldier.status, "tower")
        self.assertEqual(soldier.location_id, "T1")
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])
        self.assertEqual(game.towers["T2"].reserved, [])
        self.assertIn("infantry_1", game.next_attack)


class TestDynamicFlights(unittest.TestCase):  # D104: pending flight + edit

    def test_pending_flight_is_undone(self):
        """A flight is cancelled by an edit: money and use come back and the soldiers go back to where they were."""
        data = scenario_data(2)
        data["helicopters"]["count"] = 1
        game = Simulation()
        game.load_scenario(data)
        game.plan_defense()
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "B", "T2")
        helicopter = game.helicopters["helicopter_1"]
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 50})

        preview = game.preview_edit()
        self.assertEqual(preview["cancelled_orders"], ["infantry_1", "infantry_2"])

        game.remove_maze_edge("c2")

        self.assertEqual(game.flights, {})
        for soldier_id in ("infantry_1", "infantry_2"):
            self.assertEqual(game.soldiers[soldier_id].status, "base")
            self.assertEqual(game.soldiers[soldier_id].location_id, "B")
        self.assertEqual(game.get_budget(), {"available": 1000, "reserved": 0})
        self.assertTrue(helicopter.available)
        self.assertEqual(helicopter.uses, 0)
        self.assertEqual(helicopter.location_id, "B")
        self.assertEqual(game.towers["T2"].reserved, [])


class TestPart15(unittest.TestCase):  # Part 15: removed helipad and ids as text

    def test_remove_helipad_soldier_back_to_base(self):
        """Removing a helipad sends the soldiers waiting there to the base, and preview_edit warns about them."""
        game = Simulation()
        game.load_scenario(scenario_data(2))
        game.add_elevated_vertex({"id": "H", "x": 0, "y": 10, "vertex_type": "helipad",
                                  "watch_radius": None, "height": None})
        soldier = game.soldiers["infantry_1"]
        soldier.status = "helipad"  # as if a flight had left it there
        soldier.location_id = "H"

        preview = game.preview_edit("H")
        self.assertEqual(preview["back_to_base"], ["infantry_1"])

        game.remove_elevated_vertex("H")

        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")

    def test_load_with_integer_id_raises_and_nothing_changes(self):
        """A scenario with an integer id is rejected and the previous scenario stays the same."""
        game = Simulation()
        game.load_scenario(scenario_data(2))
        elevated_graph = game.elevated_graph
        data = scenario_data(2)
        data["elevated_graph"]["vertices"][0]["id"] = 1

        with self.assertRaises(InvalidDataError) as error:
            game.load_scenario(data)

        self.assertEqual(error.exception.args, (1,))
        self.assertIs(game.elevated_graph, elevated_graph)
        self.assertIn("B", game.elevated_graph.vertices)

    def test_add_edge_with_integer_end_raises(self):
        """An edge whose end is an integer is rejected (ids must be text)."""
        game = Simulation()
        game.load_scenario(scenario_data(2))

        with self.assertRaises(InvalidDataError) as error:
            game.add_elevated_edge({"id": "e9", "a": "B", "b": 2, "walk_time": 1, "moto_time": 1,
                                    "is_bridge": False, "max_resistance": None})

        self.assertEqual(error.exception.args, (2,))
        self.assertNotIn("e9", game.elevated_graph.edges)
        self.assertFalse(game.proposal_outdated)


if __name__ == "__main__":
    unittest.main()
