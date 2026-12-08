# Tests of Prim and of D_T(B,p) with path (Part 9)

import unittest

from backend.graphs.EG import ElevatedGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.algorithms.prim import prim, mst_weight
from backend.algorithms.path import path
from backend.errors import NotFoundError


def build_elevated():
    """Small GE: X-Y not connected to B, M only by motorcycle, C with two edges of the same walk_time."""
    graph = ElevatedGraph()
    graph.add_vertex(Vertex("B", 0, 0, "base"))
    for vertex_id, x in (("A", 1), ("C", 2), ("D", 3), ("M", 4), ("X", 9), ("Y", 10)):
        graph.add_vertex(Vertex(vertex_id, x, 1, "transit"))
    graph.add_edge(Edge("e1", "B", "A", walk_time=2))
    graph.add_edge(Edge("e7", "B", "C", walk_time=4))   # it is found first
    graph.add_edge(Edge("e5", "A", "C", walk_time=4))   # same weight, smaller id
    graph.add_edge(Edge("e6", "C", "D", walk_time=1, moto_time=1))
    graph.add_edge(Edge("e8", "C", "M", moto_time=3))   # only motorcycle
    graph.add_edge(Edge("e9", "X", "Y", walk_time=1))
    return graph


class TestPrim(unittest.TestCase):  # MST of the component of the base

    def setUp(self):
        """Every test starts with the same GE and the Prim label from the base."""
        self.graph = build_elevated()
        self.label = prim(self.graph, "B", mst_weight)

    def test_disconnected_vertex_out(self):
        """Vertices that can not be reached from the base are not in the label."""
        self.assertNotIn("X", self.label)
        self.assertNotIn("Y", self.label)

    def test_moto_only_vertex_out(self):
        """A vertex that can only be reached by motorcycle is not in the tree (it can not be walked)."""
        self.assertNotIn("M", self.label)
        with self.assertRaises(NotFoundError):
            path(self.graph, self.label, "M", mst_weight)

    def test_tie_smaller_edge_id_wins(self):
        """Two edges with the same weight reach C: the one with the smaller id (e5) wins, even if e7 was found first."""
        self.assertEqual(self.label["C"], ("A", "e5", 4))

        tree_edges = []
        for previous, edge_id, weight in self.label.values():
            if edge_id is not None:
                tree_edges.append(edge_id)
        self.assertEqual(sorted(tree_edges), ["e1", "e5", "e6"])

    def test_tree_distance_is_sum(self):
        """D_T(B, D) is the sum of the walking times through the tree: 2 + 4 + 1."""
        vertices, edges, cost = path(self.graph, self.label, "D", mst_weight)

        self.assertEqual(vertices, ["B", "A", "C", "D"])
        self.assertEqual(cost, 2 + 4 + 1)


if __name__ == "__main__":
    unittest.main()
