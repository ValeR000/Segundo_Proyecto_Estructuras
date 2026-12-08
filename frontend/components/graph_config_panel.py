import math
from pathlib import Path

import pygame

from components.button import Button
from components.input import Input
from utils.ui_helpers import draw_wrapped_text, make_button, make_input, wrap_lines

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"

VERTEX_TYPE_TOOLTIPS = {
    "base": (
        "Base\n"
        "- Hay exactamente una por escenario y no se puede quitar.\n"
        "- Ahi aparecen los soldados comprados y los soldados iniciales del JSON.\n"
        "- Los helicopteros empiezan ahi y vuelven ahi al terminar cada vuelo.\n"
        "- De ahi salen los soldados que reconstruyen puentes, y ahi regresan.\n"
        "- Prim arranca desde la base, y la distancia D_T(B,p) se mide desde ella.\n"
        "- Puede ser destino de traslados a pie y en moto.\n"
        "- Tiene sprite propio en el front."
    ),
    "tower_candidate": (
        "Candidato a torre\n"
        "- Es un lugar donde podria ir una torre.\n"
        "- Tiene radio de vigilancia RV (watch_radius) y altura z (height).\n"
        "- Solo se vuelve torre si lo elige la seleccion S(p) y esta dentro de la "
        "componente de la base, alcanzable a pie.\n"
        "- Ya convertido en torre:\n"
        "  - admite hasta 3 soldados, contando presentes y reservados;\n"
        "  - desde ahi atacan los soldados, con alcance Ref = Rbase * (1 + beta * z);\n"
        "  - es destino de traslados y vuelos, y punto de recogida del helicoptero.\n"
        "- Si no fue elegido, es solo un punto de paso."
    ),
    "transit": (
        "Transito\n"
        "- Es un punto de paso: solo sirve para conectar caminos.\n"
        "- No puede tener torre ni ser destino de ordenes.\n"
        "- Los soldados lo atraviesan, y uno sin ruta puede quedar detenido ahi."
    ),
    "helipad": (
        "Helipuerto\n"
        "- Aqui inician y terminan todos los recorridos del helicoptero."
    ),
    "entrance": (
        "Entrada\n"
        "- Hay exactamente una.\n"
        "- Ahi empieza el convoy y desde ahi se calcula la ruta inicial con Dijkstra.\n"
        "- Se puede quitar y volver a agregar antes de iniciar."
    ),
    "exit": (
        "Salida\n"
        "- Hay exactamente una.\n"
        "- Si una maquina viva llega ahi, es derrota.\n"
        "- Al cargar y al iniciar se verifica que exista un camino entrada -> salida."
    ),
    "none": (
        "Interseccion normal\n"
        "- Es una interseccion normal del laberinto.\n"
        "- Ahi el convoy decide su siguiente corredor; la navegacion reactiva "
        "todavia esta pendiente."
    ),
}


class GraphConfigPanel:
    def __init__(self, screen, simulation_mode=False):
        self.simulation_mode = simulation_mode
        screen_width = screen.get_width()
        screen_height = screen.get_height()
        panel_width = screen_width // 2
        self.screen_height = screen_height
        self.menu_area = pygame.Rect(
            panel_width,
            0,
            screen_width - panel_width,
            screen_height,
        )
        self.button_spacing = max(8, int(screen_height * 0.014))

        button_font_size = max(16, min(32, screen_height // 28))
        self.button_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            button_font_size,
        )
        self.info_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            max(16, min(28, screen_height // 34)),
        )
        self.small_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            max(14, min(24, screen_height // 40)),
        )

        # Top graph selector: GE / GM
        selector_height = max(36, min(54, screen_height // 15))
        selector_width = (self.menu_area.width - self.button_spacing * 3) // 2
        self.graph_buttons = [
            make_button("Editar GE", "GE", selector_width, selector_height, self.button_font),
            make_button("Editar GM", "GM", selector_width, selector_height, self.button_font),
        ]
        top_y = self.button_spacing + selector_height // 2
        self.graph_buttons[0].set_center(
            (self.menu_area.left + self.button_spacing + selector_width // 2, top_y)
        )
        self.graph_buttons[1].set_center(
            (self.menu_area.right - self.button_spacing - selector_width // 2, top_y)
        )

        self.info_top = selector_height + self.button_spacing * 2

        # Mode buttons (place vertex / place edge) placed in upper-middle section
        mode_h = max(38, min(56, screen_height // 14))
        mode_w = (self.menu_area.width - self.button_spacing * 3) // 2
        mode_y = self.info_top + mode_h // 2 + 4
        self.mode_buttons = [
            make_button("Poner vertice (Z)", "place_vertex", mode_w, mode_h, self.button_font),
            make_button("Crear arista (X)", "place_edge", mode_w, mode_h, self.button_font),
        ]
        self.mode_buttons[0].set_center(
            (self.menu_area.left + self.button_spacing + mode_w // 2, mode_y)
        )
        self.mode_buttons[1].set_center(
            (self.menu_area.right - self.button_spacing - mode_w // 2, mode_y)
        )

        exit_w = int(self.menu_area.width * 0.7)
        exit_y = mode_y + mode_h + self.button_spacing
        self.exit_mode_buttons = {
            "place_vertex": make_button(
                "Salir de crear vertice (Z)", "exit_creation", exit_w, mode_h, self.button_font
            ),
            "place_edge": make_button(
                "Salir de crear arista (X)", "exit_creation", exit_w, mode_h, self.button_font
            ),
        }
        for button in self.exit_mode_buttons.values():
            button.set_center((self.menu_area.centerx, exit_y))

        # Vertex type buttons
        type_h = max(36, min(54, screen_height // 15))
        type_w = (self.menu_area.width - self.button_spacing * 3) // 2
        type_surface = pygame.Surface((type_w, type_h))
        self.ge_type_buttons = self._create_type_buttons(
            type_surface,
            (
                ("Base", "base"),
                ("Candidato", "tower_candidate"),
                ("Transito", "transit"),
                ("Helipuerto", "helipad"),
            ),
        )
        self.gm_type_buttons = self._create_type_buttons(
            type_surface,
            (
                ("Normal", "none"),
                ("Entrada", "entrance"),
                ("Salida", "exit"),
            ),
        )

        type_first_center_y = (
            self.info_top
            + self.info_font.get_linesize() * 3
            + self.button_spacing
            + type_h // 2
        )
        for type_buttons in (self.ge_type_buttons, self.gm_type_buttons):
            for index, button in enumerate(type_buttons):
                column = index % 2
                row = index // 2
                center_x = (
                    self.menu_area.left
                    + self.button_spacing
                    + type_w // 2
                    + column * (type_w + self.button_spacing)
                )
                button.set_center(
                    (center_x, type_first_center_y + row * (type_h + self.button_spacing))
                )

        # Tower candidate inputs
        input_font = pygame.font.Font(
            str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
            max(16, min(28, screen_height // 36)),
        )
        input_w = int(self.menu_area.width * 0.38)
        input_h = max(34, min(50, screen_height // 17))
        self.radius_input = make_input(input_w, input_h, input_font, "50", "50", max_length=12)
        self.height_input = make_input(input_w, input_h, input_font, "10", "10", max_length=12)
        input_center_y = (
            type_first_center_y
            + type_h
            + self.button_spacing
            + type_h // 2
            + self.button_spacing * 2
            + input_h // 2
        )
        self.radius_input.set_center(
            (self.menu_area.centerx - input_w // 2 - self.button_spacing, input_center_y)
        )
        self.height_input.set_center(
            (self.menu_area.centerx + input_w // 2 + self.button_spacing, input_center_y)
        )

        # Edge inputs
        edge_first_center_y = (
            self.info_top
            + self.info_font.get_linesize() * 3
            + self.button_spacing
            + input_h // 2
        )
        self.walk_time_input = make_input(input_w, input_h, input_font, "Walk time", "", max_length=12)
        self.moto_time_input = make_input(input_w, input_h, input_font, "Moto time", "", max_length=12)
        self.length_input = make_input(input_w, input_h, input_font, "Length", "", max_length=12)
        self.speed_input = make_input(input_w, input_h, input_font, "Speed", "", max_length=12)
        self.resistance_input = make_input(input_w, input_h, input_font, "Max resistance", "", max_length=12)

        self.walk_time_input.set_center(
            (self.menu_area.centerx - input_w // 2 - self.button_spacing, edge_first_center_y)
        )
        self.moto_time_input.set_center(
            (self.menu_area.centerx + input_w // 2 + self.button_spacing, edge_first_center_y)
        )
        self.length_input.set_center(self.walk_time_input.rect.center)
        self.speed_input.set_center(self.moto_time_input.rect.center)

        edge_btn_w = int(self.menu_area.width * 0.8)
        self.bridge_button = make_button("Cambiar puente", "toggle_bridge", edge_btn_w, type_h, self.button_font)
        bridge_center_y = edge_first_center_y + input_h // 2 + self.button_spacing + type_h // 2
        self.bridge_button.set_center((self.menu_area.centerx, bridge_center_y))
        self.resistance_input.set_center(
            (
                self.menu_area.centerx,
                bridge_center_y + type_h // 2 + self.button_spacing + input_h // 2,
            )
        )
        self.apply_edge_button = make_button(
            "Aplicar cambios arista", "apply_edge", edge_btn_w, type_h, self.button_font, "#00897B"
        )
        self.apply_edge_button.set_center(
            (
                self.menu_area.centerx,
                self.resistance_input.rect.bottom + self.button_spacing + type_h // 2,
            )
        )
        self.remove_edge_button = make_button(
            "Eliminar arista", "remove_edge", edge_btn_w, type_h, self.button_font, "#B71C1C"
        )
        self.remove_edge_button.set_center(
            (
                self.menu_area.centerx,
                self.apply_edge_button.rect.bottom + self.button_spacing + type_h // 2,
            )
        )

        self.apply_vertex_button = make_button(
            "Aplicar cambios torre", "apply_vertex", edge_btn_w, type_h, self.button_font, "#00897B"
        )
        self.apply_vertex_button.set_center(
            (
                self.menu_area.centerx,
                input_center_y + input_h // 2 + self.button_spacing + type_h // 2,
            )
        )
        self.remove_vertex_button = make_button(
            "Eliminar vertice", "remove_vertex", edge_btn_w, type_h, self.button_font, "#B71C1C"
        )
        self.remove_vertex_button.set_center(
            (
                self.menu_area.centerx,
                self.apply_vertex_button.rect.bottom + self.button_spacing + type_h // 2,
            )
        )

        # JSON Save/Load controls (usable in editor and prep mode)
        full_w = self.menu_area.width - self.button_spacing * 2
        half_w = (self.menu_area.width - self.button_spacing * 3) // 2
        third_w = (self.menu_area.width - self.button_spacing * 4) // 3
        ctrl_h = max(38, min(50, screen_height // 16))

        self.filename_input = make_input(
            full_w,
            input_h,
            input_font,
            placeholder="Nombre archivo (ej: mi_mapa)",
            initial_text="mi_escenario",
            max_length=40,
        )

        if simulation_mode:
            # Defense Prep layout in lower half
            self.plan_button = make_button(
                "Planificar defensa", "plan_defense", half_w, ctrl_h, self.button_font, "#1976D2"
            )
            self.save_json_button = make_button(
                "Guardar JSON", "save_json", half_w, ctrl_h, self.button_font, "#464069"
            )
            plan_y = int(screen_height * 0.56)
            self.plan_button.set_center(
                (self.menu_area.left + self.button_spacing + half_w // 2, plan_y)
            )
            self.save_json_button.set_center(
                (self.menu_area.right - self.button_spacing - half_w // 2, plan_y)
            )

            self.filename_input.set_center((self.menu_area.centerx, plan_y - ctrl_h - 6))
            self.save_as_button = None
            self.load_json_button = None

            rebuild_y = plan_y + ctrl_h + 16
            self.rebuild_input = make_input(
                int(self.menu_area.width * 0.25),
                input_h,
                input_font,
                placeholder="N",
                initial_text="",
                max_length=4,
            )
            self.rebuild_input.set_center((self.menu_area.centerx + 40, rebuild_y))
            self.set_rebuild_button = make_button(
                "Fijar", "set_rebuild", int(self.menu_area.width * 0.24), input_h, self.button_font, "#5A5A5A"
            )
            self.set_rebuild_button.set_center((self.menu_area.right - self.button_spacing - int(self.menu_area.width * 0.12), rebuild_y))

            start_y = rebuild_y + input_h // 2 + self.button_spacing + ctrl_h // 2 + 4
            self.start_match_button = make_button(
                "Iniciar batalla", "start_match", half_w, ctrl_h + 6, self.button_font, "#00897B"
            )
            self.back_button = make_button(
                "Volver (ESC)", "back_menu", half_w, ctrl_h + 6, self.button_font, "#505050"
            )
            self.start_match_button.set_center(
                (self.menu_area.left + self.button_spacing + half_w // 2, start_y)
            )
            self.back_button.set_center(
                (self.menu_area.right - self.button_spacing - half_w // 2, start_y)
            )
        else:
            # Standalone Editor layout in lower half
            save_input_y = int(screen_height * 0.56)
            self.filename_input.set_center((self.menu_area.centerx, save_input_y))

            row_y = save_input_y + input_h // 2 + self.button_spacing + ctrl_h // 2
            self.save_json_button = make_button(
                "Guardar JSON", "save_json", third_w, ctrl_h, self.button_font, "#00897B"
            )
            self.save_as_button = make_button(
                "Guardar como", "save_as", third_w, ctrl_h, self.button_font, "#464069"
            )
            self.load_json_button = make_button(
                "Cargar JSON", "load_json", third_w, ctrl_h, self.button_font, "#1976D2"
            )
            self.save_json_button.set_center(
                (self.menu_area.left + self.button_spacing + third_w // 2, row_y)
            )
            self.save_as_button.set_center((self.menu_area.centerx, row_y))
            self.load_json_button.set_center(
                (self.menu_area.right - self.button_spacing - third_w // 2, row_y)
            )

            self.back_button = make_button(
                "Volver al menu (ESC)", "back_menu", int(self.menu_area.width * 0.7), ctrl_h, self.button_font, "#505050"
            )
            self.back_button.set_center(
                (self.menu_area.centerx, row_y + ctrl_h + self.button_spacing)
            )
            self.plan_button = None
            self.rebuild_input = None
            self.set_rebuild_button = None
            self.start_match_button = None

        # Confirmation prompt buttons (T006)
        confirm_w = half_w
        confirm_y = screen_height - self.button_spacing * 3 - ctrl_h
        self.confirm_yes_button = make_button(
            "Confirmar edicion", "confirm_yes", confirm_w, ctrl_h, self.button_font, "#C62828"
        )
        self.confirm_no_button = make_button(
            "Cancelar", "confirm_no", confirm_w, ctrl_h, self.button_font, "#5A5A5A"
        )
        self.confirm_yes_button.set_center(
            (self.menu_area.left + self.button_spacing + confirm_w // 2, confirm_y)
        )
        self.confirm_no_button.set_center(
            (self.menu_area.right - self.button_spacing - confirm_w // 2, confirm_y)
        )

        self.edge_is_bridge = False

    @property
    def input_active(self):
        return any(field.active for field in self._all_inputs() if field is not None)

    def _all_inputs(self):
        return (
            self.radius_input,
            self.height_input,
            self.walk_time_input,
            self.moto_time_input,
            self.length_input,
            self.speed_input,
            self.resistance_input,
            self.filename_input,
            self.rebuild_input,
        )

    def _create_type_buttons(self, surface, specs):
        buttons = []
        for label, vertex_type in specs:
            button = Button(surface.copy(), label, self.button_font, vertex_type)
            button.text_offset = (0, 0)
            button.text_lines = button._wrap_text(label, int(surface.get_width() * 0.9))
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
            self.walk_time_input.text_input = "" if edge.walk_time is None else str(edge.walk_time)
            self.moto_time_input.text_input = "" if edge.moto_time is None else str(edge.moto_time)
            self.resistance_input.text_input = (
                "" if edge.max_resistance is None else str(edge.max_resistance)
            )
        else:
            self.length_input.text_input = str(edge.length)
            self.speed_input.text_input = str(edge.speed)

    def set_edge_bridge(self, is_bridge):
        self.edge_is_bridge = is_bridge

    def _stop_input(self):
        for field in self._all_inputs():
            if field is not None:
                field.active = False
        pygame.key.stop_text_input()

    def set_tower_values(self, watch_radius, height):
        self.radius_input.text_input = str(watch_radius)
        self.height_input.text_input = str(height)

    def handle_event(
        self,
        event,
        active_graph,
        selected_vertex,
        selected_edge,
        current_mode,
        pending_confirmation=None,
    ):
        if pending_confirmation is not None:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.confirm_yes_button.checkForInput(event.pos):
                    return ("confirm_yes", None)
                if self.confirm_no_button.checkForInput(event.pos):
                    return ("confirm_no", None)
            return None

        if selected_edge is not None:
            edge_inputs = (
                (self.walk_time_input, self.moto_time_input, self.resistance_input)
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
        else:
            self.filename_input.handle_event(event)
            if self.rebuild_input is not None:
                self.rebuild_input.handle_event(event)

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
            if self.simulation_mode and self.apply_edge_button.checkForInput(event.pos):
                return ("apply_edge", None)
            if self.remove_edge_button.checkForInput(event.pos):
                return ("remove_edge", None)
            edge_inputs = (
                (self.walk_time_input, self.moto_time_input, self.resistance_input)
                if active_graph == "GE"
                else (self.length_input, self.speed_input)
            )
            for field in edge_inputs:
                if field.checkForInput(event.pos):
                    return ("handled", None)
            return None

        if selected_vertex is not None:
            if (
                self.simulation_mode
                and active_graph == "GE"
                and selected_vertex.vertex_type == "tower_candidate"
                and self.apply_vertex_button.checkForInput(event.pos)
            ):
                return ("apply_vertex", None)
            if self.remove_vertex_button.checkForInput(event.pos):
                return ("remove_vertex", None)
            type_buttons = self.ge_type_buttons if active_graph == "GE" else self.gm_type_buttons
            for button in type_buttons:
                if button.checkForInput(event.pos):
                    return ("type", button.return_state)
            if self.radius_input.checkForInput(event.pos) or self.height_input.checkForInput(event.pos):
                return ("handled", None)
            return None

        for button in self.mode_buttons:
            if button.checkForInput(event.pos):
                return ("mode", button.return_state)

        if self.filename_input.checkForInput(event.pos):
            return ("handled", None)
        if self.save_json_button.checkForInput(event.pos):
            return ("save_json", None)
        if self.save_as_button is not None and self.save_as_button.checkForInput(event.pos):
            return ("save_as", None)
        if self.load_json_button is not None and self.load_json_button.checkForInput(event.pos):
            return ("load_json", None)
        if self.plan_button is not None and self.plan_button.checkForInput(event.pos):
            return ("plan_defense", None)
        if self.rebuild_input is not None and self.rebuild_input.checkForInput(event.pos):
            return ("handled", None)
        if self.set_rebuild_button is not None and self.set_rebuild_button.checkForInput(event.pos):
            return ("set_rebuild", None)
        if self.start_match_button is not None and self.start_match_button.checkForInput(event.pos):
            return ("start_match", None)
        if self.back_button.checkForInput(event.pos):
            return ("back_menu", None)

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
        status_is_error=True,
        simulation=None,
        pending_confirmation=None,
    ):
        for button in self.graph_buttons:
            button.image.fill("#1D1D1D" if button.return_state == active_graph else "#808080")
            button.update(screen, mouse_position)

        exit_button = self.exit_mode_buttons.get(current_mode)
        if exit_button is not None:
            exit_button.update(screen, mouse_position)

        if selected_edge is not None:
            self._draw_edge_info(screen, active_graph, selected_edge)
            self._draw_edge_inputs(screen, active_graph, mouse_position)
            if self.simulation_mode:
                self.apply_edge_button.update(screen, mouse_position)
            self.remove_edge_button.update(screen, mouse_position)
        elif selected_vertex is not None:
            self._draw_vertex_panel(
                screen, active_graph, selected_vertex, mouse_position
            )
        else:
            self._draw_idle_panel(screen, current_mode, mouse_position, simulation)

        if pending_confirmation is not None:
            self._draw_confirmation(screen, pending_confirmation, mouse_position)

        self._draw_status(screen, status_message, status_is_error)

    def _draw_vertex_panel(self, screen, active_graph, selected_vertex, mouse_position):
        info_lines = [
            f"ID: {selected_vertex.id}",
            f"Posicion: ({round(selected_vertex.x, 1)}, {round(selected_vertex.y, 1)})",
            f"Tipo: {selected_vertex.vertex_type or 'normal'}",
        ]
        for index, info_line in enumerate(info_lines):
            rendered_info = self.info_font.render(info_line, True, "#FFFFFF")
            screen.blit(
                rendered_info,
                (
                    self.menu_area.left + self.button_spacing,
                    self.info_top + index * self.info_font.get_linesize(),
                ),
            )

        type_buttons = self.ge_type_buttons if active_graph == "GE" else self.gm_type_buttons
        for button in type_buttons:
            target_type = None if button.return_state == "none" else button.return_state
            button.image.fill("#1D1D1D" if target_type == selected_vertex.vertex_type else "#808080")
            button.update(screen, mouse_position)

        if active_graph == "GE" and selected_vertex.vertex_type == "tower_candidate":
            self._draw_tower_inputs(screen, mouse_position)
            if self.simulation_mode:
                self.apply_vertex_button.update(screen, mouse_position)

        self.remove_vertex_button.update(screen, mouse_position)
        self._draw_type_tooltip(screen, type_buttons, mouse_position)

    def _draw_type_tooltip(self, screen, type_buttons, mouse_position):
        tooltip = None
        hovered_button = None
        for button in type_buttons:
            if button.rect.collidepoint(mouse_position):
                tooltip = VERTEX_TYPE_TOOLTIPS.get(button.return_state)
                hovered_button = button
                break

        if tooltip is None or hovered_button is None:
            return

        padding = self.button_spacing
        box_width = min(
            max(1, self.menu_area.left - padding * 2),
            int(screen.get_width() * 0.42),
        )
        box_width = max(1, box_width)
        text_width = max(1, box_width - padding * 2)
        lines = wrap_lines(tooltip, self.small_font, text_width)
        line_height = self.small_font.get_linesize() + 2
        box_height = min(
            len(lines) * line_height + padding * 2,
            screen.get_height() - padding * 2,
        )
        box = pygame.Rect(
            padding,
            hovered_button.rect.centery - box_height // 2,
            box_width,
            box_height,
        )
        box.clamp_ip(screen.get_rect().inflate(-padding * 2, -padding * 2))

        previous_clip = screen.get_clip()
        screen.set_clip(previous_clip.clip(box))
        try:
            pygame.draw.rect(screen, "#1D1D1D", box)
            pygame.draw.rect(screen, "#FFFFFF", box, 2)
            draw_wrapped_text(
                screen,
                tooltip,
                self.small_font,
                "#FFFFFF",
                (box.left + padding, box.top + padding),
                text_width,
            )
        finally:
            screen.set_clip(previous_clip)

    def _draw_idle_panel(self, screen, current_mode, mouse_position, simulation):
        for button in self.mode_buttons:
            button.image.fill("#1D1D1D" if button.return_state == current_mode else "#808080")
            button.update(screen, mouse_position)

        if current_mode == "place_edge":
            draw_wrapped_text(
                screen,
                "Haz clic en el primer vertice y luego en el segundo.",
                self.small_font,
                "#FFF176",
                (self.menu_area.left + self.button_spacing, self.exit_mode_buttons["place_edge"].rect.bottom + 8),
                self.menu_area.width - self.button_spacing * 2,
            )

        if self.simulation_mode and simulation is not None:
            info_y = self.exit_mode_buttons["place_vertex"].rect.bottom + 14
            proposal = simulation.get_proposal()
            max_w = self.menu_area.width - self.button_spacing * 2
            if proposal is None:
                info_y = draw_wrapped_text(
                    screen,
                    "Propuesta: aun no calculada (se calcula al planificar o iniciar).",
                    self.small_font,
                    "#E0E0E0",
                    (self.menu_area.left + self.button_spacing, info_y),
                    max_w,
                )
            else:
                towers_txt = ", ".join(str(t) for t in proposal["towers"]) or "ninguna"
                info_y = draw_wrapped_text(
                    screen,
                    f"Torres ({len(proposal['towers'])}): {towers_txt} | Cobertura GM: {proposal['total_coverage']}",
                    self.small_font,
                    "#80CBC4",
                    (self.menu_area.left + self.button_spacing, info_y),
                    max_w,
                )
            if simulation.proposal_outdated:
                draw_wrapped_text(
                    screen,
                    "AVISO: Editaste el grafo; al iniciar la propuesta se recalcula.",
                    self.small_font,
                    "#FFD54F",
                    (self.menu_area.left + self.button_spacing, info_y + 2),
                    max_w,
                )

            file_lbl = self.small_font.render("Archivo JSON:", True, "#E0E0E0")
            screen.blit(
                file_lbl,
                (self.filename_input.rect.left, self.filename_input.rect.top - file_lbl.get_height() - 2),
            )
            self.filename_input.update(screen, mouse_position)
            self.plan_button.update(screen, mouse_position)
            self.save_json_button.update(screen, mouse_position)

            rebuild_val = simulation.rebuild_soldiers
            rebuild_txt = f"Sold. reconstruccion ({rebuild_val if rebuild_val is not None else 'sin definir'}):"
            rebuild_lbl = self.small_font.render(rebuild_txt, True, "#FFFFFF")
            screen.blit(
                rebuild_lbl,
                (self.menu_area.left + self.button_spacing, self.rebuild_input.rect.centery - rebuild_lbl.get_height() // 2),
            )
            self.rebuild_input.update(screen, mouse_position)
            self.set_rebuild_button.update(screen, mouse_position)
            self.start_match_button.update(screen, mouse_position)
            self.back_button.update(screen, mouse_position)
        else:
            file_lbl = self.info_font.render("Guardar / Cargar escenario JSON (scenarios/):", True, "#FFFFFF")
            screen.blit(
                file_lbl,
                (self.filename_input.rect.left, self.filename_input.rect.top - file_lbl.get_height() - 4),
            )
            self.filename_input.update(screen, mouse_position)
            self.save_json_button.update(screen, mouse_position)
            self.save_as_button.update(screen, mouse_position)
            self.load_json_button.update(screen, mouse_position)
            self.back_button.update(screen, mouse_position)

    def _draw_confirmation(self, screen, pending, mouse_position):
        box = pygame.Rect(
            self.menu_area.left + self.button_spacing,
            self.confirm_yes_button.rect.top - 95,
            self.menu_area.width - self.button_spacing * 2,
            self.confirm_yes_button.rect.bottom - (self.confirm_yes_button.rect.top - 95) + 12,
        )
        pygame.draw.rect(screen, "#3B1E1E", box)
        pygame.draw.rect(screen, "#FF8A65", box, 2)
        preview = pending["preview"]
        msg = (
            f"Confirmar edicion: ordenes canceladas={preview['cancelled_orders']}, "
            f"vuelven a base={preview['back_to_base']}"
        )
        draw_wrapped_text(
            screen,
            msg,
            self.small_font,
            "#FFFFFF",
            (box.left + 8, box.top + 8),
            box.width - 16,
        )
        self.confirm_yes_button.update(screen, mouse_position)
        self.confirm_no_button.update(screen, mouse_position)

    def _draw_edge_info(self, screen, active_graph, edge):
        if active_graph == "GE":
            bridge_state = "Si" if self.edge_is_bridge else "No"
            status = "habilitada" if edge.enabled else "rota"
            final_info = "Puente: " + bridge_state
        else:
            status = "habilitada" if edge.enabled else "deshabilitada"
            final_info = "Grafo: GM"

        info_lines = [
            f"Arista {edge.id}: {edge.a} - {edge.b}",
            f"Estado: {status}",
            final_info,
        ]
        for index, info_line in enumerate(info_lines):
            rendered_info = self.info_font.render(info_line, True, "#FFFFFF")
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
            self.bridge_button.image.fill("#1D1D1D" if self.edge_is_bridge else "#808080")
            self.bridge_button.update(screen, mouse_position)
            if self.edge_is_bridge:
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
                (field.rect.left, field.rect.top - self.info_font.get_linesize()),
            )
            field.update(screen, mouse_position)

    def _draw_status(self, screen, status_message, is_error=True):
        if not status_message:
            return
        color = "#FF8080" if is_error else "#80FFB0"
        draw_wrapped_text(
            screen,
            status_message,
            self.small_font,
            color,
            (
                self.menu_area.left + self.button_spacing,
                self.screen_height - self.small_font.get_linesize() * 2 - self.button_spacing,
            ),
            self.menu_area.width - self.button_spacing * 2,
        )

    def _draw_tower_inputs(self, screen, mouse_position):
        for field, label in (
            (self.radius_input, "Radio de vigilancia"),
            (self.height_input, "Altura"),
        ):
            rendered = self.info_font.render(label, True, "#FFFFFF")
            screen.blit(
                rendered,
                (field.rect.left, field.rect.top - self.info_font.get_linesize()),
            )
            field.update(screen, mouse_position)
