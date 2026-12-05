from pathlib import Path

import pygame

from backend.model.stats import effective_range
from rendering.edge import draw_edges
from rendering.vertex import draw_sprite_vertices
from sprites import VertexSpriteGroup

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


class _ReadOnlyGraphView:
    """Lightweight read-only graph view backed by Simulation getters."""

    def __init__(self, get_vertices_fn, get_edges_fn):
        self._get_vertices = get_vertices_fn
        self._get_edges = get_edges_fn

    @property
    def vertices(self):
        return {vertex.id: vertex for vertex in self._get_vertices()}

    @property
    def edges(self):
        return {edge.id: edge for edge in self._get_edges()}

    def get_vertex(self, vertex_id):
        return self.vertices[vertex_id]

    def get_edge(self, edge_id):
        return self.edges[edge_id]


class GameWorldRenderer:
    """Renders GE, GM, towers, coverage, convoy route, and bridge resistance from Simulation."""

    def __init__(self, simulation):
        self.simulation = simulation
        self.ge_view = _ReadOnlyGraphView(
            simulation.get_elevated_vertices,
            simulation.get_elevated_edges,
        )
        self.gm_view = _ReadOnlyGraphView(
            simulation.get_maze_vertices,
            simulation.get_maze_edges,
        )
        self.ge_sprites = VertexSpriteGroup(self.ge_view, "#464069")
        self.gm_sprites = VertexSpriteGroup(self.gm_view, "#A55A2A")
        self.label_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            20,
        )

    def get_vertex_at_position(self, visor, position):
        """Return clicked GE vertex if any."""
        return self.ge_sprites.get_vertex_at_position(visor, position)

    def draw(self, surface, visor, mouse_position, selected_vertex_id=None, show_ranges=True):
        ge_vertices = self.ge_view.vertices
        gm_vertices = self.gm_view.vertices
        gm_edges = self.gm_view.edges
        ge_edges = self.ge_view.edges
        scale_factor = visor.get_scaling_factor()

        previous_clip = surface.get_clip()
        surface.set_clip(previous_clip.clip(visor.get_active_screen_area()))
        try:
            # 1. Convoy initial route & covered GM edges
            route = self.simulation.get_convoy_route()
            if route is not None:
                _, route_edges, _ = route
                for edge in route_edges:
                    if edge.a in gm_vertices and edge.b in gm_vertices:
                        va, vb = gm_vertices[edge.a], gm_vertices[edge.b]
                        pygame.draw.line(
                            surface,
                            "#FF9800",
                            visor.world_to_screen((va.x, va.y)),
                            visor.world_to_screen((vb.x, vb.y)),
                            max(2, round(6 * scale_factor)),
                        )

            proposal = self.simulation.get_proposal()
            if proposal is not None:
                for edge_id in proposal["covered_edges"]:
                    edge = gm_edges.get(edge_id)
                    if edge is not None and edge.a in gm_vertices and edge.b in gm_vertices:
                        va, vb = gm_vertices[edge.a], gm_vertices[edge.b]
                        pygame.draw.line(
                            surface,
                            "#00E5FF",
                            visor.world_to_screen((va.x, va.y)),
                            visor.world_to_screen((vb.x, vb.y)),
                            max(2, round(7 * scale_factor)),
                        )
                for edge_id in proposal["tree_edges"]:
                    edge = ge_edges.get(edge_id)
                    if edge is not None and edge.a in ge_vertices and edge.b in ge_vertices:
                        va, vb = ge_vertices[edge.a], ge_vertices[edge.b]
                        pygame.draw.line(
                            surface,
                            "#FFD54F",
                            visor.world_to_screen((va.x, va.y)),
                            visor.world_to_screen((vb.x, vb.y)),
                            max(2, round(6 * scale_factor)),
                        )
        finally:
            surface.set_clip(previous_clip)

        # 2. Graph edges
        draw_edges(surface, visor, self.gm_view, "GM")
        draw_edges(surface, visor, self.ge_view, "GE")

        # 3. Tower effective ranges & watch radii
        if show_ranges:
            self._draw_tower_ranges(surface, visor, ge_vertices)

        # 4. Graph vertices
        draw_sprite_vertices(surface, visor, self.gm_sprites, mouse_position)
        draw_sprite_vertices(surface, visor, self.ge_sprites, mouse_position)

        # 5. Selected vertex highlight, tower occupancy, and bridge resistance badges
        surface.set_clip(previous_clip.clip(visor.get_active_screen_area()))
        try:
            self._draw_tower_badges(surface, visor, ge_vertices, scale_factor)
            self._draw_bridge_badges(surface, visor, ge_vertices, ge_edges)
            if selected_vertex_id is not None and selected_vertex_id in ge_vertices:
                v = ge_vertices[selected_vertex_id]
                pygame.draw.circle(
                    surface,
                    "#00E5FF",
                    visor.world_to_screen((v.x, v.y)),
                    max(10, round(28 * scale_factor)),
                    width=max(2, round(3 * scale_factor)),
                )
        finally:
            surface.set_clip(previous_clip)

    def _draw_tower_ranges(self, surface, visor, ge_vertices):
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        scale_factor = visor.get_scaling_factor()
        soldiers_by_id = {s.id: s for s in self.simulation.get_soldiers()}
        beta = self.simulation.parameters["beta"] if self.simulation.parameters else 0

        for tower in self.simulation.get_towers():
            vertex = ge_vertices.get(tower.vertex_id)
            if vertex is None:
                continue
            center = visor.world_to_screen((vertex.x, vertex.y))
            max_reach = 0
            for soldier_id in tower.soldiers:
                soldier = soldiers_by_id.get(soldier_id)
                if soldier is not None:
                    reach = effective_range(soldier.base_range, beta, vertex.height)
                    max_reach = max(max_reach, reach)
            if max_reach > 0:
                scaled_reach = max(1, round(max_reach * scale_factor))
                pygame.draw.circle(overlay, (0, 229, 255, 28), center, scaled_reach)
                pygame.draw.circle(
                    overlay,
                    (0, 229, 255, 160),
                    center,
                    scaled_reach,
                    width=max(1, round(2 * scale_factor)),
                )

        surface.blit(overlay, (0, 0))

    def _draw_tower_badges(self, surface, visor, ge_vertices, scale_factor):
        for tower in self.simulation.get_towers():
            vertex = ge_vertices.get(tower.vertex_id)
            if vertex is None:
                continue
            center = visor.world_to_screen((vertex.x, vertex.y))
            pygame.draw.circle(
                surface,
                "#FFD54F",
                center,
                max(8, round(24 * scale_factor)),
                width=max(2, round(3 * scale_factor)),
            )
            badge = f"T {len(tower.soldiers)}+{len(tower.reserved)}/3"
            text = self.label_font.render(badge, True, "#FFD54F", "#1A1828")
            surface.blit(text, text.get_rect(midtop=(center[0], center[1] + round(22 * scale_factor))))

    def _draw_bridge_badges(self, surface, visor, ge_vertices, ge_edges):
        rebuilding_ids = {item["edge_id"] for item in self.simulation.get_rebuilds()}
        queued_ids = set(self.simulation.get_rebuild_queue())
        for edge in ge_edges.values():
            if not edge.is_bridge:
                continue
            if edge.a not in ge_vertices or edge.b not in ge_vertices:
                continue
            va, vb = ge_vertices[edge.a], ge_vertices[edge.b]
            mid = visor.world_to_screen(((va.x + vb.x) / 2, (va.y + vb.y) / 2))
            status_tag = ""
            if edge.id in rebuilding_ids:
                status_tag = " REC"
            elif edge.id in queued_ids:
                status_tag = " COLA"
            elif not edge.enabled:
                status_tag = " ROTO"
            label = f"{edge.current_resistance}/{edge.max_resistance}{status_tag}"
            color = "#FF8080" if not edge.enabled else "#A5D6A7"
            text = self.label_font.render(label, True, color, "#1A1828")
            surface.blit(text, text.get_rect(center=mid))
