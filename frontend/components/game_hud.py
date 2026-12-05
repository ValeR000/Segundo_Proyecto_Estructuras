import pygame

from utils.ui_helpers import draw_wrapped_text, load_font


class GameHUD:
    """Renders top game metrics, bridge/rebuild summary, and status/error banner."""

    def __init__(self, panel_rect):
        self.panel_rect = panel_rect
        self.padding = max(12, panel_rect.width // 32)
        self.title_font = load_font(max(22, min(34, panel_rect.height // 24)))
        self.body_font = load_font(max(17, min(26, panel_rect.height // 32)))
        self.small_font = load_font(max(15, min(22, panel_rect.height // 36)))

    def draw_header(self, screen, simulation):
        header_rect = pygame.Rect(
            self.panel_rect.left + self.padding,
            10,
            self.panel_rect.width - self.padding * 2,
            118,
        )
        pygame.draw.rect(screen, "#1A1828", header_rect, border_radius=6)
        pygame.draw.rect(screen, "#464069", header_rect, 2, border_radius=6)

        budget = simulation.get_budget()
        clock_val = simulation.get_clock()
        result = simulation.get_result()
        status_label = "EN CURSO" if result is None else result.upper()
        convoy = simulation.get_convoy()
        rebuilds = simulation.get_rebuilds()
        queue = simulation.get_rebuild_queue()
        stopped = simulation.get_stopped_soldiers()

        x = header_rect.left + 10
        y = header_rect.top + 8
        line_step = self.body_font.get_linesize() + 2

        row1 = self.title_font.render(
            f"Tiempo: {clock_val:.1f} / 300.0 s   [{status_label}]",
            True,
            "#FFF176" if result is None else "#80FFB0",
        )
        screen.blit(row1, (x, y))
        y += self.title_font.get_linesize() + 2

        row2 = self.body_font.render(
            f"Presupuesto disp: ${budget['available']}   |   Reservado: ${budget['reserved']}",
            True,
            "#80CBC4",
        )
        screen.blit(row2, (x, y))
        y += line_step

        if convoy is not None:
            alive = convoy.alive_machines()
            hp = sum(m.current_hp for m in convoy.machines)
            max_hp = sum(m.max_hp for m in convoy.machines)
            convoy_txt = (
                f"Convoy: {len(alive)}/{len(convoy.machines)} vivas | "
                f"HP {hp}/{max_hp} | V: {convoy.current_vertex_id}"
            )
        else:
            convoy_txt = "Convoy: sin datos"
        row3 = self.body_font.render(convoy_txt, True, "#FFAB91")
        screen.blit(row3, (x, y))
        y += line_step

        alert_color = "#FF8080" if (rebuilds or queue or stopped) else "#B0BEC5"
        row4 = self.small_font.render(
            f"Puentes rec: {len(rebuilds)} | Cola: {len(queue)} | Soldados detenidos: {len(stopped)}",
            True,
            alert_color,
        )
        screen.blit(row4, (x, y))

    def draw_bridges_tab(self, screen, content_rect, simulation):
        """Render detailed bridge resistance, rebuild progress, queue, stopped soldiers, and convoy units."""
        x = content_rect.left + 8
        y = content_rect.top + 6
        max_w = content_rect.width - 16
        step = self.small_font.get_linesize() + 3

        screen.blit(self.body_font.render("Estado de puentes y reconstrucciones", True, "#FFF176"), (x, y))
        y += self.body_font.get_linesize() + 6

        bridges = [e for e in simulation.get_elevated_edges() if e.is_bridge]
        if not bridges:
            screen.blit(self.small_font.render("No hay puentes en GE.", True, "#C0C0C0"), (x, y))
            y += step
        else:
            for bridge in bridges[:6]:
                state = "ACTIVO" if bridge.enabled else "DESTRUIDO"
                color = "#A5D6A7" if bridge.enabled else "#FF8080"
                txt = f"{bridge.id} ({bridge.a}-{bridge.b}): {bridge.current_resistance}/{bridge.max_resistance} [{state}]"
                screen.blit(self.small_font.render(txt, True, color), (x, y))
                y += step

        y += 6
        rebuilds = simulation.get_rebuilds()
        if rebuilds:
            for item in rebuilds[:4]:
                soldiers_txt = ", ".join(item["soldiers"])
                y = draw_wrapped_text(
                    screen,
                    f"Reconstruyendo {item['edge_id']}: {item['time_left']:.1f} s ({soldiers_txt})",
                    self.small_font,
                    "#80DEEA",
                    (x, y),
                    max_w,
                )
        else:
            screen.blit(self.small_font.render("Sin reconstrucciones activas.", True, "#C0C0C0"), (x, y))
            y += step

        queue = simulation.get_rebuild_queue()
        if queue:
            y = draw_wrapped_text(
                screen,
                f"Cola de puentes: {', '.join(str(q) for q in queue)}",
                self.small_font,
                "#FFD54F",
                (x, y + 2),
                max_w,
            )

        stopped = simulation.get_stopped_soldiers()
        if stopped:
            stopped_txt = ", ".join(f"{sid}@{vid}" for sid, vid in stopped[:6])
            y = draw_wrapped_text(
                screen,
                f"Detenidos sin ruta: {stopped_txt}",
                self.small_font,
                "#FF8080",
                (x, y + 4),
                max_w,
            )

        y += 8
        convoy = simulation.get_convoy()
        if convoy is not None:
            screen.blit(self.body_font.render("Maquinas del convoy:", True, "#FFF176"), (x, y))
            y += self.body_font.get_linesize() + 4
            for machine in convoy.machines[:7]:
                if y + step > content_rect.bottom:
                    break
                m_color = "#E0E0E0" if machine.is_alive() else "#757575"
                txt = f"{machine.id} ({machine.machine_type}): {machine.current_hp}/{machine.max_hp} HP"
                screen.blit(self.small_font.render(txt, True, m_color), (x, y))
                y += step

    def draw_feedback(self, screen, message, is_error=True):
        box = pygame.Rect(
            self.panel_rect.left + self.padding,
            self.panel_rect.bottom - 108,
            self.panel_rect.width - self.padding * 2,
            50,
        )
        pygame.draw.rect(screen, "#1A1828", box, border_radius=4)
        pygame.draw.rect(screen, "#FF8080" if (message and is_error) else "#464069", box, 1, border_radius=4)
        if message:
            draw_wrapped_text(
                screen,
                message,
                self.small_font,
                "#FF8080" if is_error else "#80FFB0",
                (box.left + 8, box.top + 6),
                box.width - 16,
            )
