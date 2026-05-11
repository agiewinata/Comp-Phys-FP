"""
Orbital mechanics helpers.

compute_orbital_velocity  — CCW circular-orbit speed around the dominant body.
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
    Return the CCW circular-orbit velocity for a body placed at pos,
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

    Physics masses are scaled so Hill spheres don't overlap (Sun/Jupiter ≈ 1250:1,
    close to the real 1048:1). Visual radii and colours are set independently of
    physics mass so they look planet-appropriate on screen.
    """
    M_SUN = 250.0
    GM    = G * M_SUN

    sun        = Body(cx, cy, M_SUN)
    sun.name   = "Sun"
    sun.color  = (255, 215, 50)
    sun.radius = 20
    sim.add(sun)

    # (name, physics_mass, orbit_radius_px, colour_rgb, visual_radius_px)
    planets = [
        ("Mercury",  0.002,  55,  (170, 160, 150),  4),
        ("Venus",    0.005,  82,  (220, 185, 100),  5),
        ("Earth",    0.005, 110,  ( 60, 130, 220),  5),
        ("Mars",     0.002, 150,  (205,  80,  45),  4),
        ("Jupiter",  0.200, 215,  (200, 150,  80),  9),
        ("Saturn",   0.150, 270,  (220, 195, 130),  7),
        ("Uranus",   0.080, 315,  (100, 210, 220),  6),
        ("Neptune",  0.080, 345,  ( 50, 100, 220),  6),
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
        sim.add(body)

    # Zero net momentum so the centre of mass stays fixed on screen
    total_m  = sum(b.mass for b in sim.bodies)
    total_px = sum(b.mass * b.vel[0] for b in sim.bodies)
    total_py = sum(b.mass * b.vel[1] for b in sim.bodies)
    for b in sim.bodies:
        b.vel[0] -= total_px / total_m
        b.vel[1] -= total_py / total_m
