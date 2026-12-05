# Pruebas de Prim y de D_T(B,p) con path (Parte 9)

import unittest

from backend.graphs.EG import ElevatedGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.prim import prim, mst_weight
from backend.algorithms.path import path
from backend.errors import NotFoundError


def build_elevated():
    """GE pequeño: X-Y desconectados de B, M solo en moto, C con dos aristas de igual walk_time."""
    graph = ElevatedGraph()
    graph.add_vertex(Vertex("B", 0, 0, "base"))
    for vertex_id, x in (("A", 1), ("C", 2), ("D", 3), ("M", 4), ("X", 9), ("Y", 10)):
        graph.add_vertex(Vertex(vertex_id, x, 1, "transit"))
    graph.add_edge(Edge("e1", "B", "A", walk_time=2))
    graph.add_edge(Edge("e7", "B", "C", walk_time=4))   # se descubre primero
    graph.add_edge(Edge("e5", "A", "C", walk_time=4))   # mismo peso, id menor
    graph.add_edge(Edge("e6", "C", "D", walk_time=1, moto_time=1))
    graph.add_edge(Edge("e8", "C", "M", moto_time=3))   # solo moto
    graph.add_edge(Edge("e9", "X", "Y", walk_time=1))
    return graph


class TestPrim(unittest.TestCase):  # MST de la componente de la base

    def setUp(self):
        self.graph = build_elevated()
        self.label = prim(self.graph, "B", mst_weight)

    def test_disconnected_vertex_out(self):
        self.assertNotIn("X", self.label)
        self.assertNotIn("Y", self.label)

    def test_moto_only_vertex_out(self):
        self.assertNotIn("M", self.label)
        with self.assertRaises(NotFoundError):
            path(self.graph, self.label, "M", mst_weight)

    def test_tie_smaller_edge_id_wins(self):
        self.assertEqual(self.label["C"], ("A", "e5", 4))

        tree_edges = []
        for previous, edge_id, weight in self.label.values():
            if edge_id is not None:
                tree_edges.append(edge_id)
        self.assertEqual(sorted(tree_edges), ["e1", "e5", "e6"])

    def test_tree_distance_is_sum(self):
        vertices, edges, cost = path(self.graph, self.label, "D", mst_weight)

        self.assertEqual(vertices, ["B", "A", "C", "D"])
        self.assertEqual(cost, 2 + 4 + 1)


if __name__ == "__main__":
    unittest.main()
