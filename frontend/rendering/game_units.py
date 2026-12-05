from pathlib import Path

import pygame

from sprites import GameUnitSpriteGroup

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
HELICOPTER_FRAME_KEYS = (
    "helicopter_1",
    "helicopter_2",
    "helicopter_3",
)
HELICOPTER_FRAME_DURATION_MS = 100

SOLDIER_COLORS = {
    "infantry": "#4CAF50",
    "sniper": "#29B6F6",
    "artillery": "#FF7043",
}

SOLDIER_SHORT = {
    "infantry": "I",
    "sniper": "S",
    "artillery": "A",
}


class GameUnitsRenderer:
    """Renders convoy, soldiers, and helicopters reading positions exclusively from Simulation."""

    def __init__(self, simulation):
        self.simulation = simulation
        self.font = pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), 18)
        self.helicopter_sprites = GameUnitSpriteGroup()

    def draw(self, surface, visor, selected_soldier_ids=()):
        """Draws all the units in the simulation"""
        previous_clip = surface.get_clip()
        surface.set_clip(previous_clip.clip(visor.get_active_screen_area()))
        scale_factor = visor.get_scaling_factor()
        try:
            self._draw_convoy(surface, visor, scale_factor)
            self._draw_soldiers(surface, visor, scale_factor, set(selected_soldier_ids))
            self._draw_helicopters(surface, visor, scale_factor)
        finally:
            #Draws the clipping even if there are errors
            surface.set_clip(previous_clip)

    def _draw_convoy(self, surface, visor, scale_factor):
        """Gets the current convoy of the simulation and the position of it"""
        convoy = self.simulation.get_convoy()
        pos = self.simulation.get_convoy_position()
        if convoy is None or pos is None:
            return

        screen_pos = visor.world_to_screen(pos)
        radius = max(8, round(16 * scale_factor))
        alive = convoy.alive_machines()
        color = "#E53935" if alive else "#616161"
        pygame.draw.rect(
            surface,
            color,
            pygame.Rect(
                screen_pos[0] - radius,
                screen_pos[1] - radius,
                radius * 2,
                radius * 2,
            ),
            border_radius=4,
        )
        pygame.draw.rect(
            surface,
            "#FFFFFF",
            pygame.Rect(
                screen_pos[0] - radius,
                screen_pos[1] - radius,
                radius * 2,
                radius * 2,
            ),
            width=2,
            border_radius=4,
        )

        total_hp = sum(m.current_hp for m in convoy.machines)
        max_hp = sum(m.max_hp for m in convoy.machines)
        label = self.font.render(
            f"Convoy {len(alive)}/{len(convoy.machines)} ({total_hp}/{max_hp})",
            True,
            "#FFFFFF",
            "#B71C1C" if alive else "#424242",
        )
        surface.blit(label, label.get_rect(midbottom=(screen_pos[0], screen_pos[1] - radius - 4)))

    def _draw_soldiers(self, surface, visor, scale_factor, selected_ids):
        stopped_ids = {soldier_id for soldier_id, _ in self.simulation.get_stopped_soldiers()}
        # Offset soldiers that share exact coordinates so all stay visible
        groups = {}
        for soldier in self.simulation.get_soldiers():
            pos = self.simulation.get_soldier_position(soldier.id)
            key = (round(pos[0], 1), round(pos[1], 1))
            groups.setdefault(key, []).append((soldier, pos))

        for items in groups.values():
            count = len(items)
            for idx, (soldier, pos) in enumerate(items):
                sx, sy = visor.world_to_screen(pos)
                if count > 1:
                    offset_x = (idx - (count - 1) / 2) * max(10, round(14 * scale_factor))
                    sx = round(sx + offset_x)
                    sy = round(sy + max(10, round(14 * scale_factor)))
                radius = max(5, round(8 * scale_factor))
                color = SOLDIER_COLORS.get(soldier.soldier_type, "#FFFFFF")
                pygame.draw.circle(surface, color, (sx, sy), radius)
                border_color = (
                    "#FFF176"
                    if soldier.id in selected_ids
                    else "#FF1744"
                    if soldier.id in stopped_ids
                    else "#1A1828"
                )
                pygame.draw.circle(surface, border_color, (sx, sy), radius, width=2)
                tag = SOLDIER_SHORT.get(soldier.soldier_type, "?")
                letter = self.font.render(tag, True, "#FFFFFF")
                surface.blit(letter, letter.get_rect(center=(sx, sy)))

    def _draw_helicopters(self, surface, visor, scale_factor):
        labels = []
        self.helicopter_sprites.begin_frame()
        frame_index = (
            pygame.time.get_ticks() // HELICOPTER_FRAME_DURATION_MS
        ) % len(HELICOPTER_FRAME_KEYS)
        image_key = HELICOPTER_FRAME_KEYS[frame_index]

        for heli in self.simulation.get_helicopters():
            pos = self.simulation.get_helicopter_position(heli.id)
            passengers = self.simulation.get_helicopter_passengers(heli.id)
            sx, sy = visor.world_to_screen(pos)
            size = max(36, round(54 * scale_factor))
            sy -= size
            color = "#AB47BC" if not heli.available else "#CE93D8"
            sprite = self.helicopter_sprites.get_sprite(
                ("helicopter", heli.id),
                image_key,
            )
            sprite.update(
                (sx, sy),
                size * 2,
                color,
                "diamond",
                "#FFFFFF",
                max(1, round(2 * scale_factor)),
                image_key=image_key,
            )
            info = f"{heli.id.replace('helicopter_', 'H')} [{len(passengers)}]"
            lbl = self.font.render(info, True, "#FFFFFF", "#4A148C")
            labels.append((lbl, lbl.get_rect(midbottom=(sx, sy - size - 2))))

        self.helicopter_sprites.end_frame()
        self.helicopter_sprites.draw_on(surface, visor)
        for label, rect in labels:
            surface.blit(label, rect)
