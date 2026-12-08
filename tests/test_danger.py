# Tests of the danger P(e) and of the weight of the convoy w(e) (Part 11)

import unittest

from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.danger import point_danger, edge_danger
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.model.tower import Tower
from backend.model.soldier import Soldier
from backend.simulation.simulation import Simulation
from tests.test_dijkstra import build_scenario_data


def one_corridor_maze():
    """GM with one corridor c1 from (0, 0) to (10, 0): t = 10, middle point (5, 0)."""
    maze = MazeGraph()
    maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
    maze.add_vertex(Vertex("OUT", 10, 0, "exit"))
    maze.add_edge(Edge("c1", "IN", "OUT", length=10, speed=1))
    return maze


def two_routes_maze():
    """GM with two routes: up IN-U-OUT costs 10 + 10 = 20; down IN-D-OUT costs 11 + 11 = 22."""
    maze = MazeGraph()
    maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
    maze.add_vertex(Vertex("U", 10, 10))
    maze.add_vertex(Vertex("D", 10, -10))
    maze.add_vertex(Vertex("OUT", 20, 0, "exit"))
    maze.add_edge(Edge("up1", "IN", "U", length=10, speed=1))
    maze.add_edge(Edge("up2", "U", "OUT", length=10, speed=1))
    maze.add_edge(Edge("down1", "IN", "D", length=11, speed=1))
    maze.add_edge(Edge("down2", "D", "OUT", length=11, speed=1))
    return maze


def make_game(maze, tower_x, tower_y, height=0, alpha=1, beta=0):
    """Simulation built by hand: GE with the base and one tower T at (tower_x, tower_y)."""
    elevated = ElevatedGraph()
    elevated.add_vertex(Vertex("B", 0, 0, "base"))
    elevated.add_vertex(Vertex("T", tower_x, tower_y, "tower_candidate", 1, height))

    game = Simulation()
    game.elevated_graph = elevated
    game.maze_graph = maze
    game.parameters = {"alpha": alpha, "beta": beta}
    game.towers = {"T": Tower("T")}
    return game


def put_soldier(game, soldier_id, soldier_type, present=True):
    """Puts a soldier in the tower T: present (it shoots) or reserved (on the way)."""
    tower = game.towers["T"]
    if present:
        game.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, "T", "tower")
        tower.soldiers.append(soldier_id)
    else:
        game.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, "B", "transit")
        tower.reserved.append(soldier_id)


def danger_of(game, edge_id):
    """Returns P(e) of the corridor edge_id with the current state of the game."""
    edge = game.maze_graph.get_edge(edge_id)
    return edge_danger(edge, game.maze_graph, game.towers, game.soldiers,
                       game.elevated_graph, game.parameters["beta"])


class TestEdgeDanger(unittest.TestCase):  # P(e) with the 3 points of the corridor

    def test_no_soldiers(self):
        """Without soldiers in towers: P(e) = 0 and w(e) = t(e)."""
        game = make_game(one_corridor_maze(), 5, 4)
        edge = game.maze_graph.get_edge("c1")

        self.assertEqual(danger_of(game, "c1"), 0)
        self.assertEqual(game.convoy_weight(edge), 10)

    def test_only_middle_point(self):
        """A soldier that only reaches the middle point: P(e) = D / 3 * t(e)."""
        # Infantry: range 5. Tower at (5, 4): middle at 4 (yes); ends at 6.4 (no).
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "inf_1", "infantry")
        edge = game.maze_graph.get_edge("c1")

        self.assertEqual(point_danger(5, 0, game.towers, game.soldiers, game.elevated_graph, 0), 10)
        self.assertEqual(point_danger(0, 0, game.towers, game.soldiers, game.elevated_graph, 0), 0)
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)
        self.assertAlmostEqual(game.convoy_weight(edge), 10 + 10 / 3 * 10)

    def test_out_of_range_then_beta_or_height(self):
        """A soldier out of range does not count; raising beta or the height of the tower, it does."""
        # Tower at (5, 6): middle at 6 and ends at 7.8. With range 5 it reaches none.
        game = make_game(one_corridor_maze(), 5, 6, height=2, beta=0)
        put_soldier(game, "inf_1", "infantry")
        self.assertEqual(danger_of(game, "c1"), 0)

        # Raising beta: 5 * (1 + 0.2 * 2) = 7, it only reaches the middle
        game.parameters["beta"] = 0.2
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)

        # Raising the height: 5 * (1 + 0.1 * 4) = 7, it only reaches the middle
        game = make_game(one_corridor_maze(), 5, 6, height=4, beta=0.1)
        put_soldier(game, "inf_1", "infantry")
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)

    def test_reserved_does_not_count(self):
        """A reserved soldier (on the way) does not add danger."""
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "inf_1", "infantry", present=False)

        self.assertEqual(danger_of(game, "c1"), 0)
        self.assertEqual(game.get_edge_dangers(), {"c1": 0})

    def test_artillery_counts_once(self):
        """The artillery counts only once (damage * frequency), not once per machine."""
        # Artillery: range 15, it reaches the 3 points. D = 100 * 0.2 = 20 in each one, even if it hurts every machine.
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "art_1", "artillery")

        self.assertAlmostEqual(danger_of(game, "c1"), 20 * 10)

    def test_alpha_zero(self):
        """With alpha = 0 the weight is only t(e), even if there is danger."""
        game = make_game(one_corridor_maze(), 5, 4, alpha=0)
        put_soldier(game, "art_1", "artillery")
        edge = game.maze_graph.get_edge("c1")

        self.assertGreater(danger_of(game, "c1"), 0)
        self.assertEqual(game.convoy_weight(edge), 10)

    def test_get_edge_dangers(self):
        """get_edge_dangers gives P(e) of every corridor of GM."""
        game = make_game(two_routes_maze(), 10, 13)
        put_soldier(game, "inf_1", "infantry")
        dangers = game.get_edge_dangers()

        self.assertEqual(sorted(dangers.keys()), ["down1", "down2", "up1", "up2"])
        self.assertAlmostEqual(dangers["up1"], 10 / 3 * 10)
        self.assertEqual(dangers["down1"], 0)


class TestConvoyRoute(unittest.TestCase):  # Dijkstra with self.convoy_weight

    def route_ids(self, game):
        """Returns the vertices of the cheapest route IN -> OUT using game.convoy_weight."""
        label = dijkstra(game.maze_graph, "IN", game.convoy_weight)
        vertices, edges, cost = path(game.maze_graph, label, "OUT", game.convoy_weight)
        return vertices

    def test_high_alpha_avoids_watched_route(self):
        """With a big alpha, Dijkstra avoids the watched route."""
        # Infantry at (10, 13): it reaches U (at 3) and nothing else. up1 and up2: P = 10/3 * 10 each.
        game = make_game(two_routes_maze(), 10, 13, alpha=1)
        put_soldier(game, "inf_1", "infantry")

        self.assertEqual(self.route_ids(game), ["IN", "D", "OUT"])

    def test_alpha_zero_takes_shortest(self):
        """With alpha = 0, Dijkstra takes the shortest route even if it is watched."""
        game = make_game(two_routes_maze(), 10, 13, alpha=0)
        put_soldier(game, "inf_1", "infantry")

        self.assertEqual(self.route_ids(game), ["IN", "U", "OUT"])

    def test_reload_with_towers(self):
        """Loading a new scenario works even if the old one had soldiers in towers."""
        # Loading another scenario when the old one has towers and soldiers: the new route is calculated without danger
        game = Simulation()
        game.load_scenario(build_scenario_data(False))
        game.towers["T1"] = Tower("T1")
        game.towers["T1"].soldiers.append("infantry_1")

        game.load_scenario(build_scenario_data(False))
        self.assertEqual(game.get_convoy_route()[2], 5 + 2.5)
        self.assertEqual(game.get_towers(), [])


if __name__ == "__main__":
    unittest.main()
