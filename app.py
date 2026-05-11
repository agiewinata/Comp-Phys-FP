from __future__ import annotations

import sys

import pygame

from body import Body
from constants import BG, FPS, HEIGHT, WIDTH
from orbital import compute_orbital_velocity, make_solar_system
from simulation import Simulation
from ui.dialog import MassDialog
from ui.hud import HUD


class App:
    """
    Top-level application: owns the pygame window, game loop, and input handling.

    Delegates physics to Simulation, rendering to Body/HUD, and scene setup
    to orbital.make_solar_system.
    """

    def __init__(self) -> None:
        pygame.init()
        self._screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("N-Body Gravitational Simulator")
        self._clock = pygame.time.Clock()

        font  = pygame.font.SysFont("segoeui", 18)
        small = pygame.font.SysFont("segoeui", 14)

        self._sim    = Simulation()
        self._hud    = HUD(font, small)
        self._font   = font
        self._small  = small

        self._dialog:  MassDialog | None      = None
        self._pending: tuple[int, int] | None = None
        self._paused   = False
        self._speed    = 1.0
        self._t_accum  = 0.0
        self._hover_idx: int | None = None

        make_solar_system(self._sim, WIDTH // 2, HEIGHT // 2)

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def run(self) -> None:
        running = True
        while running:
            self._clock.tick(FPS)
            running = self._process_events()
            self._update()
            self._render()
        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------------
    # Private — event processing
    # ------------------------------------------------------------------

    def _process_events(self) -> bool:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return False
            if self._dialog is not None:
                self._handle_dialog_event(ev)
                continue
            if ev.type == pygame.KEYDOWN:
                self._handle_key(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                self._handle_click(ev)
        return True

    def _handle_dialog_event(self, ev: pygame.event.Event) -> None:
        result = self._dialog.handle(ev)
        if result is None:
            return
        action, mass = result
        if action == "confirm":
            vx, vy = compute_orbital_velocity(self._pending, self._sim.bodies)
            self._sim.add(Body(*self._pending, mass, vx, vy))
        self._dialog  = None
        self._pending = None

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_SPACE:
            self._paused = not self._paused
        elif key == pygame.K_c:
            self._sim.clear()
        elif key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
            self._speed = min(self._speed * 1.5, 16.0)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self._speed = max(self._speed / 1.5, 0.05)

    def _handle_click(self, ev: pygame.event.Event) -> None:
        mx, my = ev.pos
        if ev.button == 1 and my < HEIGHT - 42:
            self._pending = ev.pos
            self._dialog  = MassDialog(self._font, self._small, ev.pos)
        elif ev.button == 3:
            idx = self._sim.nearest(mx, my)
            if idx is not None:
                self._sim.remove(idx)

    # ------------------------------------------------------------------
    # Private — update & render
    # ------------------------------------------------------------------

    def _update(self) -> None:
        mx, my = pygame.mouse.get_pos()
        self._hover_idx = (
            self._sim.nearest(mx, my, threshold=50)
            if self._dialog is None else None
        )
        if not self._paused and self._dialog is None:
            self._t_accum += self._speed
            while self._t_accum >= 1.0:
                self._sim.step()
                self._t_accum -= 1.0

    def _render(self) -> None:
        self._screen.fill(BG)
        self._sim.draw(self._screen)
        self._hud.draw(
            self._screen, self._sim,
            self._paused, self._speed, self._hover_idx,
        )
        if self._dialog:
            self._dialog.draw(self._screen)
        pygame.display.flip()
