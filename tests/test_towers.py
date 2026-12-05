# Pruebas de la selección de torres y de plan_defense (Parte 10)

import unittest

from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.prim import prim, mst_weight
from backend.algorithms.towers import select_towers
from backend.errors import InvalidOperationError
from backend.simulation.simulation import Simulation


def build_graphs(candidates, links, corridors):
    """candidates: (id, x, y, radio); links: (id_arista, id_candidato, walk_time) desde la base B;
    corridors: (id, x_medio, y_medio, length). Cada corredor va de (x-1, y) a (x+1, y)."""
    elevated = ElevatedGraph()
    elevated.add_vertex(Vertex("B", 0, 0, "base"))
    for vertex_id, x, y, radius in candidates:
        elevated.add_vertex(Vertex(vertex_id, x, y, "tower_candidate", radius, 0))
    for edge_id, vertex_id, walk_time in links:
        elevated.add_edge(Edge(edge_id, "B", vertex_id, walk_time=walk_time))

    maze = MazeGraph()
    for edge_id, x, y, length in corridors:
        maze.add_vertex(Vertex(edge_id + "_a", x - 1, y))
        maze.add_vertex(Vertex(edge_id + "_b", x + 1, y))
        maze.add_edge(Edge(edge_id, edge_id + "_a", edge_id + "_b", length=length, speed=1))

    label = prim(elevated, "B", mst_weight)
    return elevated, maze, label


class TestSelectTowers(unittest.TestCase):  # Algoritmo de selección con S(p)

    def test_candidate_outside_component_not_chosen(self):
        elevated, maze, label = build_graphs(
            [("T_in", 10, 0, 3), ("T_far", 50, 0, 3)],
            [("e1", "T_in", 1)],                      # T_far no tiene camino a pie desde B
            [("c1", 10, 0, 2), ("c2", 50, 0, 100)])
        result = select_towers(elevated, maze, label, 5, 10)

        self.assertEqual(result["towers"], ["T_in"])
        self.assertEqual(result["covered_edges"], ["c1"])

    def test_same_corridors_only_one(self):
        elevated, maze, label = build_graphs(
            [("T1", 10, 0, 5), ("T2", 11, 0, 5)],
            [("e1", "T1", 1), ("e2", "T2", 2)],
            [("c1", 9, 0, 4), ("c2", 12, 0, 4)])
        result = select_towers(elevated, maze, label, 2, 10)

        self.assertEqual(result["towers"], ["T1"])
        self.assertEqual(result["total_coverage"], 8)

    def test_tie_smaller_distance_wins(self):
        # TA: 20 / (1 + 10/10) = 10;  TB: 15 / (1 + 5/10) = 10. Gana TB por menor D_T.
        elevated, maze, label = build_graphs(
            [("TA", 10, 0, 1), ("TB", 30, 0, 1)],
            [("e1", "TA", 10), ("e2", "TB", 5)],
            [("c1", 10, 0, 20), ("c2", 30, 0, 15)])
        result = select_towers(elevated, maze, label, 1, 10)

        self.assertEqual(result["towers"], ["TB"])

    def test_tie_smaller_id_wins(self):
        # Mismo S(p) y mismo D_T: gana T1 aunque T2 se agregó primero.
        elevated, maze, label = build_graphs(
            [("T2", 10, 0, 1), ("T1", 30, 0, 1)],
            [("e1", "T2", 5), ("e2", "T1", 5)],
            [("c1", 10, 0, 7), ("c2", 30, 0, 7)])
        result = select_towers(elevated, maze, label, 1, 10)

        self.assertEqual(result["towers"], ["T1"])

    def test_stops_at_max_towers(self):
        elevated, maze, label = build_graphs(
            [("T1", 10, 0, 1), ("T2", 30, 0, 1), ("T3", 50, 0, 1)],
            [("e1", "T1", 1), ("e2", "T2", 1), ("e3", "T3", 1)],
            [("c1", 10, 0, 9), ("c2", 30, 0, 8), ("c3", 50, 0, 7)])
        result = select_towers(elevated, maze, label, 2, 10)

        self.assertEqual(result["towers"], ["T1", "T2"])

    def test_stops_without_new_coverage(self):
        elevated, maze, label = build_graphs(
            [("T1", 10, 0, 1), ("T2", 30, 0, 1)],
            [("e1", "T1", 1), ("e2", "T2", 1)],
            [("c1", 10, 0, 6)])                       # T2 no vigila nada
        result = select_towers(elevated, maze, label, 5, 10)

        self.assertEqual(result["towers"], ["T1"])
        self.assertEqual(result["covered_edges"], ["c1"])
        self.assertEqual(result["total_coverage"], 6)


def scenario_data(max_towers):
    """T1 vigila c1 (length 10) y T2 vigila c3 (length 6); c2 no lo vigila nadie."""
    return {
        "elevated_graph": {
            "vertices": [
                {"id": "B", "x": 10, "y": 0, "vertex_type": "base", "watch_radius": None, "height": None},
                {"id": "T1", "x": 0, "y": 10, "vertex_type": "tower_candidate", "watch_radius": 3, "height": 0},
                {"id": "T2", "x": 20, "y": 10, "vertex_type": "tower_candidate", "watch_radius": 3, "height": 0},
            ],
            "edges": [
                {"id": "e1", "a": "B", "b": "T1", "walk_time": 1, "moto_time": None,
                 "is_bridge": False, "max_resistance": None},
                {"id": "e2", "a": "B", "b": "T2", "walk_time": 1, "moto_time": None,
                 "is_bridge": False, "max_resistance": None},
            ],
        },
        "maze_graph": {
            "vertices": [
                {"id": "IN", "x": -2, "y": 10, "vertex_type": "entrance"},
                {"id": "M", "x": 2, "y": 10, "vertex_type": None},
                {"id": "N", "x": 18, "y": 10, "vertex_type": None},
                {"id": "OUT", "x": 22, "y": 10, "vertex_type": "exit"},
            ],
            "edges": [
                {"id": "c1", "a": "IN", "b": "M", "length": 10, "speed": 1},
                {"id": "c2", "a": "M", "b": "N", "length": 16, "speed": 1},
                {"id": "c3", "a": "N", "b": "OUT", "length": 6, "speed": 1},
            ],
        },
        "convoy": {"tank": 1, "truck": 0, "robot": 0},
        "soldiers": {"infantry": 2, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 0, "speed": 10, "cost": 50, "max_uses": 3},
        "parameters": {"max_towers": max_towers, "d0": 10, "alpha": 1, "beta": 0.5,
                       "initial_budget": 1000, "rebuild_base_time": 5},
    }


class TestPlanDefense(unittest.TestCase):  # plan_defense, replanificar y prepare_start en Simulation

    def setUp(self):
        self.game = Simulation()
        self.game.load_scenario(scenario_data(2))
        self.game.plan_defense()

    def test_proposal(self):
        proposal = self.game.get_proposal()

        self.assertEqual(proposal["towers"], ["T1", "T2"])
        self.assertEqual(sorted(proposal["tree_edges"]), ["e1", "e2"])
        self.assertEqual(proposal["total_coverage"], 16)
        self.assertEqual(sorted(self.game.towers), ["T1", "T2"])
        self.assertFalse(self.game.proposal_outdated)

    def test_replan_present_soldier_returns_to_base(self):
        soldier = self.game.soldiers["infantry_1"]
        self.game.towers["T2"].reserve("infantry_1")
        self.game.towers["T2"].arrive("infantry_1")
        soldier.status = "tower"
        soldier.location_id = "T2"
        kept_tower = self.game.towers["T1"]

        self.game.elevated_graph.disable_edge("e2")  # T2 queda fuera de la componente de la base
        self.game.plan_defense()

        self.assertEqual(sorted(self.game.towers), ["T1"])
        self.assertIs(self.game.towers["T1"], kept_tower)
        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")

    def test_replan_reserved_soldier_raises_and_keeps_state(self):
        soldier = self.game.soldiers["infantry_2"]
        self.game.towers["T2"].reserve("infantry_2")
        soldier.status = "transit"
        soldier.location_id = None
        previous_proposal = self.game.get_proposal()

        self.game.elevated_graph.disable_edge("e2")
        with self.assertRaises(InvalidOperationError) as error:
            self.game.plan_defense()

        self.assertEqual(error.exception.args, ("T2",))
        self.assertEqual(sorted(self.game.towers), ["T1", "T2"])
        self.assertEqual(self.game.towers["T2"].reserved, ["infantry_2"])
        self.assertIs(self.game.get_proposal(), previous_proposal)
        self.assertEqual(soldier.status, "transit")

    def test_prepare_start_without_towers_raises(self):
        game = Simulation()
        game.load_scenario(scenario_data(2))
        game.elevated_graph.disable_edge("e1")
        game.elevated_graph.disable_edge("e2")  # ningún candidato en la componente de la base

        with self.assertRaises(InvalidOperationError) as error:
            game.prepare_start()

        self.assertEqual(error.exception.args, ("towers",))


if __name__ == "__main__":
    unittest.main()
