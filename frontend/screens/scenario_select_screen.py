import json
from pathlib import Path

import pygame

from backend.errors import ProjectError
from backend.simulation.simulation import Simulation
from sprites import reset_font_cache
from utils.file_dialogs import ask_open_json_path
from utils.scenario_io import (
    SCENARIOS_DIR,
    format_project_error,
    list_scenario_files,
    load_scenario_json,
)
from utils.ui_helpers import draw_wrapped_text, load_font, make_button, make_input

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def load_simulation_from_path(path, simulation=None):
    """Load JSON file at path into a Simulation instance.

    Returns (simulation, None) on success or (None, error_message) on failure.
    """
    if not path or not str(path).strip():
        return None, "Selecciona o escribe la ruta de un archivo JSON."

    target_path = Path(str(path).strip())
    if not target_path.is_absolute() and not target_path.exists():
        candidate = SCENARIOS_DIR / target_path
        if candidate.exists():
            target_path = candidate

    try:
        data = load_scenario_json(target_path)
    except FileNotFoundError:
        return None, f"Archivo no encontrado: {target_path}"
    except json.JSONDecodeError as exc:
        return (
            None,
            f"JSON mal escrito (linea {exc.lineno}, col {exc.colno}): {exc.msg}",
        )
    except OSError as exc:
        return None, f"No se pudo leer el archivo: {exc}"
    except ProjectError as exc:
        return None, format_project_error(exc, context="load")

    target_sim = simulation if simulation is not None else Simulation()
    try:
        target_sim.load_scenario(data)
    except ProjectError as exc:
        return None, format_project_error(exc, context="load")

    return target_sim, None


def inspect_scenario_summary(path):
    """Read a JSON scenario safely and return summary lines or an error note."""
    try:
        data = load_scenario_json(path)
    except Exception as exc:
        return [f"No se pudo previsualizar: {exc}"]

    if not isinstance(data, dict):
        return ["Formato invalido: el JSON debe ser un objeto."]

    ge = data.get("elevated_graph", {})
    gm = data.get("maze_graph", {})
    convoy = data.get("convoy", {})
    soldiers = data.get("soldiers", {})
    helis = data.get("helicopters", {})
    params = data.get("parameters", {})

    return [
        f"Archivo: {Path(path).name}",
        f"GE: {len(ge.get('vertices', []))} vertices, {len(ge.get('edges', []))} aristas",
        f"GM: {len(gm.get('vertices', []))} vertices, {len(gm.get('edges', []))} corredores",
        (
            f"Convoy: {convoy.get('tank', 0)} tanques, "
            f"{convoy.get('truck', 0)} camiones, {convoy.get('robot', 0)} robots"
        ),
        (
            f"Soldados iniciales: {soldiers.get('infantry', 0)} inf, "
            f"{soldiers.get('sniper', 0)} franc, {soldiers.get('artillery', 0)} art"
        ),
        (
            f"Helicopteros: {helis.get('count', 0)} "
            f"(costo {helis.get('cost', 0)}, usos {helis.get('max_uses', 0)})"
        ),
        (
            f"Presupuesto: ${params.get('initial_budget', 0)} | "
            f"Max torres: {params.get('max_towers', 0)}"
        ),
    ]


class ScenarioSelectorUI:
    """State and rendering controller for selecting and loading a JSON scenario."""

    def __init__(self, screen, scenarios_dir=None):
        self.screen = screen
        self.scenarios_dir = Path(scenarios_dir) if scenarios_dir else SCENARIOS_DIR
        self.width, self.height = screen.get_size()
        self.left_area = pygame.Rect(0, 0, self.width // 2, self.height)
        self.right_area = pygame.Rect(
            self.width // 2,
            0,
            self.width - self.width // 2,
            self.height,
        )

        self.title_font = load_font(max(28, min(52, self.height // 18)))
        self.body_font = load_font(max(20, min(32, self.height // 30)))
        self.small_font = load_font(max(18, min(26, self.height // 36)))

        padding = max(20, self.height // 35)
        self.padding = padding
        btn_w = int(self.left_area.width * 0.42)
        btn_h = max(44, min(60, self.height // 15))

        self.browse_button = make_button(
            "Examinar archivo...",
            "browse",
            btn_w,
            btn_h,
            self.body_font,
            "#464069",
        )
        self.refresh_button = make_button(
            "Actualizar lista",
            "refresh",
            btn_w,
            btn_h,
            self.body_font,
            "#5A5A5A",
        )
        self.browse_button.set_center(
            (self.left_area.left + padding + btn_w // 2, self.height - padding - btn_h // 2)
        )
        self.refresh_button.set_center(
            (self.left_area.right - padding - btn_w // 2, self.height - padding - btn_h // 2)
        )

        input_w = self.right_area.width - padding * 2
        input_h = max(42, min(56, self.height // 16))
        self.path_input = make_input(
            input_w,
            input_h,
            self.body_font,
            placeholder="Ruta al archivo .json",
        )
        self.path_input.set_center(
            (self.right_area.centerx, int(self.height * 0.52))
        )

        action_w = int(self.right_area.width * 0.72)
        action_h = max(50, min(72, self.height // 13))
        self.load_button = make_button(
            "Cargar escenario y preparar",
            "load",
            action_w,
            action_h,
            self.body_font,
            "#00897B",
        )
        self.back_button = make_button(
            "Volver al menu (ESC)",
            "menu",
            action_w,
            action_h,
            self.body_font,
            "#505050",
        )
        self.load_button.set_center((self.right_area.centerx, int(self.height * 0.68)))
        self.back_button.set_center((self.right_area.centerx, int(self.height * 0.80)))

        self.files = []
        self.file_buttons = []
        self.scroll_offset = 0
        self.selected_path = None
        self.summary_lines = ["Selecciona un archivo JSON de scenarios/ o examina uno en tu equipo."]
        self.error_message = ""
        self.refresh_files()

    def refresh_files(self):
        self.files = list_scenario_files(self.scenarios_dir)
        self._rebuild_file_buttons()
        if self.files and self.selected_path is None:
            self.select_path(self.files[0])

    def _rebuild_file_buttons(self):
        self.file_buttons = []
        list_top = self.padding + self.title_font.get_linesize() + 18
        list_bottom = self.browse_button.rect.top - 16
        row_h = max(42, min(54, self.height // 16))
        row_gap = 8
        visible_slots = max(1, (list_bottom - list_top) // (row_h + row_gap))
        max_offset = max(0, len(self.files) - visible_slots)
        self.scroll_offset = max(0, min(self.scroll_offset, max_offset))

        btn_w = self.left_area.width - self.padding * 2
        for idx in range(visible_slots):
            file_idx = self.scroll_offset + idx
            if file_idx >= len(self.files):
                break
            path = self.files[file_idx]
            button = make_button(
                path.name,
                str(path),
                btn_w,
                row_h,
                self.body_font,
                "#2E3B55",
            )
            button.set_center(
                (
                    self.left_area.centerx,
                    list_top + row_h // 2 + idx * (row_h + row_gap),
                )
            )
            self.file_buttons.append(button)

    def select_path(self, path):
        self.selected_path = Path(path)
        self.path_input.text_input = str(self.selected_path)
        self.summary_lines = inspect_scenario_summary(self.selected_path)
        self.error_message = ""

    def handle_event(self, event):
        self.path_input.handle_event(event)

        if event.type == pygame.MOUSEWHEEL and self.left_area.collidepoint(pygame.mouse.get_pos()):
            self.scroll_offset -= event.y
            self._rebuild_file_buttons()
            return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and not self.path_input.active:
                return ("menu", None)
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.path_input.active:
                return self._attempt_load()

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None

        for button in self.file_buttons:
            if button.checkForInput(event.pos):
                self.select_path(button.return_state)
                return None

        if self.browse_button.checkForInput(event.pos):
            chosen = ask_open_json_path(self.scenarios_dir)
            if chosen:
                self.select_path(chosen)
            return None

        if self.refresh_button.checkForInput(event.pos):
            self.refresh_files()
            return None

        if self.load_button.checkForInput(event.pos):
            return self._attempt_load()

        if self.back_button.checkForInput(event.pos):
            return ("menu", None)

        return None

    def _attempt_load(self):
        sim, error = load_simulation_from_path(self.path_input.text_input)
        if error:
            self.error_message = error
            return None
        return ("defense_prep", sim)

    def draw(self, mouse_position):
        self.screen.fill("#242033")
        pygame.draw.rect(self.screen, "#1A1828", self.left_area)
        pygame.draw.line(
            self.screen,
            "#464069",
            (self.left_area.right, 0),
            (self.left_area.right, self.height),
            3,
        )

        left_title = self.title_font.render("Escenarios JSON", True, "#FFFFFF")
        self.screen.blit(left_title, (self.padding, self.padding))

        if not self.files:
            empty_msg = self.body_font.render(
                "No hay archivos .json en scenarios/",
                True,
                "#C0C0C0",
            )
            self.screen.blit(empty_msg, (self.padding, self.padding + 64))
        else:
            for button in self.file_buttons:
                is_selected = (
                    self.selected_path is not None
                    and str(self.selected_path) == button.return_state
                )
                button.image.fill("#1D88B8" if is_selected else "#2E3B55")
                button.update(self.screen, mouse_position)

        self.browse_button.update(self.screen, mouse_position)
        self.refresh_button.update(self.screen, mouse_position)

        right_title = self.title_font.render("Resumen de partida", True, "#FFFFFF")
        self.screen.blit(right_title, (self.right_area.left + self.padding, self.padding))

        y = self.padding + right_title.get_height() + 18
        max_w = self.right_area.width - self.padding * 2
        for line in self.summary_lines:
            y = draw_wrapped_text(
                self.screen,
                line,
                self.small_font,
                "#E0E0E0",
                (self.right_area.left + self.padding, y),
                max_w,
            )
            y += 4

        input_label = self.small_font.render("Archivo seleccionado:", True, "#FFFFFF")
        self.screen.blit(
            input_label,
            (self.path_input.rect.left, self.path_input.rect.top - input_label.get_height() - 4),
        )
        self.path_input.update(self.screen, mouse_position)
        self.load_button.update(self.screen, mouse_position)
        self.back_button.update(self.screen, mouse_position)

        if self.error_message:
            draw_wrapped_text(
                self.screen,
                self.error_message,
                self.small_font,
                "#FF8080",
                (self.right_area.left + self.padding, self.back_button.rect.bottom + 14),
                max_w,
            )


def renderScenarioSelectScreen(scenarios_dir=None):
    pygame.init()
    reset_font_cache()

    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    clock = pygame.time.Clock()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    ui = ScenarioSelectorUI(screen, scenarios_dir=scenarios_dir)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit", None

            result = ui.handle_event(event)
            if result is not None:
                pygame.quit()
                return result

        ui.draw(pygame.mouse.get_pos())
        pygame.display.update()
        clock.tick(60)
