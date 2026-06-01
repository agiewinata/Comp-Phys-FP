from __future__ import annotations

import math

import numpy as np
import pygame

from body import Body, _radius_px
from constants import DT, G, SOFTENING


# ── module-level physics helpers (shared with euler_tracker) ─────────────────

def _compute_acc(pos: np.ndarray, mass: np.ndarray) -> np.ndarray:
    """Vectorised gravitational acceleration (n, 2) for all n bodies."""
    diff = pos[np.newaxis, :, :] - pos[:, np.newaxis, :]     # (n, n, 2)
    r2   = diff[..., 0]**2 + diff[..., 1]**2 + SOFTENING**2  # (n, n)
    r3   = r2**1.5
    return G * np.sum(
        mass[np.newaxis, :, np.newaxis] * diff / r3[..., np.newaxis],
        axis=1,
    )


def _gravity_total_energy(pos: np.ndarray, vel: np.ndarray, mass: np.ndarray) -> float:
    """Total mechanical energy (KE + softened PE) for n bodies.

    Uses the same softened potential as _compute_acc so that the leapfrog
    integrator's shadow Hamiltonian matches this function to O(dt²).
    """
    ke   = float(0.5 * np.sum(mass * (vel[:, 0]**2 + vel[:, 1]**2)))
    n    = len(pos)
    if n < 2:
        return ke
    diff = pos[np.newaxis, :, :] - pos[:, np.newaxis, :]
    r    = np.sqrt(diff[..., 0]**2 + diff[..., 1]**2 + SOFTENING**2)
    np.fill_diagonal(r, np.inf)
    pe = float(-0.5 * G * np.sum(mass[:, np.newaxis] * mass[np.newaxis, :] / r))
    return ke + pe


# ─────────────────────────────────────────────────────────────────────────────

class Simulation:
    def __init__(self) -> None:
        self.bodies: list[Body] = []

        # Conservation-tracking references — reset whenever body count changes
        self._E0: float | None = None
        self._L0: float | None = None
        self._E_current: float | None = None
        self._L_current: float | None = None
        self._ref_dirty = True

    def add(self, body: Body) -> None:
        self.bodies.append(body)
        self._rebalance_momentum()
        self._ref_dirty = True

    def _rebalance_momentum(self) -> None:
        """Subtract the centre-of-mass velocity so the CoM stays stationary.

        Called after every body addition so a newly placed body's momentum
        doesn't cause the whole system to drift.
        """
        if not self.bodies:
            return
        total_m  = sum(b.mass for b in self.bodies)
        total_px = sum(b.mass * b.vel[0] for b in self.bodies)
        total_py = sum(b.mass * b.vel[1] for b in self.bodies)
        vcm_x = total_px / total_m
        vcm_y = total_py / total_m
        for b in self.bodies:
            b.vel[0] -= vcm_x
            b.vel[1] -= vcm_y

    def remove(self, idx: int) -> None:
        self.bodies.pop(idx)
        self._ref_dirty = True

    def clear(self) -> None:
        self.bodies.clear()
        self._E0 = self._L0 = self._E_current = self._L_current = None
        self._ref_dirty = True

    def nearest(self, mx: float, my: float, threshold: float = 40) -> int | None:
        best_idx  = None
        best_dist = threshold
        for i, b in enumerate(self.bodies):
            d = float(np.hypot(b.pos[0] - mx, b.pos[1] - my))
            if d < best_dist:
                best_dist = d
                best_idx  = i
        return best_idx

    def step(self) -> None:
        n = len(self.bodies)
        if n == 0:
            return

        pos  = np.array([b.pos  for b in self.bodies])  # (n, 2)
        vel  = np.array([b.vel  for b in self.bodies])  # (n, 2)
        mass = np.array([b.mass for b in self.bodies])  # (n,)

        # Velocity Verlet (leapfrog): symplectic integrator.
        # Conserves a shadow Hamiltonian H̃ = H + O(dt²), so energy oscillates
        # with bounded amplitude rather than drifting linearly as Euler does.
        acc0     = _compute_acc(pos, mass)
        vel_half = vel + 0.5 * acc0 * DT
        pos_new  = pos + vel_half * DT
        acc_new  = _compute_acc(pos_new, mass)
        vel_new  = vel_half + 0.5 * acc_new * DT

        for i, b in enumerate(self.bodies):
            b.acc    = acc_new[i]
            b.pos[:] = pos_new[i]
            b.vel[:] = vel_new[i]
            b.append_trail()

        self._resolve_collisions()

        if self.bodies:
            E = self._total_energy()
            L = self._angular_momentum()
            if self._ref_dirty:
                self._E0, self._L0 = E, L
                self._ref_dirty = False
            self._E_current = E
            self._L_current = L

    def _total_energy(self) -> float:
        pos  = np.array([b.pos  for b in self.bodies])
        vel  = np.array([b.vel  for b in self.bodies])
        mass = np.array([b.mass for b in self.bodies])
        return _gravity_total_energy(pos, vel, mass)

    def _angular_momentum(self) -> float:
        """Total z-component of angular momentum: L = sum m(x vy - y vx).

        Exactly conserved by any central-force symplectic integrator (Noether's
        theorem applied to the discrete equations of motion).
        """
        return float(sum(
            b.mass * (b.pos[0] * b.vel[1] - b.pos[1] * b.vel[0])
            for b in self.bodies
        ))

    def conservation_stats(self) -> tuple[float, float, float, float] | None:
        """Return (E, dE_pct, L, dL_pct) relative to reference, or None."""
        if self._E0 is None or self._E_current is None:
            return None
        E  = self._E_current
        L  = self._L_current
        dE = (E - self._E0) / abs(self._E0) * 100.0 if self._E0 != 0.0 else 0.0
        dL = (L - self._L0) / abs(self._L0) * 100.0 if self._L0 != 0.0 else 0.0
        return E, dE, L, dL

    def _resolve_collisions(self) -> None:
        n = len(self.bodies)
        if n < 2:
            return

        pos   = np.array([b.pos    for b in self.bodies])
        radii = np.array([b.radius for b in self.bodies], dtype=np.float64)

        diff  = pos[:, np.newaxis, :] - pos[np.newaxis, :, :]
        dist  = np.sqrt(diff[..., 0]**2 + diff[..., 1]**2)
        limit = radii[:, np.newaxis] + radii[np.newaxis, :]

        pairs = np.argwhere(np.triu(dist < limit, k=1))
        if len(pairs) == 0:
            return

        merged = set()

        for i, j in pairs:
            i, j = int(i), int(j)
            if i in merged or j in merged:
                continue

            b1, b2  = self.bodies[i], self.bodies[j]
            m1, m2  = b1.mass, b2.mass
            m_total = m1 + m2

            pos_com = (m1 * b1.pos + m2 * b2.pos) / m_total
            v_com   = (m1 * b1.vel + m2 * b2.vel) / m_total

            v_rel     = float(np.linalg.norm(b1.vel - b2.vel))
            r_contact = max(float(b1.radius + b2.radius), 1.0)
            v_esc     = math.sqrt(2.0 * G * m_total / r_contact)

            # Simplified Leinhardt & Stewart catastrophic disruption criterion.
            # f_retain = 1 - Q_R/Q*_RD where Q_R = (1/2) mu_sym v_rel^2 is the
            # specific impact KE and Q*_RD = v_esc^2/4 is the disruption threshold
            # (half the specific gravitational binding energy of the merged body).
            mu_sym   = (m1 * m2) / (m_total ** 2)
            xi       = (v_rel / v_esc) ** 2 if v_esc > 0.0 else 0.0
            f_retain = max(0.1, 1.0 - 2.0 * mu_sym * xi)
            m_lr     = f_retain * m_total

            if m1 >= m2:
                primary, secondary_i = b1, j
            else:
                primary, secondary_i = b2, i

            primary.pos[:] = pos_com
            primary.vel[:] = v_com
            primary.mass   = m_lr
            primary.radius = _radius_px(m_lr)
            merged.add(secondary_i)

        if merged:
            self.bodies[:] = [b for k, b in enumerate(self.bodies) if k not in merged]
            self._ref_dirty = True

    def draw(self, surf: pygame.Surface) -> None:
        for b in self.bodies:
            b.draw(surf)