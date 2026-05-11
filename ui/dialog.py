from __future__ import annotations

import pygame

from constants import (
    ACCENT, GRAY, GREEN_COL, HEIGHT, PANEL_BG, RED_COL, WHITE, WIDTH,
)


class MassDialog:
    """Modal dialog that asks the user to type a mass value."""

    W, H = 340, 200

    def __init__(
        self,
        font: pygame.font.Font,
        small: pygame.font.Font,
        place: tuple[int, int],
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
        Process one pygame event.

        Returns ("confirm", mass) or ("cancel", None) when the dialog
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
        elif ev.unicode.isdigit() and len(self.text) < 9:
            self.text += ev.unicode
            self.error = ""
        elif ev.unicode == "." and "." not in self.text:
            self.text += "."
            self.error = ""
        return None

    def _handle_click(self, pos: tuple[int, int]):
        ok_r  = pygame.Rect(self._rect.x + 18,         self._rect.bottom - 50, 130, 36)
        can_r = pygame.Rect(self._rect.right - 148,    self._rect.bottom - 50, 130, 36)
        if ok_r.collidepoint(pos):
            return self._confirm()
        if can_r.collidepoint(pos):
            return "cancel", None
        return None

    def _confirm(self):
        try:
            mass = float(self.text)
        except ValueError:
            self.error = "Enter a valid number"
            return None
        if mass <= 0:
            self.error = "Mass must be > 0"
            return None
        if mass > 1_000_000:
            self.error = "Max: 1 000 000"
            return None
        return "confirm", mass

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def draw(self, surf: pygame.Surface) -> None:
        self._draw_overlay(surf)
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

        title = self._font.render("New Body - Enter Mass", True, WHITE)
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
                "Type a number  *  Enter = confirm  *  Esc = cancel", True, GRAY)
        surf.blit(hint, (r.x + (self.W - hint.get_width()) // 2, r.y + 112))

        ok_r  = pygame.Rect(r.x + 18,      r.bottom - 50, 130, 36)
        can_r = pygame.Rect(r.right - 148, r.bottom - 50, 130, 36)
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
