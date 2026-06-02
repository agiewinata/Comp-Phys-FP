# ── Unit system ───────────────────────────────────────────────────────────────
# This simulator uses pixel-scale distances with real Solar System mass ratios:
#
#   Mass:   1 sim unit = 1 M_E  (Earth mass, 5.972e24 kg)
#           Sun = 333 000 M_E, Earth = 1 M_E, Jupiter = 317.8 M_E — real ratios.
#           Displayed in M_E or M☉ for readability; physics uses sim units.
#
#   Length: 1 sim unit = 1 pixel.  Orbital radii are chosen for visual clarity
#           (not AU scale), so 1 AU ≈ 110 px.
#
#   Time:   1 sim step = DT = 0.1 (dimensionless); FPS = 60 gives smooth motion.
#           Earth's orbital period ≈ 206 steps ≈ 1.77 days/step.
#
#   G:      0.375 sim-units — chosen so G × M_Sun = 0.375 × 333 000 ≈ 125 000,
#           matching the old G × M_Sun = 500 × 250 = 125 000. This preserves
#           orbital speeds and visual stability while using real mass ratios.
#           Derived from: G_new = G_old × M_old / M_new = 500 × 250 / 333 000.
#
#   SOFTENING: 8 px prevents the force singularity when bodies overlap and
#              keeps the energy well-defined during close encounters.
# ─────────────────────────────────────────────────────────────────────────────

WIDTH, HEIGHT = 1024, 640
SIDEBAR_W = 160
FPS = 60

# Mass unit conversion (1 sim unit == 1 M_E; input and display in Earth masses)
M_SUN_KG   = 1.989e30            # kg — one solar mass
M_EARTH_KG = 5.972e24            # kg — one Earth mass
SIM_TO_KG  = M_EARTH_KG          # kg per simulation mass unit

def fmt_mass(sim_mass: float) -> str:
    """Human-readable mass string using M☉ or M_E depending on scale."""
    kg = sim_mass * SIM_TO_KG
    solar = kg / M_SUN_KG
    if solar >= 0.01:                        # >= 1% solar mass → show in M☉
        return f"{solar:.3f} M☉"
    earth = kg / M_EARTH_KG
    if earth >= 100:
        return f"{earth:.0f} M_E"
    if earth >= 1:
        return f"{earth:.1f} M_E"
    return f"{earth:.3f} M_E"


G         = 0.375
SOFTENING = 8.0
DT        = 0.1
TRAIL_LEN = 350

BG        = (  5,   5,  15)
PANEL_BG  = ( 18,  18,  32)
ACCENT    = ( 80, 140, 255)
WHITE     = (240, 240, 255)
GRAY      = (130, 130, 160)
RED_COL   = (220,  70,  70)
GREEN_COL = ( 70, 210, 110)
