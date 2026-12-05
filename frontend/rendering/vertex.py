from functools import lru_cache
from pathlib import Path

import pygame

from backend.graphs.graph import Graph
from backend.graphs.vertex import Vertex

VERTEX_BORDER_WIDTH = 8
CIRCLE_RADIUS = 20

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


@lru_cache(maxsize=8)
def _get_label_font(size):
    return pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), size)


def _scale_size(size, scale_factor):
    """Multiplies the size with the size factor, or 1 if it's lower than 1"""
    return max(1, round(size * scale_factor))


def draw_vertices(surface, visor, graph: Graph, mouse_position=None):
    if surface.get_size() != visor.screen:
        raise ValueError("surface")

    if mouse_position is None:
        mouse_position = pygame.mouse.get_pos()
    hovered_vertex = get_vertex_at_position(
        surface,
        visor,
        graph,
        mouse_position,
    )

    previous_clip = surface.get_clip()
    active_area = visor.get_active_screen_area()
    surface.set_clip(previous_clip.clip(active_area))

    try:
        for vertex in graph.vertices.values():
            center = visor.world_to_screen((vertex.x, vertex.y))
            draw_vertex(
                vertex,
                visor,
                surface,
                center,
                vertex is hovered_vertex,
            )
    finally:
        surface.set_clip(previous_clip)

    return hovered_vertex


def draw_sprite_vertices(surface, visor, sprites, mouse_position=None):
    if mouse_position is None:
        mouse_position = pygame.mouse.get_pos()

    sprites.update_from_visor(visor, mouse_position)
    sprites.draw_on(surface, visor)
    return sprites.get_vertex_at_position(visor, mouse_position)


def draw_tower_radii(surface, visor, graph):
    if surface.get_size() != visor.screen:
        raise ValueError("surface")

    scale_factor = visor.get_scaling_factor()
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    border_width = max(1, round(2 * scale_factor))
    previous_clip = surface.get_clip()
    active_area = visor.get_active_screen_area()
    surface.set_clip(previous_clip.clip(active_area))

    try:
        for vertex in graph.vertices.values():
            if vertex.vertex_type != "tower_candidate":
                continue
            if vertex.watch_radius is None:
                continue

            center = visor.world_to_screen((vertex.x, vertex.y))
            radius = _scale_size(vertex.watch_radius, scale_factor)
            pygame.draw.circle(
                overlay,
                (255, 255, 0, 40),
                center,
                radius,
            )
            pygame.draw.circle(
                overlay,
                (255, 255, 0, 220),
                center,
                radius,
                width=border_width,
            )

        surface.blit(overlay, (0, 0))
    finally:
        surface.set_clip(previous_clip)


def get_vertex_at_position(surface, visor, graph: Graph, mouse_position):
    if surface.get_size() != visor.screen:
        raise ValueError("surface")
    if not visor.screen_pos_in_active_area(mouse_position):
        return None

    scale_factor = visor.get_scaling_factor()
    scaled_radius = _scale_size(CIRCLE_RADIUS, scale_factor)

    for vertex in graph.vertices.values():
        center = visor.world_to_screen((vertex.x, vertex.y))
        if _point_in_circle(mouse_position, center, scaled_radius):
            return vertex

    return None


def _point_in_circle(point, center, radius):
    dx = point[0] - center[0]
    dy = point[1] - center[1]
    return dx * dx + dy * dy <= radius * radius


def draw_vertex(vertex: Vertex, visor, surface, center, hovered=False):

    scale_factor = visor.get_scaling_factor()
    scaled_radius = _scale_size(CIRCLE_RADIUS, scale_factor)
    scaled_width = _scale_size(VERTEX_BORDER_WIDTH, scale_factor)
    #base, candidato, transito, helipuerto, entrada o salida
    match (vertex.vertex_type):
        case "base":
            color = "#00FF00" if hovered else "#464069"
            pygame.draw.circle(surface, color, center, scaled_radius, width=scaled_width)
            letter = _get_label_font(16).render("B", True, "#FFFFFF")
            surface.blit(letter, letter.get_rect(center=center))

    
    label_font = _get_label_font(16)
    
    label = label_font.render(str(vertex.id), True, "#FFFFFF")
    label_rect = label.get_rect(
        midbottom=(center[0], center[1] - scaled_radius - 2)
    )
    surface.blit(label, label_rect)

