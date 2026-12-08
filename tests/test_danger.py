# Pruebas del peligro P(e) y del peso del convoy w(e) (Parte 11)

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
    """GM con un corredor c1 de (0, 0) a (10, 0): t = 10, punto medio (5, 0)."""
    maze = MazeGraph()
    maze.add_vertex(Vertex("IN", 0, 0, "entrance"))
    maze.add_vertex(Vertex("OUT", 10, 0, "exit"))
    maze.add_edge(Edge("c1", "IN", "OUT", length=10, speed=1))
    return maze


def two_routes_maze():
    """Arriba IN-U-OUT cuesta 10 + 10 = 20; abajo IN-D-OUT cuesta 11 + 11 = 22."""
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
    """Simulación armada a mano: GE con la base y una torre T en (tower_x, tower_y)."""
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
    """Pone un soldado en la torre T: presente (dispara) o reservado (en camino)."""
    tower = game.towers["T"]
    if present:
        game.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, "T", "tower")
        tower.soldiers.append(soldier_id)
    else:
        game.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, "B", "transit")
        tower.reserved.append(soldier_id)


def danger_of(game, edge_id):
    edge = game.maze_graph.get_edge(edge_id)
    return edge_danger(edge, game.maze_graph, game.towers, game.soldiers,
                       game.elevated_graph, game.parameters["beta"])


class TestEdgeDanger(unittest.TestCase):  # P(e) con los 3 puntos del corredor

    def test_no_soldiers(self):
        game = make_game(one_corridor_maze(), 5, 4)
        edge = game.maze_graph.get_edge("c1")

        self.assertEqual(danger_of(game, "c1"), 0)
        self.assertEqual(game.convoy_weight(edge), 10)

    def test_only_middle_point(self):
        # Infantería: alcance 5. Torre en (5, 4): medio a 4 (sí); extremos a 6,4 (no).
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "inf_1", "infantry")
        edge = game.maze_graph.get_edge("c1")

        self.assertEqual(point_danger(5, 0, game.towers, game.soldiers, game.elevated_graph, 0), 10)
        self.assertEqual(point_danger(0, 0, game.towers, game.soldiers, game.elevated_graph, 0), 0)
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)
        self.assertAlmostEqual(game.convoy_weight(edge), 10 + 10 / 3 * 10)

    def test_out_of_range_then_beta_or_height(self):
        # Torre en (5, 6): medio a 6 y extremos a 7,8. Con alcance 5 no llega a ninguno.
        game = make_game(one_corridor_maze(), 5, 6, height=2, beta=0)
        put_soldier(game, "inf_1", "infantry")
        self.assertEqual(danger_of(game, "c1"), 0)

        # Subiendo beta: 5 · (1 + 0,2 · 2) = 7, llega solo al medio
        game.parameters["beta"] = 0.2
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)

        # Subiendo la altura: 5 · (1 + 0,1 · 4) = 7, llega solo al medio
        game = make_game(one_corridor_maze(), 5, 6, height=4, beta=0.1)
        put_soldier(game, "inf_1", "infantry")
        self.assertAlmostEqual(danger_of(game, "c1"), 10 / 3 * 10)

    def test_reserved_does_not_count(self):
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "inf_1", "infantry", present=False)

        self.assertEqual(danger_of(game, "c1"), 0)
        self.assertEqual(game.get_edge_dangers(), {"c1": 0})

    def test_artillery_counts_once(self):
        # Artillero: alcance 15, llega a los 3 puntos. D = 100 · 0,2 = 20 en cada uno, aunque dañe a todas.
        game = make_game(one_corridor_maze(), 5, 4)
        put_soldier(game, "art_1", "artillery")

        self.assertAlmostEqual(danger_of(game, "c1"), 20 * 10)

    def test_alpha_zero(self):
        game = make_game(one_corridor_maze(), 5, 4, alpha=0)
        put_soldier(game, "art_1", "artillery")
        edge = game.maze_graph.get_edge("c1")

        self.assertGreater(danger_of(game, "c1"), 0)
        self.assertEqual(game.convoy_weight(edge), 10)

    def test_get_edge_dangers(self):
        game = make_game(two_routes_maze(), 10, 13)
        put_soldier(game, "inf_1", "infantry")
        dangers = game.get_edge_dangers()

        self.assertEqual(sorted(dangers.keys()), ["down1", "down2", "up1", "up2"])
        self.assertAlmostEqual(dangers["up1"], 10 / 3 * 10)
        self.assertEqual(dangers["down1"], 0)


class TestConvoyRoute(unittest.TestCase):  # Dijkstra con self.convoy_weight

    def route_ids(self, game):
        label = dijkstra(game.maze_graph, "IN", game.convoy_weight)
        vertices, edges, cost = path(game.maze_graph, label, "OUT", game.convoy_weight)
        return vertices

    def test_high_alpha_avoids_watched_route(self):
        # Infantería en (10, 13): llega a U (a 3) y a nada más. up1 y up2: P = 10/3 · 10 cada uno.
        game = make_game(two_routes_maze(), 10, 13, alpha=1)
        put_soldier(game, "inf_1", "infantry")

        self.assertEqual(self.route_ids(game), ["IN", "D", "OUT"])

    def test_alpha_zero_takes_shortest(self):
        game = make_game(two_routes_maze(), 10, 13, alpha=0)
        put_soldier(game, "inf_1", "infantry")

        self.assertEqual(self.route_ids(game), ["IN", "U", "OUT"])

    def test_reload_with_towers(self):
        # Cargar otro escenario con torres y soldados del anterior: la ruta nueva se calcula sin peligro
        game = Simulation()
        game.load_scenario(build_scenario_data(False))
        game.towers["T1"] = Tower("T1")
        game.towers["T1"].soldiers.append("infantry_1")

        game.load_scenario(build_scenario_data(False))
        self.assertEqual(game.get_convoy_route()[2], 5 + 2.5)
        self.assertEqual(game.get_towers(), [])


if __name__ == "__main__":
    unittest.main()
