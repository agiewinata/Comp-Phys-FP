# ── Unit system ───────────────────────────────────────────────────────────────
# This simulator uses a non-dimensionalised unit system chosen for visual
# stability on a ~1000-pixel canvas:
#
#   Mass:   1 sim unit = 1 M_E  (Earth mass, 5.972e24 kg)
#           Displayed in M_E or M☉ for readability; physics uses sim units.
#
#   Length: 1 sim unit = 1 pixel (no separate length conversion)
#
#   Time:   1 sim step = DT = 0.1 (dimensionless); FPS = 60 gives smooth motion.
#
#   G:      Set to 500 sim-units so that a 250 M_E "Sun" at screen centre
#           produces stable orbits at 50–350 px radius with DT = 0.1.
#           Derived from: v_circ² = GM/r  →  G = v²r/M, targeting ~2–5 px/step
#           orbital speed at r ≈ 100 px with M_Sun = 250.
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


# ── Unit derivation ───────────────────────────────────────────────────────────
# Earth orbit:  r_E = 110 px,  v_E = sqrt(GM * r_E² / (r_E²+ε²)^(3/2))
#               T_E = 2π(r_E²+ε²)^(3/4) / sqrt(GM) ≈ 205.8 steps   (at DT=0.1)
#               Real T_E = 365.25 days  →  1 step ≈ 1.77 days
# Length:       1 AU = 1.496×10⁸ km = 110 px  →  1 px ≈ 1.36×10⁶ km ≈ 1/110 AU
# ─────────────────────────────────────────────────────────────────────────────
G         = 500.0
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
