from pathlib import Path
import pygame


VERTEX_BORDER_WIDTH = 8
CIRCLE_RADIUS = 20

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"



def _scale_size(size, scale_factor):
    """Multiplies the size with the size factor, or 1 if it's lower than 1"""
    return max(1, round(size * scale_factor))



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
