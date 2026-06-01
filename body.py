from __future__ import annotations

import colorsys
import math
import random
from collections import deque

import numpy as np
import pygame

from constants import SIM_TO_KG, TRAIL_LEN

def _radius_px(sim_mass: float) -> int:
    """Visual radius for a body given its simulation-unit mass.

    Uses a log₁₀ scale anchored to real physical masses via SIM_TO_KG:
      Earth  (6e24 kg) → 5 px
      Sun    (2e30 kg) → 20 px
    """
    kg = sim_mass * SIM_TO_KG
    if kg <= 0:
        return 4
    return max(4, int(2.716 * math.log10(kg) - 62.29))


def _rand_color() -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(random.random(), 0.80, 1.0)
    return int(r * 255), int(g * 255), int(b * 255)


class Body:
    def __init__(
        self,
        x: float,
        y: float,
        mass: float,
        vx: float = 0.0,
        vy: float = 0.0,
    ) -> None:
        self.pos    = np.array([x, y], dtype=np.float64)
        self.vel    = np.array([vx, vy], dtype=np.float64)
        self.acc    = np.zeros(2, dtype=np.float64)
        self.mass   = float(mass)
        self.name   = ""
        self.color  = _rand_color()
        self.trail: deque[tuple[int, int]] = deque(maxlen=TRAIL_LEN)
        self.radius = _radius_px(mass)

    def append_trail(self) -> None:
        self.trail.append((int(self.pos[0]), int(self.pos[1])))

    def draw(self, surf: pygame.Surface) -> None:
        """Draw orbital trail and body with glow onto surf."""
        n = len(self.trail)
        if n > 1:
            for i in range(1, n):
                alpha = (i / n) * 0.65  # fade older trail segments
                c = (
                    max(0, int(self.color[0] * alpha)),
                    max(0, int(self.color[1] * alpha)),
                    max(0, int(self.color[2] * alpha)),
                )
                pygame.draw.line(surf, c, self.trail[i - 1], self.trail[i], 1)

        ix, iy = int(self.pos[0]), int(self.pos[1])
        glow = (
            min(255, int(self.color[0] * 0.35)),
            min(255, int(self.color[1] * 0.35)),
            min(255, int(self.color[2] * 0.35)),
        )
        pygame.draw.circle(surf, glow,       (ix, iy), self.radius + 4)
        pygame.draw.circle(surf, self.color, (ix, iy), self.radius)
