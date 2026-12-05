from functools import lru_cache
from pathlib import Path

import pygame

from backend.graphs.graph import Graph
from backend.graphs.vertex import Vertex

VERTEX_BORDER_WIDTH = 8
CIRCLE_RADIUS = 20
BASE_SPRITE_SCALE = 2.5
LABEL_GAP = 2
FONT_SIZE = 25
MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
VERTEX_LETTERS = {
    "base": "B",
    "tower_candidate": "T",
    "transit": "N",
    "helipad": "H",
    "entrance": "E",
    "exit": "X",
}
VERTEX_IMAGE_PATHS = {
    "base": "base.png",
    "tower_candidate": None,
    "transit": None,
    "helipad": "helipad.png",
    "entrance": None,
    "exit": None,
}


@lru_cache(maxsize=8)
def _get_font(size):
    return pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), size)


def reset_font_cache():
    _get_font.cache_clear()


def _scale_size(size, scale_factor):
    """Adapts an image size to the current zoom of the viewport"""
    return max(1, round(size * scale_factor))


class VertexSprite(pygame.sprite.Sprite):
    """This class gets assigned to every single vertex, and it contains all its render info so it can be drawn every time the screen updates"""
    def __init__(self, vertex: Vertex, color):
        super().__init__()
        self.vertex = vertex
        self.color = color
        self.image: pygame.Surface = pygame.Surface((1, 1), pygame.SRCALPHA)
        self.custom_image = None
        self.custom_image_path = None
        self._load_type_image()
        self.rect = self.image.get_rect()
        self.center = (0, 0)
        self.radius = 0
        self.hovered = False
        self._render_state = None

    def update(self, visor, mouse_position=None):
        """Updates the vertex sprite in the screen only if anything has changed from the previous drawn frame"""
        if mouse_position is None:
            mouse_position = pygame.mouse.get_pos()

        #Scale the image according to the zoom
        self._load_type_image()
        scale_factor = visor.get_scaling_factor()
        size_factor = (
            BASE_SPRITE_SCALE if self.vertex.vertex_type == "base" else 1
        )
        self.radius = _scale_size(
            CIRCLE_RADIUS * size_factor,
            scale_factor,
        )
        scaled_width = _scale_size(VERTEX_BORDER_WIDTH, scale_factor)
        scaled_font_size = _scale_size(FONT_SIZE, scale_factor)
        scaled_label_gap = _scale_size(LABEL_GAP, scale_factor)
        self.center = visor.world_to_screen((self.vertex.x, self.vertex.y))
        self.hovered = self.contains_point(mouse_position)

        #Checks if anything has changed from the previous render, if so, updates the image
        render_state = (
            self.vertex.id,
            self.vertex.vertex_type,
            self.color,
            self.custom_image_path,
            self.radius,
            scaled_width,
            scaled_font_size,
            scaled_label_gap,
            self.hovered,
        )

        if render_state != self._render_state:
            self._render(scaled_width, scaled_font_size, scaled_label_gap)
            self._render_state = render_state

        self.rect = self.image.get_rect()
        self.rect.midtop = (
            self.center[0],
            self.center[1] - self.image.get_height() + self.radius,
        )

    def contains_point(self, position):
        """Checks if the vertex contains said point on its sprite"""
        dx = position[0] - self.center[0]
        dy = position[1] - self.center[1]
        return dx * dx + dy * dy <= self.radius * self.radius

    def _load_type_image(self):
        """Checks if the image to render has changed, if so, changes the image path and then forces it to re render by setting the render state to None"""
        image_name = VERTEX_IMAGE_PATHS.get(str(self.vertex.vertex_type)) #Gets the image according to the vertex type
        image_path = (
            None
            if image_name is None
            else str(MEDIA_DIR / "images" / image_name)
        )
        if image_path == self.custom_image_path:
            return #If the vertex type has not been edited, the image does not change either
        if image_path is None: #If the vertex type has no assigned image, the image path is removed
            self.custom_image = None
            self.custom_image_path = None
        else: #Loads the image if there is an image path
            image = pygame.image.load(str(image_path))
            if pygame.display.get_surface() is not None:
                image = image.convert_alpha() #This thing turns the image into something easier for pygame to process
            self.custom_image = image
            self.custom_image_path = image_path
        self._render_state = None #Makes it so that the next frame the vertex has to be redrawn from scratch

    def _render(self, scaled_width, font_size, label_gap):
        """Renders the vertex"""
        label_font = _get_font(font_size)
        vertex_label = label_font.render(str(self.vertex.id), True, "#FFFFFF")
        letter = VERTEX_LETTERS.get(str(self.vertex.vertex_type), "")
        center_letter = label_font.render(
            letter,
            True,
            "#FFFFFF",
        )

        diameter = self.radius * 2
        image_width = diameter
        if vertex_label.get_width() > image_width:
            image_width = vertex_label.get_width() #Changes the image width so that it fits inside the vertex screen radius
        if center_letter.get_width() > image_width:
            image_width = center_letter.get_width() 
        image_height = vertex_label.get_height() + label_gap + diameter
        self.image = pygame.Surface((image_width, image_height), pygame.SRCALPHA,) #SRCALPHA allows the pixels to have a degree of transparency
 
        circle_center = (
            image_width // 2,
            vertex_label.get_height() + label_gap + self.radius,
        )

        if self.custom_image is None:
            color = "#00FF00" if self.hovered else self.color
            pygame.draw.circle(
                self.image,
                color,
                circle_center,
                self.radius,
                width=scaled_width,
            )

            if letter: #Some vertex types have letters asigned to them, so this line renders it
                self.image.blit(
                    center_letter,
                    center_letter.get_rect(center=circle_center),
                )
        else:
            custom_image = self._scale_image(self.custom_image, diameter)
            self.image.blit(custom_image, custom_image.get_rect(center=circle_center))
            if self.hovered:
                pygame.draw.circle(
                    self.image,
                    "#00FF00",
                    circle_center,
                    self.radius,
                    width=scaled_width,
                )

        vertex_label_rect = vertex_label.get_rect(midbottom=(circle_center[0], circle_center[1] - self.radius - label_gap))
        self.image.blit(vertex_label, vertex_label_rect)

    def _scale_image(self, image, size):
        """Scales the image"""
        scale_factor = min(
            size / image.get_width(),
            size / image.get_height(),
        )
        scaled_size = (
            max(1, round(image.get_width() * scale_factor)),
            max(1, round(image.get_height() * scale_factor)),
        )
        return pygame.transform.smoothscale(image, scaled_size)


class VertexSpriteGroup(pygame.sprite.Group):
    """Allows to put all the vertice's sprites into one group so that we only have to update the sprite group instead of every single sprite one by one"""
    def __init__(self, graph: Graph, color="#464069"):
        super().__init__()
        self.graph = graph
        self.color = color
        self._sprites_by_id = {}
        self.sync_graph()

    def sync_graph(self):
        """Checks that the backend's vertices are the same that the ones being rendered, and if not, updates the frontend's graph"""

        for vertex_id in list(self._sprites_by_id):
            #Removes sprites not in backend
            if vertex_id not in self.graph.vertices:
                self.remove(self._sprites_by_id.pop(vertex_id))

        for vertex in self.graph.vertices.values():
            sprite = self._sprites_by_id.get(vertex.id)
            if sprite is None:
                #Adds sprites not in Frontend
                sprite = VertexSprite(vertex, self.color)
                self._sprites_by_id[vertex.id] = sprite
                self.add(sprite)
            else:
                sprite.vertex = vertex

    def update_from_visor(self, visor, mouse_position=None):
        """Checks if any vertex is being hovered to update its sprite"""
        self.sync_graph()
        for sprite in self.sprites():
            sprite.update(visor, mouse_position)

    def draw_on(self, surface, visor):
        """Creates a new render of the map, intersects the active area with the surface that's destined for the rendering, and then
        renders whatever's inside of it. At last, cuts whatever's out of it"""
        if surface.get_size() != visor.screen: #Avoids drawing if the visor's and screen's sizes don't match, so that it doesn't draw outside
            #of the box
            raise ValueError("surface")

        previous_clip = surface.get_clip() #Gets the previous surface clip (that avoids rendering things outside of the surface)
        active_area = visor.get_active_screen_area() #Current visible area
        surface.set_clip(previous_clip.clip(active_area)) #Intersects the previous clip with the current active area
        try:
            #then draws the surface
            return self.draw(surface)
        finally:
            surface.set_clip(previous_clip) #Cuts the image again

    def get_vertex_at_position(self, visor, mouse_position):
        if not visor.screen_pos_in_active_area(mouse_position):
            return None

        for sprite in self.sprites():
            if sprite.contains_point(mouse_position):
                return sprite.vertex

        return None
