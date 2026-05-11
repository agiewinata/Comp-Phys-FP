from __future__ import annotations

import pygame

from constants import ACCENT, GRAY, HEIGHT, PANEL_BG, WHITE, WIDTH
from simulation import Simulation


class HUD:
    """Heads-up display: control bar, speed readout, pause banner, tooltip."""

    def __init__(
        self, font: pygame.font.Font, small: pygame.font.Font
    ) -> None:
        self._font  = font
        self._small = small

    def draw(
        self,
        surf: pygame.Surface,
        sim: Simulation,
        paused: bool,
        speed: float,
        hover_idx: int | None,
    ) -> None:
        self._draw_bar(surf, sim, speed)
        if paused:
            self._draw_paused(surf)
        if not sim.bodies:
            self._draw_empty_hint(surf)
        if hover_idx is not None and 0 <= hover_idx < len(sim.bodies):
            self._draw_tooltip(surf, sim.bodies[hover_idx])

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _draw_bar(self, surf: pygame.Surface, sim: Simulation, speed: float) -> None:
        pygame.draw.rect(surf, PANEL_BG, pygame.Rect(0, HEIGHT - 42, WIDTH, 42))
        pygame.draw.line(surf, ACCENT, (0, HEIGHT - 42), (WIDTH, HEIGHT - 42), 1)

        x = 14
        for label in ("Left-click: add", "Right-click: delete",
                      "Space: pause", "+ / -: speed", "C: clear"):
            s = self._small.render(label, True, GRAY)
            surf.blit(s, (x, HEIGHT - 27))
            x += s.get_width() + 28

        info = self._font.render(
            f"Bodies: {len(sim.bodies)}   Speed: {speed:.2f}x", True, WHITE)
        surf.blit(info, (WIDTH - info.get_width() - 14, HEIGHT - 30))

    def _draw_paused(self, surf: pygame.Surface) -> None:
        p = self._font.render("PAUSED", True, (255, 210, 60))
        surf.blit(p, (WIDTH // 2 - p.get_width() // 2, 12))

    def _draw_empty_hint(self, surf: pygame.Surface) -> None:
        hint = self._font.render(
            "Left-click anywhere to add your first body", True, GRAY)
        surf.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 - 10))

    def _draw_tooltip(self, surf: pygame.Surface, body) -> None:
        label = body.name if body.name else f"mass: {body.mass:,.0f}"
        tip   = self._small.render(label, True, body.color)
        mx, my = pygame.mouse.get_pos()
        surf.blit(tip, (mx + 16, my - 22))
