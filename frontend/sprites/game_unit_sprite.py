from functools import lru_cache
from pathlib import Path

import pygame

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
IMAGE_DIR = MEDIA_DIR / "images"
UNIT_IMAGE_FILES = {
    "convoy": "units/convoy.png",
    "infantry": "units/infantry.png",
    "sniper": "units/sniper.png",
    "artillery": "units/artillery.png",
    "helicopter": "heli1.png",
    "helicopter_1": "heli1.png",
    "helicopter_2": "heli2.png",
    "helicopter_3": "heli3.png",
}


@lru_cache(maxsize=16)
def _load_image(image_path):
    image = pygame.image.load(image_path)
    if pygame.display.get_surface() is not None:
        image = image.convert_alpha()
    return image


def _get_image(image_key):
    image_name = UNIT_IMAGE_FILES.get(image_key)
    if image_name is None:
        return None

    image_path = IMAGE_DIR / image_name
    if not image_path.is_file():
        return None
    return _load_image(str(image_path))


class GameUnitSprite(pygame.sprite.Sprite):
    def __init__(self, image_key):
        super().__init__()
        self.image_key = image_key
        self.source_image = _get_image(image_key)
        self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
        self.rect = self.image.get_rect()
        self._render_state = None

    def update(
        self,
        center,
        size,
        color,
        shape,
        border_color,
        border_width,
        image_key=None,
    ):
        if image_key is not None and image_key != self.image_key:
            self.image_key = image_key
            self.source_image = _get_image(image_key)
            self._render_state = None

        size = max(1, round(size))
        border_width = max(1, round(border_width))
        render_state = (
            self.image_key,
            size,
            color,
            shape,
            border_color,
            border_width,
        )
        if render_state != self._render_state:
            self._render(
                size,
                color,
                shape,
                border_color,
                border_width,
            )
            self._render_state = render_state

        self.rect = self.image.get_rect(center=center)

    def _render(self, size, color, shape, border_color, border_width):
        if shape not in ("circle", "rect", "diamond"):
            raise ValueError("shape")

        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        inset = min(border_width, size)
        body_rect = pygame.Rect(0, 0, size, size).inflate(-inset, -inset)
        points = (
            (center[0], border_width // 2),
            (size - border_width // 2 - 1, center[1]),
            (center[0], size - border_width // 2 - 1),
            (border_width // 2, center[1]),
        )

        if self.source_image is not None:
            image_size = max(1, size - border_width * 2)
            scale = min(
                image_size / self.source_image.get_width(),
                image_size / self.source_image.get_height(),
            )
            scaled_size = (
                max(1, round(self.source_image.get_width() * scale)),
                max(1, round(self.source_image.get_height() * scale)),
            )
            image = pygame.transform.smoothscale(self.source_image, scaled_size)
            self.image.blit(image, image.get_rect(center=center))
        elif shape == "circle":
            pygame.draw.circle(
                self.image,
                color,
                center,
                max(1, size // 2 - border_width // 2),
            )
        elif shape == "rect":
            pygame.draw.rect(
                self.image,
                color,
                body_rect,
                border_radius=max(1, size // 6),
            )
        else:
            pygame.draw.polygon(self.image, color, points)

        if shape == "circle":
            pygame.draw.circle(
                self.image,
                border_color,
                center,
                max(1, size // 2 - border_width // 2),
                width=border_width,
            )
        elif shape == "rect":
            pygame.draw.rect(
                self.image,
                border_color,
                body_rect,
                width=border_width,
                border_radius=max(1, size // 6),
            )
        else:
            pygame.draw.polygon(
                self.image,
                border_color,
                points,
                width=border_width,
            )


class GameUnitSpriteGroup(pygame.sprite.Group):
    def __init__(self):
        super().__init__()
        self._sprites_by_id = {}
        self._active_ids = set()

    def begin_frame(self):
        self._active_ids.clear()

    def get_sprite(self, sprite_id, image_key):
        self._active_ids.add(sprite_id)
        sprite = self._sprites_by_id.get(sprite_id)
        if sprite is None:
            sprite = GameUnitSprite(image_key)
            self._sprites_by_id[sprite_id] = sprite
            self.add(sprite)
        return sprite

    def end_frame(self):
        for sprite_id in list(self._sprites_by_id):
            if sprite_id not in self._active_ids:
                self.remove(self._sprites_by_id.pop(sprite_id))

    def draw_on(self, surface, visor):
        if surface.get_size() != visor.screen:
            raise ValueError("surface")

        previous_clip = surface.get_clip()
        active_area = visor.get_active_screen_area()
        surface.set_clip(previous_clip.clip(active_area))
        try:
            self.draw(surface)
        finally:
            surface.set_clip(previous_clip)
