# Tests of Dijkstra, path and the check entrance -> exit of load_scenario (Parts 7.1 and 7.2)

import unittest

from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.errors import NotFoundError
from backend.simulation.simulation import Simulation


def convoy_weight(edge):
    """Weight without danger (there are no towers in these tests): only t(e)."""
    return edge.travel_time()


def build_maze():
    """Small GM with two routes: IN-A-OUT costs 2 + 2 = 4 and IN-B-OUT costs 3 + 3 = 6."""
    maze = MazeGraph()
    maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
    maze.add_vertex(Vertex("A", 5, 5))
    maze.add_vertex(Vertex("B", 5, -5))
    maze.add_vertex(Vertex("OUT", 10, 0, "exit"))
    maze.add_edge(Edge("c1", "IN", "A", length=2, speed=1))
    maze.add_edge(Edge("c2", "A", "OUT", length=2, speed=1))
    maze.add_edge(Edge("c3", "IN", "B", length=3, speed=1))
    maze.add_edge(Edge("c4", "B", "OUT", length=3, speed=1))
    return maze


def build_scenario_data(isolated_exit):
    """Scenario like the one of the JSON schema; with isolated_exit the exit has no corridors.
    Other test files use it too."""
    maze_edges = [{"id": "c1", "a": "IN", "b": "M", "length": 5, "speed": 1}]
    if not isolated_exit:
        maze_edges.append({"id": "c2", "a": "M", "b": "OUT", "length": 5, "speed": 2})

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
                {"id": "M", "x": 5, "y": 10, "vertex_type": None},
                {"id": "OUT", "x": 10, "y": 10, "vertex_type": "exit"},
            ],
            "edges": maze_edges,
        },
        "convoy": {"tank": 1, "truck": 0, "robot": 0},
        "soldiers": {"infantry": 1, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 1, "speed": 10, "cost": 50, "max_uses": 3},
        "parameters": {"max_towers": 1, "d0": 10, "alpha": 1, "beta": 0.5,
                       "initial_budget": 1000, "rebuild_base_time": 5},
    }


class TestDijkstra(unittest.TestCase):  # Cheapest path in GM (Part 7.1)

    def test_with_path(self):
        """It finds the cheapest route IN-A-OUT (cost 4) and path gives it in order."""
        maze = build_maze()
        label = dijkstra(maze, "IN", convoy_weight)
        vertices, edges, cost = path(maze, label, "OUT", convoy_weight)

        edge_ids = []
        for edge in edges:
            edge_ids.append(edge.id)

        self.assertEqual(vertices, ["IN", "A", "OUT"])
        self.assertEqual(edge_ids, ["c1", "c2"])
        self.assertEqual(cost, 4)

    def test_isolated_exit(self):
        """If no corridor reaches the exit, the exit is not in the label and path raises NotFoundError."""
        maze = MazeGraph()
        maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
        maze.add_vertex(Vertex("A", 5, 0))
        maze.add_vertex(Vertex("OUT", 10, 0, "exit"))
        maze.add_edge(Edge("c1", "IN", "A", length=2, speed=1))

        label = dijkstra(maze, "IN", convoy_weight)

        self.assertNotIn("OUT", label)
        with self.assertRaises(NotFoundError):
            path(maze, label, "OUT", convoy_weight)

    def test_two_routes_change_when_closed(self):
        """If the corridor c2 is closed, the cheapest route changes to IN-B-OUT (cost 6)."""
        maze = build_maze()
        maze.disable_edge("c2")
        label = dijkstra(maze, "IN", convoy_weight)
        vertices, edges, cost = path(maze, label, "OUT", convoy_weight)

        self.assertEqual(vertices, ["IN", "B", "OUT"])
        self.assertEqual(cost, 6)


class TestLoadScenarioRoute(unittest.TestCase):  # Check entrance -> exit when the scenario is loaded (Part 7.2)

    def test_load_with_path(self):
        """Loading a scenario saves the first route of the convoy with its cost."""
        game = Simulation()
        game.load_scenario(build_scenario_data(False))
        vertices, edges, cost = game.get_convoy_route()

        self.assertEqual(vertices, ["IN", "M", "OUT"])
        self.assertEqual(cost, 5 / 1 + 5 / 2)

    def test_load_without_path_keeps_previous(self):
        """A scenario without path to the exit is rejected and the previous scenario stays the same."""
        game = Simulation()
        game.load_scenario(build_scenario_data(False))
        previous_maze = game.maze_graph
        previous_route = game.get_convoy_route()

        with self.assertRaises(NotFoundError) as error:
            game.load_scenario(build_scenario_data(True))

        self.assertEqual(error.exception.args, ("OUT",))
        self.assertIs(game.maze_graph, previous_maze)
        self.assertIs(game.get_convoy_route(), previous_route)


if __name__ == "__main__":
    unittest.main()
