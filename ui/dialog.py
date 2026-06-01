from __future__ import annotations

import pygame

from constants import (
    ACCENT, GRAY, GREEN_COL, HEIGHT, M_EARTH_KG,
    PANEL_BG, RED_COL, SIM_TO_KG, WHITE, WIDTH,
)

_MAX_SIM_MASS = 1_000_000          # sim units == M_E with current calibration
_MAX_EARTH    = _MAX_SIM_MASS      # 1 sim unit = 1 M_E, so cap is 1 000 000 M_E


class MassDialog:
    """Modal dialog — user enters mass in kg (scientific notation supported)."""

    W, H = 360, 222

    def __init__(
        self,
        font: pygame.font.Font,
        small: pygame.font.Font,
        place: tuple[int, int] | None = None,
    ) -> None:
        self._font  = font
        self._small = small
        self.place  = place
        self.text   = ""
        self.error  = ""

        rx = (WIDTH  - self.W) // 2
        ry = (HEIGHT - self.H) // 2
        self._rect = pygame.Rect(rx, ry, self.W, self.H)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle(self, ev: pygame.event.Event):
        """
        Returns ("confirm", sim_mass) or ("cancel", None) when the dialog
        should close, otherwise None.
        """
        if ev.type == pygame.KEYDOWN:
            return self._handle_key(ev)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            return self._handle_click(ev.pos)
        return None

    def _handle_key(self, ev: pygame.event.Event):
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._confirm()
        if ev.key == pygame.K_ESCAPE:
            return "cancel", None
        if ev.key == pygame.K_BACKSPACE:
            self.text  = self.text[:-1]
            self.error = ""
        elif ev.unicode and self._accept(ev.unicode):
            self.text += ev.unicode
            self.error = ""
        return None

    def _accept(self, ch: str) -> bool:
        """Return True if appending ch keeps the text a valid partial float."""
        if len(self.text) >= 15:
            return False
        t = self.text
        if ch.isdigit():
            return True
        if ch == "." and "." not in t and "e" not in t.lower():
            return True
        # exponent marker — requires at least one digit before it
        if ch in ("e", "E") and t and t[-1].isdigit() and "e" not in t.lower():
            return True
        # sign after exponent marker only
        if ch in ("+", "-") and t and t[-1].lower() == "e":
            return True
        return False

    def _handle_click(self, pos: tuple[int, int]):
        ok_r  = pygame.Rect(self._rect.x + 18,      self._rect.bottom - 50, 140, 36)
        can_r = pygame.Rect(self._rect.right - 158,  self._rect.bottom - 50, 140, 36)
        if ok_r.collidepoint(pos):
            return self._confirm()
        if can_r.collidepoint(pos):
            return "cancel", None
        return None

    def _confirm(self):
        try:
            mass_earth = float(self.text)
        except ValueError:
            self.error = "Enter a number, e.g. 1.0"
            return None
        if mass_earth <= 0:
            self.error = "Mass must be > 0"
            return None
        mass_sim = mass_earth * M_EARTH_KG / SIM_TO_KG
        if mass_sim > _MAX_SIM_MASS:
            self.error = f"Max: {_MAX_EARTH:.2e} M_E"
            return None
        return "confirm", mass_sim

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def draw(self, surf: pygame.Surface) -> None:
        self._draw_overlay(surf)
        if self.place is not None:
            self._draw_crosshair(surf)
        self._draw_panel(surf)

    def _draw_overlay(self, surf: pygame.Surface) -> None:
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 130))
        surf.blit(dim, (0, 0))

    def _draw_crosshair(self, surf: pygame.Surface) -> None:
        px, py = self.place
        pygame.draw.circle(surf, WHITE, (px, py), 7, 1)
        for dx, dy in ((-14, 0), (14, 0), (0, -14), (0, 14)):
            pygame.draw.line(surf, GRAY, (px, py), (px + dx, py + dy), 1)

    def _draw_panel(self, surf: pygame.Surface) -> None:
        r = self._rect
        pygame.draw.rect(surf, PANEL_BG, r, border_radius=12)
        pygame.draw.rect(surf, ACCENT,   r, 2, border_radius=12)

        title = self._font.render("New Body — Mass (M_E)", True, WHITE)
        surf.blit(title, (r.x + (self.W - title.get_width()) // 2, r.y + 14))

        inp = pygame.Rect(r.x + 18, r.y + 55, self.W - 36, 40)
        pygame.draw.rect(surf, (12, 12, 25), inp, border_radius=6)
        pygame.draw.rect(surf, ACCENT, inp, 2, border_radius=6)
        blink = "|" if (pygame.time.get_ticks() % 900 < 450) else " "
        surf.blit(self._font.render(self.text + blink, True, WHITE), (inp.x + 10, inp.y + 9))

        if self.error:
            hint = self._small.render(self.error, True, RED_COL)
        else:
            hint = self._small.render(
                "Enter mass in M_E  (e.g. 1 = Earth, 318 = Jupiter)",
                True, GRAY)
        surf.blit(hint, (r.x + (self.W - hint.get_width()) // 2, r.y + 108))

        ref = self._small.render(
            "1 M_E = Earth's mass  (5.972 × 10²⁴ kg)",
            True, (75, 75, 115))
        surf.blit(ref, (r.x + (self.W - ref.get_width()) // 2, r.y + 126))

        ok_r  = pygame.Rect(r.x + 18,       r.bottom - 50, 140, 36)
        can_r = pygame.Rect(r.right - 158,   r.bottom - 50, 140, 36)
        pygame.draw.rect(surf, GREEN_COL, ok_r,  border_radius=7)
        pygame.draw.rect(surf, RED_COL,   can_r, border_radius=7)
        for btn, label, color in (
            (ok_r,  "Add Body", (0, 0, 0)),
            (can_r, "Cancel",   WHITE),
        ):
            lbl = self._font.render(label, True, color)
            surf.blit(lbl, btn.move(
                (btn.w - lbl.get_width())  // 2,
                (btn.h - lbl.get_height()) // 2,
            ))
