from pathlib import Path

import pygame

from backend.errors import ProjectError
from backend.loader.loader import _check_counts, _check_helicopters, _check_parameters
from backend.model.stats import MACHINE_STATS, SOLDIER_STATS
from sprites import reset_font_cache
from utils.scenario_io import format_project_error, get_default_scenario_settings
from utils.ui_helpers import (
    draw_wrapped_text,
    load_font,
    make_button,
    make_input,
    wrap_lines,
)

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"

FIELD_SPECS = [
    ("convoy", "tank", "Tanques", int),
    ("convoy", "truck", "Camiones", int),
    ("convoy", "robot", "Robots", int),
    ("soldiers", "infantry", "Infanteria inicial", int),
    ("soldiers", "sniper", "Francotiradores", int),
    ("soldiers", "artillery", "Artilleria inicial", int),
    ("helicopters", "count", "Helicopteros", int),
    ("helicopters", "speed", "Vel. helicoptero", float),
    ("helicopters", "cost", "Costo vuelo", float),
    ("helicopters", "max_uses", "Usos helicoptero", int),
    ("parameters", "max_towers", "Max torres", int),
    ("parameters", "d0", "d0 (?)", float),
    ("parameters", "alpha", "alpha (?)", float),
    ("parameters", "beta", "beta (?)", float),
    ("parameters", "initial_budget", "Presupuesto inicial", float),
    ("parameters", "rebuild_base_time", "Tiempo reconstruccion", float),
]

PARAMETER_HELP = {
    "d0": (
        "Escala la penalizacion por distancia al elegir torres. "
        "Un d0 mayor reduce ese castigo."
    ),
    "alpha": (
        "Peso del peligro al elegir la ruta. Mayor alpha prioriza rutas menos "
        "peligrosas."
    ),
    "beta": (
        "Aumenta el alcance de ataque segun la altura de la torre: alcance "
        "efectivo = alcance base * (1 + beta * altura)."
    ),
}


def _parse_number(raw_value, parser, label):
    text = raw_value.strip()
    if not text:
        raise ValueError(f"El campo '{label}' no puede estar vacio.")
    if parser is int:
        return int(text)
    val = float(text)
    if val.is_integer():
        return int(val)
    return val


def renderGameSettingsScreen(scenario_settings=None):
    pygame.init()
    reset_font_cache()
    
    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "settings.mp3"))
    pygame.mixer.music.play(-1)


    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    clock = pygame.time.Clock()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    width, height = screen.get_size()

    settings = get_default_scenario_settings()
    if scenario_settings:
        for block in ("convoy", "soldiers", "helicopters", "parameters"):
            if block in scenario_settings:
                settings[block].update(scenario_settings[block])

    title_font = load_font(max(28, min(50, height // 18)))
    label_font = load_font(max(18, min(28, height // 34)))
    button_font = load_font(max(20, min(32, height // 30)))
    help_font = load_font(max(12, min(18, height // 50)))

    padding = max(20, height // 36)
    cols = 4
    rows = 4
    col_w = (width - padding * 2) // cols
    row_h = max(62, (height - 200) // rows)
    input_w = int(col_w * 0.85)
    input_h = max(34, min(46, height // 20))

    fields = []
    for index, (block, key, label, parser) in enumerate(FIELD_SPECS):
        col = index % cols
        row = index // cols
        cx = padding + col * col_w + col_w // 2
        cy = 120 + row * row_h + 26
        inp = make_input(
            input_w,
            input_h,
            label_font,
            placeholder=label,
            initial_text=str(settings[block][key]),
            max_length=12,
        )
        inp.set_center((cx, cy))
        fields.append((block, key, label, parser, inp))

    btn_w = max(180, width // 5)
    btn_h = max(46, min(64, height // 14))
    save_btn = make_button("Guardar y volver", "save", btn_w, btn_h, button_font, "#00897B")
    reset_btn = make_button("Restaurar", "reset", btn_w, btn_h, button_font, "#5A5A5A")
    back_btn = make_button("Cancelar (ESC)", "menu", btn_w, btn_h, button_font, "#404040")

    btn_y = height - padding - btn_h // 2
    save_btn.set_center((width // 2 - btn_w - 20, btn_y))
    reset_btn.set_center((width // 2, btn_y))
    back_btn.set_center((width // 2 + btn_w + 20, btn_y))

    error_message = ""

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit", settings

            for _, _, _, _, inp in fields:
                inp.handle_event(event)

            any_active = any(inp.active for _, _, _, _, inp in fields)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and not any_active:
                pygame.quit()
                return "menu", settings

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if back_btn.checkForInput(event.pos):
                    pygame.quit()
                    return "menu", settings
                if reset_btn.checkForInput(event.pos):
                    settings = get_default_scenario_settings()
                    for block, key, _, _, inp in fields:
                        inp.text_input = str(settings[block][key])
                    error_message = ""
                elif save_btn.checkForInput(event.pos):
                    candidate = get_default_scenario_settings()
                    try:
                        for block, key, label, parser, inp in fields:
                            candidate[block][key] = _parse_number(inp.text_input, parser, label)
                        _check_counts(candidate["convoy"], MACHINE_STATS)
                        if sum(candidate["convoy"].values()) < 1:
                            raise ValueError("El convoy debe tener al menos una maquina.")
                        _check_counts(candidate["soldiers"], SOLDIER_STATS)
                        _check_helicopters(candidate["helicopters"])
                        _check_parameters(candidate["parameters"])
                    except ValueError as exc:
                        error_message = f"Valor invalido: {exc}"
                    except ProjectError as exc:
                        error_message = format_project_error(exc, context="load")
                    else:
                        pygame.quit()
                        return "menu", candidate

        mouse_pos = pygame.mouse.get_pos()
        screen.fill("#242033")
        title = title_font.render("Configuracion por defecto de escenario JSON", True, "#FFFFFF")
        screen.blit(title, (padding, padding))

        for _, _, label, _, inp in fields:
            lbl = label_font.render(label, True, "#E0E0E0")
            screen.blit(lbl, (inp.rect.left, inp.rect.top - lbl.get_height() - 2))
            inp.update(screen, mouse_pos)

        save_btn.update(screen, mouse_pos)
        reset_btn.update(screen, mouse_pos)
        back_btn.update(screen, mouse_pos)

        if error_message:
            draw_wrapped_text(
                screen,
                error_message,
                label_font,
                "#FF8080",
                (padding, save_btn.rect.top - 48),
                width - padding * 2,
            )

        if not error_message:
            for block, key, _, _, inp in fields:
                if block != "parameters" or key not in PARAMETER_HELP:
                    continue
                label_rect = pygame.Rect(
                    inp.rect.left,
                    inp.rect.top - label_font.get_height() - 2,
                    inp.rect.width,
                    label_font.get_height(),
                )
                if inp.active or inp.rect.collidepoint(mouse_pos) or label_rect.collidepoint(mouse_pos):
                    help_width = width - padding * 2 - 20
                    help_lines = wrap_lines(
                        PARAMETER_HELP[key],
                        help_font,
                        help_width,
                    )
                    help_line_height = help_font.get_linesize() + 2
                    help_height = help_line_height * len(help_lines) + 16
                    help_rect = pygame.Rect(
                        padding,
                        save_btn.rect.top - help_height - 8,
                        width - padding * 2,
                        help_height,
                    )
                    help_surface = pygame.Surface(
                        help_rect.size,
                        pygame.SRCALPHA,
                    )
                    help_surface.fill((45, 45, 58, 235))
                    screen.blit(help_surface, help_rect.topleft)
                    pygame.draw.rect(screen, "#8A8A9A", help_rect, width=1)
                    draw_wrapped_text(
                        screen,
                        PARAMETER_HELP[key],
                        help_font,
                        "#FFFFFF",
                        (help_rect.left + 10, help_rect.top + 8),
                        help_width,
                        line_gap=2,
                    )
                    break

        pygame.display.update()
        clock.tick(60)
