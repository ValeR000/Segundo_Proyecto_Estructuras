import math
from pathlib import Path

import pygame

from components.button import Button
from components.input import Input

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


class GraphConfigPanel:
    def __init__(self, screen):
        screen_width = screen.get_width()
        screen_height = screen.get_height()
        panel_width = screen_width // 2
        self.menu_area = pygame.Rect(
            panel_width,
            0,
            screen_width - panel_width,
            screen_height,
        )
        self.button_spacing = max(12, int(screen_height * 0.025))

        mode_specs = [
            ("Poner vertice(z)", "place_vertex"),
            ("Crear arista(x)", "place_edge"),
        ]
        available_height = (
            self.menu_area.height
            - self.button_spacing * 2
            - self.button_spacing * (len(mode_specs) - 1)
        )
        button_height = min(
            max(1, screen_height // 6),
            max(1, available_height // len(mode_specs)),
        )
        button_width = int(self.menu_area.width * 0.8)
        button_surface = pygame.Surface((button_width, button_height))
        button_surface.fill("#808080")
        button_font_size = max(
            10,
            min(screen_height // 24, button_height // 4),
        )
        self.button_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            button_font_size,
        )
        self.mode_buttons = []
        for label, mode in mode_specs:
            button = Button(
                button_surface.copy(),
                label,
                self.button_font,
                mode,
            )
            self.mode_buttons.append(button)
        self.exit_mode_buttons = {}
        for mode, label in (
            ("place_vertex", "Salir de crear vertice (Z)"),
            ("place_edge", "Salir de crear arista (X)"),
        ):
            exit_button_surface = pygame.Surface(
                (button_width, button_height)
            )
            exit_button_surface.fill("#808080")
            self.exit_mode_buttons[mode] = Button(
                exit_button_surface,
                label,
                self.button_font,
                "exit_creation",
            )

        mode_group_height = (
            button_height * len(self.mode_buttons)
            + self.button_spacing * (len(self.mode_buttons) - 1)
        )
        first_button_y = (screen_height - mode_group_height) // 2
        for index, button in enumerate(self.mode_buttons):
            button_y = (
                first_button_y
                + button_height // 2
                + index * (button_height + self.button_spacing)
            )
            button.set_center((self.menu_area.centerx, button_y))
        exit_button_center_y = (
            screen_height
            - self.button_spacing
            - self.button_font.get_linesize()
            - button_height // 2
        )
        for button in self.exit_mode_buttons.values():
            button.set_center((self.menu_area.centerx, exit_button_center_y))

        selector_height = max(1, min(72, screen_height // 14))
        selector_width = (
            self.menu_area.width - self.button_spacing * 3
        ) // 2
        selector_surface = pygame.Surface((selector_width, selector_height))
        self.graph_buttons = []
        for label, graph_name in (("Editar GE", "GE"), ("Editar GM", "GM")):
            button = Button(
                selector_surface.copy(),
                label,
                self.button_font,
                graph_name,
            )
            self.graph_buttons.append(button)

        self.graph_buttons[0].set_center(
            (
                self.menu_area.left
                + self.button_spacing
                + selector_width // 2,
                self.button_spacing + selector_height // 2,
            )
        )
        self.graph_buttons[1].set_center(
            (
                self.menu_area.right
                - self.button_spacing
                - selector_width // 2,
                self.button_spacing + selector_height // 2,
            )
        )

        type_button_height = max(1, min(72, screen_height // 14))
        type_button_width = (
            self.menu_area.width - self.button_spacing * 3
        ) // 2
        type_button_surface = pygame.Surface(
            (type_button_width, type_button_height)
        )
        self.ge_type_buttons = self._create_type_buttons(
            type_button_surface,
            (
                ("Base", "base"),
                ("Candidato", "tower_candidate"),
                ("Transito", "transit"),
                ("Helipuerto", "helipad"),
            ),
        )
        self.gm_type_buttons = self._create_type_buttons(
            type_button_surface,
            (
                ("Normal", "none"),
                ("Entrada", "entrance"),
                ("Salida", "exit"),
            ),
        )

        self.info_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            max(16, min(36, screen_height // 35)),
        )
        info_top = selector_height + self.button_spacing * 2
        type_first_center_y = (
            info_top
            + self.info_font.get_linesize() * 3
            + self.button_spacing
            + type_button_height // 2
        )
        for type_buttons in (self.ge_type_buttons, self.gm_type_buttons):
            for index, button in enumerate(type_buttons):
                column = index % 2
                row = index // 2
                center_x = (
                    self.menu_area.left
                    + self.button_spacing
                    + type_button_width // 2
                    + column * (type_button_width + self.button_spacing)
                )
                button.set_center(
                    (
                        center_x,
                        type_first_center_y
                        + row * (type_button_height + self.button_spacing),
                    )
                )

        input_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            max(16, min(32, screen_height // 40)),
        )
        input_width = int(self.menu_area.width * 0.38)
        input_height = max(1, min(64, screen_height // 16))
        input_surface = pygame.Surface((input_width, input_height))
        input_surface.fill("#404040")
        self.radius_input = Input(
            input_surface.copy(),
            input_font,
            "50",
            "50",
            max_length=12,
        )
        self.height_input = Input(
            input_surface.copy(),
            input_font,
            "10",
            "10",
            max_length=12,
        )
        input_center_y = (
            type_first_center_y
            + type_button_height
            + self.button_spacing
            + type_button_height // 2
            + self.button_spacing * 2
            + input_height // 2
        )
        self.radius_input.set_center(
            (
                self.menu_area.centerx - input_width // 2 - self.button_spacing,
                input_center_y,
            )
        )
        self.height_input.set_center(
            (
                self.menu_area.centerx + input_width // 2 + self.button_spacing,
                input_center_y,
            )
        )

        edge_first_center_y = (
            info_top
            + self.info_font.get_linesize() * 3
            + self.button_spacing
            + input_height // 2
        )
        self.walk_time_input = Input(
            input_surface.copy(),
            input_font,
            "Walk time",
            "",
            max_length=12,
        )
        self.moto_time_input = Input(
            input_surface.copy(),
            input_font,
            "Moto time",
            "",
            max_length=12,
        )
        self.length_input = Input(
            input_surface.copy(),
            input_font,
            "Length",
            "",
            max_length=12,
        )
        self.speed_input = Input(
            input_surface.copy(),
            input_font,
            "Speed",
            "",
            max_length=12,
        )
        self.resistance_input = Input(
            input_surface.copy(),
            input_font,
            "Max resistance",
            "",
            max_length=12,
        )
        self.walk_time_input.set_center(
            (
                self.menu_area.centerx - input_width // 2 - self.button_spacing,
                edge_first_center_y,
            )
        )
        self.moto_time_input.set_center(
            (
                self.menu_area.centerx + input_width // 2 + self.button_spacing,
                edge_first_center_y,
            )
        )
        self.length_input.set_center(self.walk_time_input.rect.center)
        self.speed_input.set_center(self.moto_time_input.rect.center)
        edge_button_width = int(self.menu_area.width * 0.8)
        bridge_button_surface = pygame.Surface(
            (edge_button_width, type_button_height)
        )
        bridge_button_surface.fill("#808080")
        self.bridge_button = Button(
            bridge_button_surface,
            "Cambiar puente",
            self.button_font,
            "toggle_bridge",
        )
        bridge_center_y = (
            edge_first_center_y
            + input_height // 2
            + self.button_spacing
            + type_button_height // 2
        )
        self.bridge_button.set_center(
            (self.menu_area.centerx, bridge_center_y)
        )
        self.resistance_input.set_center(
            (
                self.menu_area.centerx,
                bridge_center_y
                + type_button_height // 2
                + self.button_spacing
                + input_height // 2,
            )
        )
        self.remove_edge_button = Button(
            bridge_button_surface.copy(),
            "Eliminar arista",
            self.button_font,
            "remove_edge",
        )
        remove_edge_center_y = (
            self.resistance_input.rect.bottom
            + self.button_spacing
            + type_button_height // 2
        )
        self.remove_edge_button.set_center(
            (self.menu_area.centerx, remove_edge_center_y)
        )
        self.remove_vertex_button = Button(
            bridge_button_surface.copy(),
            "Eliminar vertice",
            self.button_font,
            "remove_vertex",
        )
        self.remove_vertex_button.set_center(
            (
                self.menu_area.centerx,
                input_center_y
                + input_height // 2
                + self.button_spacing
                + type_button_height // 2,
            )
        )
        self.info_top = info_top
        self.edge_is_bridge = False

    @property
    def input_active(self):
        for field in self._all_inputs():
            if field.active:
                return True
        return False

    def _all_inputs(self):
        return (
            self.radius_input,
            self.height_input,
            self.walk_time_input,
            self.moto_time_input,
            self.length_input,
            self.speed_input,
            self.resistance_input,
        )

    def _create_type_buttons(self, surface, specs):
        buttons = []
        for label, vertex_type in specs:
            button = Button(
                surface.copy(),
                label,
                self.button_font,
                vertex_type,
            )
            buttons.append(button)
        return buttons

    def set_selected_vertex(self, vertex):
        self._stop_input()
        if vertex is not None and vertex.vertex_type == "tower_candidate":
            self.set_tower_values(vertex.watch_radius, vertex.height)

    def set_selected_edge(self, edge, active_graph):
        self._stop_input()
        if edge is None:
            return

        if active_graph == "GE":
            self.edge_is_bridge = edge.is_bridge
            self.walk_time_input.text_input = (
                "" if edge.walk_time is None else str(edge.walk_time)
            )
            self.moto_time_input.text_input = (
                "" if edge.moto_time is None else str(edge.moto_time)
            )
            self.resistance_input.text_input = (
                ""
                if edge.max_resistance is None
                else str(edge.max_resistance)
            )
        else:
            self.length_input.text_input = str(edge.length)
            self.speed_input.text_input = str(edge.speed)

    def set_edge_bridge(self, is_bridge):
        self.edge_is_bridge = is_bridge

    def _stop_input(self):
        for field in self._all_inputs():
            field.active = False
        pygame.key.stop_text_input()

    def set_tower_values(self, watch_radius, height):
        self.radius_input.text_input = str(watch_radius)
        self.height_input.text_input = str(height)

    def handle_event(self, event, active_graph, selected_vertex, selected_edge, current_mode):
        if selected_edge is not None:
            edge_inputs = (
                (
                    self.walk_time_input,
                    self.moto_time_input,
                    self.resistance_input,
                )
                if active_graph == "GE"
                else (self.length_input, self.speed_input)
            )
            for field in edge_inputs:
                field.handle_event(event)
        elif (
            selected_vertex is not None
            and active_graph == "GE"
            and selected_vertex.vertex_type == "tower_candidate"
        ):
            self.radius_input.handle_event(event)
            self.height_input.handle_event(event)

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None

        for button in self.graph_buttons:
            if button.checkForInput(event.pos):
                return ("graph", button.return_state)

        exit_button = self.exit_mode_buttons.get(current_mode)
        if exit_button is not None and exit_button.checkForInput(event.pos):
            return ("exit_creation", None)

        if selected_edge is not None:
            if active_graph == "GE" and self.bridge_button.checkForInput(event.pos):
                return ("bridge", not self.edge_is_bridge)
            if self.remove_edge_button.checkForInput(event.pos):
                return ("remove_edge", None)

            edge_inputs = (
                (
                    self.walk_time_input,
                    self.moto_time_input,
                    self.resistance_input,
                )
                if active_graph == "GE"
                else (self.length_input, self.speed_input)
            )
            for field in edge_inputs:
                if field.checkForInput(event.pos):
                    return ("handled", None)
        elif selected_vertex is not None:
            if self.remove_vertex_button.checkForInput(event.pos):
                return ("remove_vertex", None)

            type_buttons = (
                self.ge_type_buttons if active_graph == "GE"
                else self.gm_type_buttons
            )
            for button in type_buttons:
                if button.checkForInput(event.pos):
                    return ("type", button.return_state)

            if self.radius_input.checkForInput(event.pos):
                return ("handled", None)
            if self.height_input.checkForInput(event.pos):
                return ("handled", None)
        else:
            for button in self.mode_buttons:
                if button.checkForInput(event.pos):
                    return ("mode", button.return_state)

        return None

    def read_tower_values(self):
        try:
            watch_radius = float(self.radius_input.text_input)
            height = float(self.height_input.text_input)
        except ValueError:
            return None, "El radio y la altura deben ser numeros."

        if not math.isfinite(watch_radius) or watch_radius <= 0:
            return None, "El radio debe ser mayor que 0."
        if not math.isfinite(height) or height < 0:
            return None, "La altura debe ser 0 o mayor."

        return (watch_radius, height), ""

    def read_edge_values(self, active_graph, is_bridge):
        if active_graph == "GE":
            walk_time, error = self._read_optional_positive(
                self.walk_time_input.text_input,
                "El tiempo a pie debe ser mayor que 0.",
            )
            if error:
                return None, error
            moto_time, error = self._read_optional_positive(
                self.moto_time_input.text_input,
                "El tiempo en moto debe ser mayor que 0.",
            )
            if error:
                return None, error
            if walk_time is None and moto_time is None:
                return None, "Define al menos un tiempo de viaje."

            resistance = None
            if is_bridge:
                try:
                    resistance = int(self.resistance_input.text_input)
                except ValueError:
                    return None, "La resistencia debe ser un entero positivo."
                if resistance <= 0:
                    return None, "La resistencia debe ser un entero positivo."

            return {
                "walk_time": walk_time,
                "moto_time": moto_time,
                "max_resistance": resistance,
            }, ""

        try:
            length = float(self.length_input.text_input)
            speed = float(self.speed_input.text_input)
        except ValueError:
            return None, "La longitud y velocidad deben ser numeros."
        if not math.isfinite(length) or length <= 0:
            return None, "La longitud debe ser mayor que 0."
        if not math.isfinite(speed) or speed <= 0:
            return None, "La velocidad debe ser mayor que 0."
        return {"length": length, "speed": speed}, ""

    def _read_optional_positive(self, value, error_message):
        if not value.strip():
            return None, ""
        try:
            number = float(value)
        except ValueError:
            return None, error_message
        if not math.isfinite(number) or number <= 0:
            return None, error_message
        return number, ""

    def draw(
        self,
        screen,
        active_graph,
        selected_vertex,
        selected_edge,
        current_mode,
        status_message,
        mouse_position,
    ):
        for button in self.graph_buttons:
            if button.return_state == active_graph:
                button.image.fill("#1D1D1D")
            else:
                button.image.fill("#808080")
            button.update(screen, mouse_position)
        exit_button = self.exit_mode_buttons.get(current_mode)
        if exit_button is not None:
            exit_button.update(screen, mouse_position)

        if selected_edge is not None:
            self._draw_edge_info(
                screen,
                active_graph,
                selected_edge,
            )
            self._draw_edge_inputs(screen, active_graph, mouse_position)
            self.remove_edge_button.update(screen, mouse_position)
            self._draw_status(screen, status_message)
            return

        if selected_vertex is None:
            for button in self.mode_buttons:
                if button.return_state == current_mode:
                    button.image.fill("#1D1D1D")
                else:
                    button.image.fill("#808080")
                button.update(screen, mouse_position)
            if current_mode == "place_edge":
                instruction = self.info_font.render(
                    "Haz clic en el primer vertice y luego en el segundo.",
                    True,
                    "#FFFFFF",
                )
                screen.blit(
                    instruction,
                    (
                        self.menu_area.left + self.button_spacing,
                        self.info_top,
                    ),
                )
            self._draw_status(screen, status_message)
            return

        info_lines = [
            "ID: " + str(selected_vertex.id),
            "Posicion: ("
            + str(round(selected_vertex.x, 1))
            + ", "
            + str(round(selected_vertex.y, 1))
            + ")",
            "Tipo: " + str(selected_vertex.vertex_type or "normal"),
        ]
        for index, info_line in enumerate(info_lines):
            rendered_info = self.info_font.render(
                info_line,
                True,
                "#FFFFFF",
            )
            screen.blit(
                rendered_info,
                (
                    self.menu_area.left + self.button_spacing,
                    self.info_top + index * self.info_font.get_linesize(),
                ),
            )

        type_buttons = (
            self.ge_type_buttons if active_graph == "GE"
            else self.gm_type_buttons
        )
        for button in type_buttons:
            target_type = button.return_state
            if target_type == "none":
                target_type = None
            if target_type == selected_vertex.vertex_type:
                button.image.fill("#1D1D1D")
            else:
                button.image.fill("#808080")
            button.update(screen, mouse_position)

        if active_graph == "GE":
            if selected_vertex.vertex_type == "tower_candidate":
                self._draw_tower_inputs(screen, mouse_position)

        self.remove_vertex_button.update(screen, mouse_position)
        self._draw_status(screen, status_message)

    def _draw_edge_info(self, screen, active_graph, edge):
        if active_graph == "GE":
            bridge_state = "Si" if self.edge_is_bridge else "No"
            status = "habilitada" if edge.enabled else "rota"
            final_info = "Puente: " + bridge_state
        else:
            status = "habilitada" if edge.enabled else "deshabilitada"
            final_info = "Grafo: GM"

        info_lines = [
            "Arista " + str(edge.id) + ": " + str(edge.a) + " - " + str(edge.b),
            "Estado: " + status,
            final_info,
        ]
        for index, info_line in enumerate(info_lines):
            rendered_info = self.info_font.render(
                info_line,
                True,
                "#FFFFFF",
            )
            screen.blit(
                rendered_info,
                (
                    self.menu_area.left + self.button_spacing,
                    self.info_top + index * self.info_font.get_linesize(),
                ),
            )

    def _draw_edge_inputs(self, screen, active_graph, mouse_position):
        if active_graph == "GE":
            fields = (
                (self.walk_time_input, "Tiempo a pie"),
                (self.moto_time_input, "Tiempo en moto"),
            )
            if self.edge_is_bridge:
                self.bridge_button.image.fill("#1D1D1D")
            else:
                self.bridge_button.image.fill("#808080")
            self.bridge_button.update(screen, mouse_position)

            if self.edge_is_bridge:
                resistance_label = self.info_font.render(
                    "Resistencia maxima",
                    True,
                    "#FFFFFF",
                )
                screen.blit(
                    resistance_label,
                    (
                        self.resistance_input.rect.left,
                        self.resistance_input.rect.top
                        - self.info_font.get_linesize(),
                    ),
                )
                self.resistance_input.update(screen, mouse_position)
                fields += ((self.resistance_input, "Resistencia maxima"),)
        else:
            fields = (
                (self.length_input, "Longitud"),
                (self.speed_input, "Velocidad"),
            )

        for field, label in fields:
            rendered_label = self.info_font.render(label, True, "#FFFFFF")
            screen.blit(
                rendered_label,
                (
                    field.rect.left,
                    field.rect.top - self.info_font.get_linesize(),
                ),
            )
            field.update(screen, mouse_position)

    def _draw_status(self, screen, status_message):
        if status_message:
            status_text = self.info_font.render(
                status_message,
                True,
                "#FF8080",
            )
            screen.blit(
                status_text,
                (
                    self.menu_area.left + self.button_spacing,
                    screen.get_height()
                    - status_text.get_height()
                    - self.button_spacing,
                ),
            )

    def _draw_tower_inputs(self, screen, mouse_position):
        radius_label = self.info_font.render(
            "Radio de vigilancia",
            True,
            "#FFFFFF",
        )
        height_label = self.info_font.render(
            "Altura",
            True,
            "#FFFFFF",
        )
        screen.blit(
            radius_label,
            (
                self.radius_input.rect.left,
                self.radius_input.rect.top - self.info_font.get_linesize(),
            ),
        )
        screen.blit(
            height_label,
            (
                self.height_input.rect.left,
                self.height_input.rect.top - self.info_font.get_linesize(),
            ),
        )
        self.radius_input.update(screen, mouse_position)
        self.height_input.update(screen, mouse_position)
