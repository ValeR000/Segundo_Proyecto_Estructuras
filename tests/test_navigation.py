# Tests of the reactive navigation of the convoy (Part 12)

import unittest

from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.navigation import choose_next_edge, planned_route
from backend.errors import NotFoundError
from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from tests.test_combat import put_in_tower


def time_weight(edge):
    """Weight without danger: only t(e)."""
    return edge.travel_time()


def build_maze(vertices, corridors):
    """Builds a GM. vertices: (id, x, y, type); corridors: (id, a, b, length) with speed 1."""
    maze = MazeGraph()
    for vertex_id, x, y, vertex_type in vertices:
        maze.add_vertex(Vertex(vertex_id, x, y, vertex_type))
    for edge_id, a, b, length in corridors:
        maze.add_edge(Edge(edge_id, a, b, length=length, speed=1))
    return maze


def scenario_data(alpha):
    """Scenario dict. Up IN-U-OUT costs 10 + 10 = 20; down IN-D-OUT costs 11 + 11 = 22.
    The tower T1 at (10, 13), height 0 and beta 0: an infantry soldier (range 5) only reaches U."""
    vertices = [("IN", 0, 0, "entrance"), ("U", 10, 10, None), ("D", 10, -10, None), ("OUT", 20, 0, "exit")]
    corridors = [("up1", "IN", "U", 10), ("up2", "U", "OUT", 10),
                 ("down1", "IN", "D", 11), ("down2", "D", "OUT", 11)]

    maze_vertices = []
    for vertex_id, x, y, vertex_type in vertices:
        maze_vertices.append({"id": vertex_id, "x": x, "y": y, "vertex_type": vertex_type})
    maze_edges = []
    for edge_id, a, b, length in corridors:
        maze_edges.append({"id": edge_id, "a": a, "b": b, "length": length, "speed": 1})

    return {
        "elevated_graph": {
            "vertices": [
                {"id": "B", "x": 0, "y": 0, "vertex_type": "base", "watch_radius": None, "height": None},
                {"id": "T1", "x": 10, "y": 13, "vertex_type": "tower_candidate", "watch_radius": 8, "height": 0},
            ],
            "edges": [
                {"id": "e1", "a": "B", "b": "T1", "walk_time": 4, "moto_time": 2,
                 "is_bridge": False, "max_resistance": None},
            ],
        },
        "maze_graph": {"vertices": maze_vertices, "edges": maze_edges},
        "convoy": {"tank": 1, "truck": 0, "robot": 0},
        "soldiers": {"infantry": 1, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 0, "speed": 10, "cost": 50, "max_uses": 3},
        "parameters": {"max_towers": 1, "d0": 10, "alpha": alpha, "beta": 0,
                       "initial_budget": 1000, "rebuild_base_time": 5},
    }


def started_game(alpha, watched):
    """Started game; with watched there is an infantry soldier present in T1 watching U."""
    game = Simulation()
    game.load_scenario(scenario_data(alpha))
    game.set_rebuild_soldiers(1)
    use_manual_towers(game, ["T1"])
    if watched:
        put_in_tower(game, "infantry_1")
    game.start()
    return game


class TestChooseNextEdge(unittest.TestCase):  # choose_next_edge on a small GM

    def test_first_edge_of_cheapest_path(self):
        """It chooses the first corridor of the cheapest path."""
        # IN-A-OUT costs 2 + 2 = 4; IN-B-OUT costs 3 + 3 = 6
        maze = build_maze([("IN", 0, 0, "entrance"), ("A", 5, 5, None), ("B", 5, -5, None), ("OUT", 10, 0, "exit")],
                          [("c1", "IN", "A", 2), ("c2", "A", "OUT", 2), ("c3", "IN", "B", 3), ("c4", "B", "OUT", 3)])
        self.assertEqual(choose_next_edge(maze, "IN", None, time_weight), "c1")

    def test_does_not_go_back_if_there_is_another_option(self):
        """If the best path goes back but there is another option, it takes the other one."""
        # From M, going back to P costs 1 + 1 = 2 and going on by X costs 5 + 5 = 10: it goes on by X
        maze = build_maze([("P", 0, 0, "entrance"), ("M", 5, 0, None), ("X", 10, 5, None), ("OUT", 10, 0, "exit")],
                          [("back", "P", "M", 1), ("short", "P", "OUT", 1), ("mx", "M", "X", 5), ("xo", "X", "OUT", 5)])
        self.assertEqual(choose_next_edge(maze, "M", "P", time_weight), "mx")

    def test_dead_end_goes_back(self):
        """In a dead end with no other way out, it goes back."""
        # D only connects with P: the only option is to go back
        maze = build_maze([("P", 0, 0, "entrance"), ("D", 5, 0, None), ("OUT", 10, 0, "exit")],
                          [("pd", "P", "D", 1), ("po", "P", "OUT", 1)])
        self.assertEqual(choose_next_edge(maze, "D", "P", time_weight), "pd")

    def test_tie_smaller_edge_id(self):
        """Same cost: the smaller corridor id wins."""
        # Both routes cost 4; k0 wins (smaller id) even if it leads to the vertex B
        maze = build_maze([("IN", 0, 0, "entrance"), ("A", 5, 5, None), ("B", 5, -5, None), ("OUT", 10, 0, "exit")],
                          [("k1", "IN", "A", 2), ("a_out", "A", "OUT", 2), ("k0", "IN", "B", 2), ("b_out", "B", "OUT", 2)])
        self.assertEqual(choose_next_edge(maze, "IN", None, time_weight), "k0")

    def test_entrance_without_previous(self):
        """It works at the entrance, where there is no previous vertex."""
        # At the entrance (previous_id None) every neighbor counts: the only one goes to the exit
        maze = build_maze([("IN", 0, 0, "entrance"), ("OUT", 10, 0, "exit")], [("c1", "IN", "OUT", 4)])
        self.assertEqual(choose_next_edge(maze, "IN", None, time_weight), "c1")

    def test_no_neighbor_reaches_exit(self):
        """If no neighbor reaches the exit, it raises NotFoundError(current_id)."""
        maze = build_maze([("IN", 0, 0, "entrance"), ("A", 5, 0, None), ("OUT", 10, 0, "exit")],
                          [("c1", "IN", "A", 1)])
        with self.assertRaises(NotFoundError) as caught:
            choose_next_edge(maze, "IN", None, time_weight)
        self.assertEqual(caught.exception.args[0], "IN")

    def test_planned_route(self):
        """planned_route gives the current vertex, the chosen corridor and the rest of the way to the exit."""
        maze = build_maze([("IN", 0, 0, "entrance"), ("A", 5, 5, None), ("B", 5, -5, None), ("OUT", 10, 0, "exit")],
                          [("c1", "IN", "A", 2), ("c2", "A", "OUT", 2), ("c3", "IN", "B", 3), ("c4", "B", "OUT", 3)])
        vertices, edges, cost = planned_route(maze, "IN", "c3", time_weight)

        edge_ids = []
        for edge in edges:
            edge_ids.append(edge.id)
        self.assertEqual(vertices, ["IN", "B", "OUT"])
        self.assertEqual(edge_ids, ["c3", "c4"])
        self.assertEqual(cost, 6)


class TestConvoyNavigation(unittest.TestCase):  # The navigation inside a game

    def test_high_alpha_takes_unwatched_route(self):
        """In a game, with a big alpha the convoy avoids the watched route."""
        game = started_game(alpha=1, watched=True)
        self.assertEqual(game.get_convoy_route()[0], ["IN", "U", "OUT"])  # when it was loaded there was no danger

        game.update(0.1)
        self.assertEqual(game.convoy_edge_id, "down1")

    def test_alpha_zero_takes_shortest(self):
        """In a game, with alpha = 0 the convoy takes the shortest route."""
        game = started_game(alpha=0, watched=True)
        game.update(0.1)
        self.assertEqual(game.convoy_edge_id, "up1")

    def test_current_route_changes(self):
        """get_current_convoy_route starts where the convoy is, ends at the exit and changes after a decision."""
        game = started_game(alpha=1, watched=True)
        self.assertIs(game.get_current_convoy_route(), game.get_convoy_route())  # before deciding

        game.update(0.1)  # first decision at IN
        vertices, edges, cost = game.get_current_convoy_route()
        self.assertEqual(vertices, ["IN", "D", "OUT"])
        self.assertIsNot(game.get_current_convoy_route(), game.get_convoy_route())
        self.assertEqual(game.get_convoy_route()[0], ["IN", "U", "OUT"])  # the first route does not change

        game.update(11)  # it gets to D (11 s) and decides again
        vertices, edges, cost = game.get_current_convoy_route()
        self.assertEqual(vertices[0], "D")
        self.assertEqual(vertices[-1], "OUT")
        self.assertEqual(cost, 11)

    def test_reset_on_load(self):
        """Loading a scenario resets the planned route."""
        game = started_game(alpha=0, watched=False)
        game.update(0.1)
        self.assertIsNotNone(game.current_convoy_route)

        game.started = False  # only to be able to load again in the test
        game.load_scenario(scenario_data(0))
        self.assertIsNone(game.current_convoy_route)
        self.assertIs(game.get_current_convoy_route(), game.get_convoy_route())


if __name__ == "__main__":
    unittest.main()
