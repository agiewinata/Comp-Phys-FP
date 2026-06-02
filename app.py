from __future__ import annotations

import math
import sys

import pygame

from body import Body, _radius_px
from constants import BG, FPS, HEIGHT, SIDEBAR_W, WIDTH
from orbital import compute_orbital_velocity, make_solar_system
from simulation import Simulation
from ui.dialog import MassDialog
from ui.hud import HUD
from ui.sidebar import Sidebar


class App:
    """
    Top-level application: owns the pygame window, game loop, and input handling.

    Delegates physics to Simulation, rendering to Body/HUD/Sidebar, and scene
    setup to orbital.make_solar_system.
    """

    def __init__(self) -> None:
        pygame.init()
        self._screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("N-Body Gravitational Simulator")
        self._clock = pygame.time.Clock()

        font  = pygame.font.SysFont("segoeui", 18)
        small = pygame.font.SysFont("segoeui", 14)

        self._sim     = Simulation()
        self._hud     = HUD(font, small)
        self._sidebar = Sidebar(font, small, self._sim.bodies)
        self._font    = font
        self._small   = small

        self._dialog:  MassDialog | None      = None
        self._paused   = False
        self._speed    = 1.0
        self._t_accum  = 0.0
        self._hover_idx: int | None = None

        # placement mode: user picks a position after entering mass
        self._placing_mass: float | None = None

        # drag state — track by object reference so index shifts after merges don't
        # cause the wrong body to be pinned to the mouse and cascade-deleted.
        self._drag_body:       Body | None                = None
        self._drag_prev_mouse: tuple[float, float] | None = None

        make_solar_system(self._sim, WIDTH // 2, HEIGHT // 2)

    # ── public ────────────────────────────────────────────────────────

    def run(self) -> None:
        running = True
        while running:
            self._clock.tick(FPS)
            running = self._process_events()
            self._update()
            self._render()
        pygame.quit()
        sys.exit()

    # ── event processing ──────────────────────────────────────────────

    def _process_events(self) -> bool:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return False

            # Scroll wheel is always routed to the sidebar regardless of other state
            if ev.type == pygame.MOUSEWHEEL:
                self._sidebar.handle_scroll(ev)
                continue

            # Placement mode intercepts everything except quit
            if self._placing_mass is not None:
                self._handle_placement_event(ev)
                continue

            if self._dialog is not None:
                if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    self._drag_body = None
                else:
                    self._handle_dialog_event(ev)
                continue

            if ev.type == pygame.KEYDOWN:
                if not self._sidebar.handle_key(ev):
                    self._handle_key(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                self._handle_click(ev)
            elif ev.type == pygame.MOUSEBUTTONUP:
                self._handle_mouse_up(ev)
        return True

    # ── placement mode ────────────────────────────────────────────────

    def _handle_placement_event(self, ev: pygame.event.Event) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self._placing_mass = None
            return
        if ev.type != pygame.MOUSEBUTTONDOWN:
            return
        mx, my = ev.pos
        if ev.button == 3:
            self._placing_mass = None
        elif ev.button == 1 and not self._sidebar.contains(ev.pos) and my < HEIGHT - 42:
            vx, vy = compute_orbital_velocity((mx, my), self._sim.bodies)
            self._sim.add(Body(mx, my, self._placing_mass, vx, vy))
            self._placing_mass = None

    # ── dialog ────────────────────────────────────────────────────────

    def _handle_dialog_event(self, ev: pygame.event.Event) -> None:
        result = self._dialog.handle(ev)
        if result is None:
            return
        action, mass = result
        if action == "confirm":
            self._placing_mass = mass   # hand off to placement mode
        self._dialog = None

    # ── normal mode ───────────────────────────────────────────────────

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
        if ev.button == 1:
            # 1. Sidebar takes priority
            if self._sidebar.contains(ev.pos):
                self._sidebar.handle_click(ev.pos)
                if self._sidebar.add_body_pressed:
                    self._dialog = MassDialog(self._font, self._small)
                elif self._sidebar.stop_pressed:
                    self._paused = not self._paused
                elif self._sidebar.slow_pressed:
                    self._speed = max(self._speed / 1.5, 0.05)
                elif self._sidebar.fast_pressed:
                    self._speed = min(self._speed * 1.5, 16.0)
                elif self._sidebar.clear_pressed:
                    self._sim.clear()
                return
            # 2. Ignore bottom bar
            if my >= HEIGHT - 42:
                return
            # 3. Click on an existing body → drag
            idx = self._sim.nearest(mx, my, threshold=30)
            if idx is not None:
                self._drag_body       = self._sim.bodies[idx]
                self._drag_prev_mouse = (float(mx), float(my))
                return
            # 4. Empty canvas → open mass dialog (crosshair at click position)
            self._dialog = MassDialog(self._font, self._small, ev.pos)

        elif ev.button == 3:
            if self._drag_body is not None:
                return
            idx = self._sim.nearest(mx, my)
            if idx is not None:
                self._sim.remove(idx)

    def _handle_mouse_up(self, ev: pygame.event.Event) -> None:
        if ev.button == 1 and self._drag_body is not None:
            if self._drag_body in self._sim.bodies:
                b = self._drag_body
                others = [body for body in self._sim.bodies if body is not b]
                vx, vy = compute_orbital_velocity((int(b.pos[0]), int(b.pos[1])), others)
                b.vel[:] = [vx, vy]
            self._drag_body       = None
            self._drag_prev_mouse = None

    # ── update & render ───────────────────────────────────────────────

    def _update(self) -> None:
        mx, my = pygame.mouse.get_pos()

        if self._drag_body is not None:
            self._drag_prev_mouse = (float(mx), float(my))

        self._hover_idx = (
            self._sim.nearest(mx, my, threshold=50)
            if self._dialog is None and self._drag_body is None
            and self._placing_mass is None else None
        )
        if not self._paused and self._dialog is None:
            self._t_accum += self._speed
            while self._t_accum >= 1.0:
                self._sim.step()
                self._t_accum -= 1.0

        # Pin dragged body to mouse AFTER physics (overrides gravity displacement).
        # Check by identity — if the body was merged during the step it's gone from
        # the list and we clear drag state rather than pinning a different body.
        if self._drag_body is not None:
            if self._drag_body in self._sim.bodies:
                self._drag_body.pos[:] = [mx, my]
                self._drag_body.vel[:] = 0
            else:
                self._drag_body = None

    def _render(self) -> None:
        self._screen.fill(BG)
        self._sim.draw(self._screen)
        self._sidebar.draw(self._screen, self._paused, self._speed)
        if self._placing_mass is not None:
            self._draw_placement_preview()
        self._hud.draw(
            self._screen, self._sim,
            self._paused, self._speed, self._hover_idx,
        )
        if self._dialog:
            self._dialog.draw(self._screen)
        pygame.display.flip()

    def _draw_placement_preview(self) -> None:
        mx, my = pygame.mouse.get_pos()
        mass   = self._placing_mass
        r      = _radius_px(mass)

        # Glow + body ghost
        pygame.draw.circle(self._screen, (30, 55, 100), (mx, my), r + 6)
        pygame.draw.circle(self._screen, (100, 160, 255), (mx, my), r)

        # Animated pulsing ring
        pulse = r + 8 + int(4 * abs(math.sin(pygame.time.get_ticks() * 0.004)))
        pygame.draw.circle(self._screen, (80, 140, 255), (mx, my), pulse, 1)

        # Prompt text centred in canvas area (left of sidebar)
        hint = self._small.render(
            "Left-click to place  ·  Esc or Right-click to cancel",
            True, (160, 200, 255),
        )
        hx = (WIDTH - SIDEBAR_W - hint.get_width()) // 2
        self._screen.blit(hint, (hx, HEIGHT - 42 - 28))
