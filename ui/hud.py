from __future__ import annotations

import pygame

from constants import ACCENT, fmt_mass, GRAY, GREEN_COL, HEIGHT, PANEL_BG, RED_COL, WHITE, WIDTH
from simulation import Simulation


class HUD:
    """Heads-up display: control bar, speed readout, pause banner, tooltip."""

    _CONS_W = 224
    _CONS_H = 6 + 4 * 16 + 6  # 4 rows fixed; pre-allocate once

    def __init__(
        self, font: pygame.font.Font, small: pygame.font.Font
    ) -> None:
        self._font  = font
        self._small = small
        self._cons_bg = pygame.Surface((self._CONS_W, self._CONS_H), pygame.SRCALPHA)
        self._cons_bg.fill((10, 10, 30, 200))

    def draw(
        self,
        surf: pygame.Surface,
        sim: Simulation,
        paused: bool,
        speed: float,
        hover_idx: int | None,
    ) -> None:
        self._draw_bar(surf, sim, speed)
        self._draw_conservation(surf, sim)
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
        for label in ("L-click: add / drag", "R-click: delete",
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
        label = body.name if body.name else fmt_mass(body.mass)
        tip   = self._small.render(label, True, body.color)
        mx, my = pygame.mouse.get_pos()
        surf.blit(tip, (mx + 16, my - 22))

    def _draw_conservation(self, surf: pygame.Surface, sim: Simulation) -> None:
        """Top-left overlay showing total energy and angular momentum conservation."""
        stats = sim.conservation_stats()
        if stats is None:
            return
        E, dE, L, dL = stats

        def drift_color(pct: float) -> tuple:
            if abs(pct) < 0.1:
                return GREEN_COL       # excellent conservation
            if abs(pct) < 1.0:
                return (255, 210, 60)  # acceptable drift
            return RED_COL             # significant drift

        rows = [
            ("E",      f"{E:.4e}",    WHITE),
            ("dE/E0",  f"{dE:+.5f}%", drift_color(dE)),
            ("L",      f"{L:.4e}",    WHITE),
            ("dL/L0",  f"{dL:+.5f}%", drift_color(dL)),
        ]

        lh  = 16
        pad = 6
        surf.blit(self._cons_bg, (10, 10))
        pygame.draw.rect(surf, ACCENT, pygame.Rect(10, 10, self._CONS_W, self._CONS_H), 1)

        for i, (label, value, color) in enumerate(rows):
            y = 10 + pad + i * lh
            surf.blit(self._small.render(f"{label}: {value}", True, color), (16, y))
