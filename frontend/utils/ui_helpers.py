from pathlib import Path

import pygame
from pygame_visor import Visor, VisorMode

from components.button import Button
from components.input import Input

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
FONT_PATH = str(MEDIA_DIR / "fonts" / "Pixeltype.ttf")


def load_font(size):
    """Load the project's Pixeltype font clamped to at least 12px."""
    return pygame.font.Font(FONT_PATH, max(12, int(size)))


def make_button(label, return_state, width, height, font, color="#808080"):
    """Create a solid-background Button without sword-icon text offsets."""
    surface = pygame.Surface((max(1, int(width)), max(1, int(height))))
    surface.fill(color)
    button = Button(surface, label, font, return_state)
    button.text_offset = (0, 0)
    button.text_lines = button._wrap_text(label, max(1, int(width * 0.9)))
    return button


def make_input(width, height, font, placeholder="", initial_text="", max_length=None, color="#404040"):
    """Create a solid-background Input field."""
    surface = pygame.Surface((max(1, int(width)), max(1, int(height))))
    surface.fill(color)
    return Input(surface, font, placeholder=placeholder, initial_text=initial_text, max_length=max_length)


def wrap_lines(text, font, max_width):
    """Split text into lines that fit within max_width pixels."""
    if not text:
        return []
    lines = []
    for paragraph in str(text).splitlines():
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
    return lines


def draw_wrapped_text(surface, text, font, color, topleft, max_width, line_gap=2):
    """Render wrapped text starting at topleft and return bottom y coordinate."""
    x, y = topleft
    line_height = font.get_linesize() + line_gap
    for line in wrap_lines(text, font, max_width):
        rendered = font.render(line, True, color)
        surface.blit(rendered, (x, y))
        y += line_height
    return y


def compute_world_bounds(vertices, base_size=1000):
    """Return square world bounds (min_x, min_y, size) containing all vertices."""
    if not vertices:
        return 0, 0, base_size

    xs = [v.x for v in vertices]
    ys = [v.y for v in vertices]
    min_x = min(0.0, min(xs))
    min_y = min(0.0, min(ys))
    max_x = max(float(base_size), max(xs) + 60.0)
    max_y = max(float(base_size), max(ys) + 60.0)
    span = max(max_x - min_x, max_y - min_y, float(base_size))
    return min_x, min_y, span


def create_map_world(map_rect, vertices=(), base_size=1000):
    """Build world_surface and Visor fitted to vertices."""
    #Gets a pygame rectangle, the list of vertices, and the base size of the world
    min_x, min_y, world_span = compute_world_bounds(vertices, base_size=base_size)

    background_image = pygame.image.load(str(MEDIA_DIR / "images" / "mapa.jpeg"))

    #Resizes the image to fit the rectangle
    scale_factor = min(
        base_size / background_image.get_width(),
        base_size / background_image.get_height(),
    )
    scaled_size = (
        max(1, round(background_image.get_width() * scale_factor)),
        max(1, round(background_image.get_height() * scale_factor)),
    )
    background_image = pygame.transform.smoothscale(background_image, scaled_size)

    world_surface = pygame.Surface((base_size, base_size))
    world_surface.fill("#1daeff")
    background_rect = background_image.get_rect(center=(base_size / 2, base_size / 2))
    world_surface.blit(background_image, background_rect) #draws the backround in the rectangle asigned to it

    visor = Visor( #Creates a pygame visor, that allows us to modify the camera, zoom and move it
        VisorMode.RegionLetterbox,
        map_rect,
        region=(min_x, min_y, world_span, world_span),
        limits=(min_x, min_y, min_x + world_span, min_y + world_span),
    )
    return world_surface, visor, world_span


def handle_visor_navigation(event, visor, world_span):
    """Handle standard zoom (+/-) and pan (arrow keys) events on a Visor."""
    if event.type != pygame.KEYDOWN:
        return
    if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
        scale_factor = min(
            2.0,
            world_span / visor.region.width,
            world_span / visor.region.height,
        )
        if scale_factor > 1:
            visor.scale_by_at(scale_factor)
    elif event.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
        if visor.region.width > 50 and visor.region.height > 50:
            visor.scale_by_at(0.5)
    elif event.key == pygame.K_LEFT:
        visor.move_to((visor.region.centerx - 35, visor.region.centery))
    elif event.key == pygame.K_RIGHT:
        visor.move_to((visor.region.centerx + 35, visor.region.centery))
    elif event.key == pygame.K_UP:
        visor.move_to((visor.region.centerx, visor.region.centery - 35))
    elif event.key == pygame.K_DOWN:
        visor.move_to((visor.region.centerx, visor.region.centery + 35))
