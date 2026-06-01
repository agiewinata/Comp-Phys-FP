from __future__ import annotations

import numpy as np
import pygame

from constants import ACCENT, fmt_mass, GRAY, HEIGHT, PANEL_BG, SIDEBAR_W, WHITE, WIDTH

_PAD         = 8
_SECTION_H   = 20
_BTN_H       = 32
_CARD_H      = 56
_CARD_GAP    = 8
_CARD_IPAD   = 10          # internal horizontal padding inside each card
_HUD_H       = 42

# Controls section — 4 button rows: Stop/Resume, Slow|Fast, Add Body, Clear All
_CTRL_SEC_H  = _PAD + _SECTION_H + _PAD + 4 * (_BTN_H + _PAD)   # 196 px
_CTRL_Y0     = HEIGHT - _HUD_H - _CTRL_SEC_H                      # top of controls

# Bodies list occupies the space above the controls section
_LIST_Y0     = _SECTION_H + _PAD                                   # below "BODIES" label
_LIST_Y1     = _CTRL_Y0 - _PAD                                     # bottom of list area
_LIST_AREA_H = _LIST_Y1 - _LIST_Y0


class Sidebar:
    def __init__(
        self,
        font: pygame.font.Font,
        small: pygame.font.Font,
        bodies: list,
    ) -> None:
        self._font   = font
        self._small  = small
        self._bodies = bodies
        self._scroll = 0

        self._add_pressed   = False
        self._stop_pressed  = False
        self._slow_pressed  = False
        self._fast_pressed  = False
        self._clear_pressed = False

        bx = WIDTH - SIDEBAR_W + _PAD
        bw = SIDEBAR_W - 2 * _PAD
        hw = (bw - _PAD) // 2          # half-width for side-by-side buttons

        y = _CTRL_Y0 + _PAD + _SECTION_H + _PAD
        self._stop_rect  = pygame.Rect(bx, y, bw, _BTN_H)
        y += _BTN_H + _PAD
        self._slow_rect  = pygame.Rect(bx,             y, hw, _BTN_H)
        self._fast_rect  = pygame.Rect(bx + hw + _PAD, y, hw, _BTN_H)
        y += _BTN_H + _PAD
        self._add_rect   = pygame.Rect(bx, y, bw, _BTN_H)
        y += _BTN_H + _PAD
        self._clear_rect = pygame.Rect(bx, y, bw, _BTN_H)

    # ── geometry ──────────────────────────────────────────────────────

    def _total_list_h(self) -> int:
        return len(self._bodies) * (_CARD_H + _CARD_GAP)

    def _max_scroll(self) -> int:
        return max(0, self._total_list_h() - _LIST_AREA_H)

    def contains(self, pos: tuple[int, int]) -> bool:
        return pos[0] >= WIDTH - SIDEBAR_W

    # ── public properties ─────────────────────────────────────────────

    @property
    def add_body_pressed(self) -> bool:
        r = self._add_pressed
        self._add_pressed = False
        return r

    @property
    def stop_pressed(self) -> bool:
        r = self._stop_pressed
        self._stop_pressed = False
        return r

    @property
    def slow_pressed(self) -> bool:
        r = self._slow_pressed
        self._slow_pressed = False
        return r

    @property
    def fast_pressed(self) -> bool:
        r = self._fast_pressed
        self._fast_pressed = False
        return r

    @property
    def clear_pressed(self) -> bool:
        r = self._clear_pressed
        self._clear_pressed = False
        return r

    # ── event handling ────────────────────────────────────────────────

    def handle_click(self, pos: tuple[int, int]) -> bool:
        if not self.contains(pos):
            return False
        if self._stop_rect.collidepoint(pos):
            self._stop_pressed = True
        elif self._slow_rect.collidepoint(pos):
            self._slow_pressed = True
        elif self._fast_rect.collidepoint(pos):
            self._fast_pressed = True
        elif self._add_rect.collidepoint(pos):
            self._add_pressed = True
        elif self._clear_rect.collidepoint(pos):
            self._clear_pressed = True
        return True

    def handle_key(self, ev: pygame.event.Event) -> bool:
        return False

    def handle_scroll(self, ev: pygame.event.Event) -> bool:
        if not self.contains(pygame.mouse.get_pos()):
            return False
        self._scroll = max(0, min(self._scroll - ev.y * 20, self._max_scroll()))
        return True

    # ── rendering ─────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, paused: bool, speed: float) -> None:
        panel = pygame.Rect(WIDTH - SIDEBAR_W, 0, SIDEBAR_W, HEIGHT - _HUD_H)
        pygame.draw.rect(surf, PANEL_BG, panel)
        pygame.draw.line(surf, ACCENT,
                         (WIDTH - SIDEBAR_W, 0), (WIDTH - SIDEBAR_W, HEIGHT - _HUD_H), 1)

        self._draw_bodies_section(surf)
        self._draw_controls_section(surf, paused, speed)

    def _draw_bodies_section(self, surf: pygame.Surface) -> None:
        lbl = self._small.render("BODIES", True, ACCENT)
        surf.blit(lbl, (WIDTH - SIDEBAR_W + (SIDEBAR_W - lbl.get_width()) // 2, 5))

        pygame.draw.line(surf, (45, 45, 72),
                         (WIDTH - SIDEBAR_W + 6, _LIST_Y0 - 4),
                         (WIDTH - 6,             _LIST_Y0 - 4), 1)

        clip = pygame.Rect(WIDTH - SIDEBAR_W, _LIST_Y0, SIDEBAR_W, _LIST_AREA_H)
        surf.set_clip(clip)

        bx = WIDTH - SIDEBAR_W + _PAD
        bw = SIDEBAR_W - 2 * _PAD
        for i, body in enumerate(self._bodies):
            card_y = _LIST_Y0 + i * (_CARD_H + _CARD_GAP) - self._scroll
            if card_y + _CARD_H < _LIST_Y0 or card_y > _LIST_Y1:
                continue
            self._draw_card(surf, i, body, pygame.Rect(bx, card_y, bw, _CARD_H))

        surf.set_clip(None)

        if self._max_scroll() > 0:
            self._draw_scrollbar(surf)

        if not self._bodies:
            hint = self._small.render("No bodies yet", True, (60, 60, 90))
            surf.blit(hint, (
                WIDTH - SIDEBAR_W + (SIDEBAR_W - hint.get_width()) // 2,
                _LIST_Y0 + 12,
            ))

    def _draw_card(
        self, surf: pygame.Surface, i: int, body, card: pygame.Rect
    ) -> None:
        pygame.draw.rect(surf, (22, 22, 42), card, border_radius=6)
        pygame.draw.rect(surf, (50, 50, 80), card, 1, border_radius=6)

        name    = body.name if body.name else f"Body {i + 1}"
        vel_mag = float(np.hypot(body.vel[0], body.vel[1]))

        tx = card.x + _CARD_IPAD
        surf.blit(self._small.render(name,                 True, WHITE), (tx, card.y + 8))
        surf.blit(self._small.render(fmt_mass(body.mass),  True, GRAY),  (tx, card.y + 24))
        surf.blit(self._small.render(f"v = {vel_mag:.1f}", True, GRAY),  (tx, card.y + 40))

    def _draw_scrollbar(self, surf: pygame.Surface) -> None:
        total = self._total_list_h()
        bar_h = max(16, int(_LIST_AREA_H * _LIST_AREA_H / total))
        ms    = self._max_scroll()
        bar_y = _LIST_Y0 + int((_LIST_AREA_H - bar_h) * self._scroll / ms) if ms else _LIST_Y0
        pygame.draw.rect(
            surf, (80, 80, 130),
            pygame.Rect(WIDTH - 5, bar_y, 4, bar_h),
            border_radius=2,
        )

    def _draw_controls_section(
        self, surf: pygame.Surface, paused: bool, speed: float
    ) -> None:
        # Separator above the section
        pygame.draw.line(surf, ACCENT,
                         (WIDTH - SIDEBAR_W, _CTRL_Y0), (WIDTH, _CTRL_Y0), 1)

        # Section header: label left, speed right
        hdr = self._small.render("SIMULATION", True, ACCENT)
        surf.blit(hdr, (WIDTH - SIDEBAR_W + _PAD, _CTRL_Y0 + _PAD + 2))
        spd = self._small.render(f"{speed:.2f}×", True, GRAY)
        surf.blit(spd, (WIDTH - _PAD - spd.get_width(), _CTRL_Y0 + _PAD + 2))

        # Stop / Resume — color flips with state
        if paused:
            bg, border, label = (40, 100, 50), (70, 200, 100), "▶ Resume"
        else:
            bg, border, label = (100, 40, 40), (210, 70, 70), "⏸ Stop"
        pygame.draw.rect(surf, bg,     self._stop_rect, border_radius=7)
        pygame.draw.rect(surf, border, self._stop_rect, 2, border_radius=7)
        lbl = self._small.render(label, True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=self._stop_rect.center))

        # Slow
        pygame.draw.rect(surf, (35, 35, 65), self._slow_rect, border_radius=7)
        pygame.draw.rect(surf, ACCENT,        self._slow_rect, 2, border_radius=7)
        lbl = self._small.render("« Slow", True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=self._slow_rect.center))

        # Fast
        pygame.draw.rect(surf, (35, 35, 65), self._fast_rect, border_radius=7)
        pygame.draw.rect(surf, ACCENT,        self._fast_rect, 2, border_radius=7)
        lbl = self._small.render("Fast »", True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=self._fast_rect.center))

        # Add Body
        pygame.draw.rect(surf, (40, 80, 40),  self._add_rect, border_radius=7)
        pygame.draw.rect(surf, (80, 180, 70), self._add_rect, 2, border_radius=7)
        lbl = self._small.render("+ Add Body", True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=self._add_rect.center))

        # Clear All
        pygame.draw.rect(surf, (80, 28, 28),  self._clear_rect, border_radius=7)
        pygame.draw.rect(surf, (200, 60, 60), self._clear_rect, 2, border_radius=7)
        lbl = self._small.render("✕ Clear All", True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=self._clear_rect.center))
