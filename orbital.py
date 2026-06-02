"""
Orbital mechanics helpers.

compute_orbital_velocity  — Counter clockwise circular-orbit speed around the dominant body.
make_solar_system         — populate a Simulation with the Sun + 8 planets.
"""

from __future__ import annotations

import math

from body import Body
from constants import G, SOFTENING
from simulation import Simulation


def compute_orbital_velocity(
    pos: tuple[int, int], bodies: list[Body]
) -> tuple[float, float]:
    """
    Return the Counter clockwise circular-orbit velocity for a body placed at pos,
    orbiting around the most massive body in the simulation.

    Uses the softening-corrected formula that matches the actual force law,
    so newly placed bodies immediately follow circular orbits.
    """
    if not bodies:
        return 0.0, 0.0

    anchor = max(bodies, key=lambda b: b.mass)

    dx = pos[0] - anchor.pos[0]
    dy = pos[1] - anchor.pos[1]
    r  = math.hypot(dx, dy)
    if r < 1:
        return 0.0, 0.0


    GM = G * anchor.mass
    v  = math.sqrt(GM * r ** 2 / (r ** 2 + SOFTENING ** 2) ** 1.5)

    angle = math.atan2(dy, dx)
    # CCW tangent in y-down screen space: (+sin θ, −cos θ)
    return math.sin(angle) * v, -math.cos(angle) * v


def make_solar_system(sim: Simulation, cx: float, cy: float) -> None:
    """
    Add the Sun and 8 planets to sim in stable counter-clockwise orbits.

    Physics masses use real Solar System values in M_E units.
    Orbital radii are scaled for visual clarity (not AU scale).
    Visual radii and colours are set independently so they look
    planet-appropriate on the 1024-pixel canvas.
    """
    M_SUN = 333_000.0   # real solar mass in M_E (1 M_Sun ≈ 333 000 M_E)
    GM    = G * M_SUN

    sun        = Body(cx, cy, M_SUN)
    sun.name   = "Sun"
    sun.color  = (255, 215, 50)
    sun.radius = 20
    sim.add(sun)

    # (name, mass_M_E, orbit_radius_px, colour_rgb, visual_radius_px)
    # Masses are real Solar System values in Earth masses.
    planets = [
        ("Mercury",   0.0553,  55,  (170, 160, 150),  4),
        ("Venus",     0.815,   82,  (220, 185, 100),  5),
        ("Earth",     1.0,    110,  ( 60, 130, 220),  5),
        ("Mars",      0.107,  150,  (205,  80,  45),  4),
        ("Jupiter", 317.8,    215,  (200, 150,  80),  9),
        ("Saturn",   95.2,    270,  (220, 195, 130),  7),
        ("Uranus",   14.5,    315,  (100, 210, 220),  6),
        ("Neptune",  17.1,    345,  ( 50, 100, 220),  6),
    ]

    n = len(planets)
    for i, (name, mass, r, color, rad) in enumerate(planets):
        angle = 2.0 * math.pi * i / n
        x     = cx + r * math.cos(angle)
        y     = cy + r * math.sin(angle)

        # Softening-corrected speed: centripetal acc = GM·r / (r²+ε²)^(3/2)
        v  = math.sqrt(GM * r ** 2 / (r ** 2 + SOFTENING ** 2) ** 1.5)
        vx =  math.sin(angle) * v   # CCW tangent (y-down screen space)
        vy = -math.cos(angle) * v

        body        = Body(x, y, mass, vx, vy)
        body.name   = name
        body.color  = color
        body.radius = rad
        sim.add(body)  # sim.add calls _rebalance_momentum internally
