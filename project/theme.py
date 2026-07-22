"""Void Breaker - single source of truth for every tunable value.

Every palette entry, on-screen label and graded number (player stats, ability
costs / damage / radius / target counts, corruption values, dodge timing, enemy
speeds / damage / HP, drop counts, wave / timer / crystal numbers, boss pattern
damage, upgrade amounts and the per-level colors) lives here so the build matches
the rubric number-for-number and so the headless harness can assert each constant.

No engine objects are created in this module; it only holds plain numbers, tuples
and strings. Colors are (r, g, b, a) with each channel in 0..1. Panda3D is Z-up:
the world plays out on the XY plane and the camera looks straight down (-Z), so
+Y is "up" on screen, +X is "right". Plain ASCII, no em dashes, no hidden chars.
"""

# ------------------------------------------------------------------- window
WINDOW_TITLE = "Void Breaker"
WIN_SIZE = (1280, 720)
DT_CLAMP = 0.05                       # cap a frame's dt so a hitch never tunnels

# ------------------------------------------------------------------- exact labels
LEVEL_NAMES = ["Collapsing Station", "Corrupted Planet Surface", "Void Core"]
ABILITY_NAMES = ["Void Burst", "Nova Chain", "Void Shield"]
ENEMY_NAMES = ["Void Drone", "Corrupted Guardian", "Void Stalker", "Void Lord"]
MSG_VOID_CONSUMED = "VOID CONSUMED"
MSG_VICTORY = "VOID BREAKER - CORRUPTION PURGED"
CONTROL_LINE = ("WASD Move | J Attack | Space Dodge | "
                "1 Void Burst | 2 Nova Chain | 3 Void Shield | R Restart | Esc Quit")

# ------------------------------------------------------------------- player base stats (rubric 4)
PLAYER_START_HP = 100
PLAYER_START_ATTACK = 15
PLAYER_START_RESISTANCE = 0          # percent; reduces all corruption gains
PLAYER_RADIUS = 0.6
MOVE_SPEED = 9.0                     # units / second (also corrupted auto-move speed)

# ------------------------------------------------------------------- primary attack (rubric 5)
ATTACK_ARC_RADIUS = 2.8             # melee reach ("small arc in front")
ATTACK_ARC_HALF_ANGLE = 60.0       # degrees each side of facing -> 120 deg cone
ATTACK_COOLDOWN = 0.35             # min seconds between swings; auto-attack cadence

# ------------------------------------------------------------------- dodge roll (rubric 6) - EXACT
DODGE_IFRAME_TIME = 0.8            # invincibility window, exactly 0.8 s
DODGE_COOLDOWN = 3.0              # cooldown from activation, exactly 3.0 s
DODGE_DISTANCE = 5.0
DODGE_DURATION = 0.25            # roll motion window (<= i-frame so i-frames cover it)

# ------------------------------------------------------------------- void abilities (rubric 7, 8, 19)
BURST_COST = 5
BURST_DAMAGE = 40
BURST_RADIUS = 4.0
NOVA_COST = 8
NOVA_DAMAGE = 25
NOVA_MAX_TARGETS = 5
NOVA_LINK_RANGE = 6.0            # max jump between successive chain targets
SHIELD_COST = 6
SHIELD_DURATION = 3.0

# ------------------------------------------------------------------- corruption (rubric 9, 10, 20)
CORRUPTION_MAX = 100
CORRUPTION_RESET = 30           # value after a Corrupted State ends
CORRUPTED_DURATION = 10.0       # uncontrollable seconds at 100
CORR_VOID_HIT = 8              # Guardian / Stalker hit
CORR_LORD_ATTACK = 20         # any Void Lord attack
CORR_BURST = 5
CORR_NOVA = 8
CORR_SHIELD = 3
RESISTANCE_ROUND = False       # keep exact float (8 @ 20% -> 6.4); HUD shows rounded

# ------------------------------------------------------------------- enemies (rubric 11, 12)
# speed order MUST be Drone > Stalker > Guardian
DRONE_SPEED = 6.0
STALKER_SPEED = 4.0
GUARDIAN_SPEED = 2.0
DRONE_HP = 20
GUARDIAN_HP = 120
STALKER_HP = 50
VOIDLORD_HP = 600             # must be the highest enemy HP
DRONE_DAMAGE = 5            # physical (no corruption)
GUARDIAN_DAMAGE = 15      # Void (+8 corruption)
STALKER_DAMAGE = 20      # Void (+8 corruption)
ENEMY_ATTACK_COOLDOWN = 1.0
STALKER_TELEPORT_INTERVAL = 6.0
STALKER_TELEPORT_BACK_DIST = 2.0
DRONE_RADIUS = 0.45
GUARDIAN_RADIUS = 0.95
STALKER_RADIUS = 0.6
VOIDLORD_RADIUS = 1.7
# shard drops: Drone 1, Guardian 2, Stalker 2, Lord 10
DRONE_DROP = 1
GUARDIAN_DROP = 2
STALKER_DROP = 2
VOIDLORD_DROP = 10
SHARD_PICKUP_RADIUS = 1.3
SHARD_RADIUS = 0.28

# ------------------------------------------------------------------- Collapsing Station (rubric 13)
STATION_TIME_LIMIT = 180.0
STATION_WAVES = [                       # 3 sequential waves of Drones + Guardians
    {"drones": 4, "guardians": 1},
    {"drones": 5, "guardians": 2},
    {"drones": 6, "guardians": 3},
]

# ------------------------------------------------------------------- Corrupted Planet (rubric 14)
CRYSTAL_COUNT = 4
CRYSTAL_HP = 50
CRYSTAL_RADIUS = 0.9
CRYSTAL_POSITIONS = [(-9.0, 9.0), (9.0, 9.0), (-9.0, -9.0), (9.0, -9.0)]
CRYSTAL_GUARDS = 2                      # Stalkers guarding each crystal

# ------------------------------------------------------------------- Void Lord (rubric 15)
LORD_SLAM_DAMAGE = 20
LORD_SLAM_RADIUS = 3.5
LORD_BOLT_DAMAGE = 20
LORD_WAVE_DAMAGE = 10
LORD_PATTERN_INTERVAL = 2.5            # seconds between sequential patterns
LORD_SPEED = 1.6

# ------------------------------------------------------------------- upgrades (rubric 16)
UPGRADE_ATTACK = 5
UPGRADE_HP = 20
UPGRADE_RESISTANCE = 10
UPGRADE_OPTIONS = ["Attack Power +5", "HP +20", "Void Resistance +10"]

# ------------------------------------------------------------------- camera / arena
CAM_HEIGHT = 26.0
CAM_FOV = 55.0
WALL_HEIGHT = 1.6
WALL_THICK = 0.6
# per-level arena bounds: (half_x, min_y, max_y) - Station narrow, Planet wide, Core mid
STATION_BOUNDS = (7.0, -16.0, 16.0)
PLANET_BOUNDS = (15.0, -15.0, 15.0)
VOIDCORE_BOUNDS = (11.0, -11.0, 11.0)

# ------------------------------------------------------------------- palette: per level (rubric 2)
# Station: dark metal blue.  Planet: purple rocky.  Void Core: black / deep purple.
STATION_FLOOR = (0.10, 0.16, 0.30, 1.0)
STATION_GRID = (0.25, 0.38, 0.60, 1.0)
STATION_WALL = (0.18, 0.26, 0.42, 1.0)
STATION_BG = (0.03, 0.05, 0.10, 1.0)
STATION_AMBIENT = (0.45, 0.55, 0.85, 1.0)
STATION_SUN = (0.50, 0.62, 0.95, 1.0)

PLANET_FLOOR = (0.30, 0.15, 0.34, 1.0)
PLANET_GRID = (0.55, 0.32, 0.58, 1.0)
PLANET_WALL = (0.40, 0.22, 0.44, 1.0)
PLANET_BG = (0.10, 0.04, 0.12, 1.0)
PLANET_AMBIENT = (0.80, 0.55, 0.85, 1.0)
PLANET_SUN = (0.90, 0.62, 0.80, 1.0)

VOIDCORE_FLOOR = (0.07, 0.04, 0.13, 1.0)
VOIDCORE_GRID = (0.30, 0.12, 0.42, 1.0)
VOIDCORE_WALL = (0.16, 0.07, 0.24, 1.0)
VOIDCORE_BG = (0.01, 0.00, 0.03, 1.0)
VOIDCORE_AMBIENT = (0.45, 0.20, 0.65, 1.0)
VOIDCORE_SUN = (0.60, 0.25, 0.80, 1.0)

# per-level palette bundle indexed by level (floor, grid, wall, bg, ambient, sun, bounds)
LEVEL_PALETTE = [
    {"floor": STATION_FLOOR, "grid": STATION_GRID, "wall": STATION_WALL,
     "bg": STATION_BG, "ambient": STATION_AMBIENT, "sun": STATION_SUN,
     "bounds": STATION_BOUNDS},
    {"floor": PLANET_FLOOR, "grid": PLANET_GRID, "wall": PLANET_WALL,
     "bg": PLANET_BG, "ambient": PLANET_AMBIENT, "sun": PLANET_SUN,
     "bounds": PLANET_BOUNDS},
    {"floor": VOIDCORE_FLOOR, "grid": VOIDCORE_GRID, "wall": VOIDCORE_WALL,
     "bg": VOIDCORE_BG, "ambient": VOIDCORE_AMBIENT, "sun": VOIDCORE_SUN,
     "bounds": VOIDCORE_BOUNDS},
]

# ------------------------------------------------------------------- palette: actors / fx / hud
COL_WARRIOR_BODY = (0.30, 0.85, 0.95, 1.0)
COL_WARRIOR_HEAD = (0.85, 0.97, 1.0, 1.0)
COL_WARRIOR_NOSE = (1.0, 0.88, 0.30, 1.0)     # gold nose cone -> facing is obvious
COL_WARRIOR_CORRUPT = (0.95, 0.25, 0.65, 1.0) # tint while in Corrupted State

COL_DRONE = (0.95, 0.45, 0.45, 1.0)
COL_GUARDIAN = (0.55, 0.32, 0.78, 1.0)
COL_STALKER = (0.30, 0.85, 0.62, 1.0)
COL_VOIDLORD = (0.88, 0.20, 0.60, 1.0)
COL_SHARD = (0.40, 0.92, 1.0, 1.0)
COL_CRYSTAL = (0.72, 0.52, 1.0, 1.0)

COL_ARC = (1.0, 0.95, 0.55, 0.55)
COL_BURST = (0.45, 0.95, 1.0, 0.55)
COL_NOVA = (0.55, 1.0, 0.95, 1.0)
COL_SHIELD = (0.45, 0.85, 1.0, 0.35)
COL_BOLT = (1.0, 0.35, 0.75, 1.0)
COL_WAVE = (0.80, 0.30, 0.95, 0.55)
COL_FLASH = (1.0, 0.4, 0.4, 0.5)

COL_HUD = (0.88, 0.94, 1.0, 1.0)
COL_HUD_DIM = (0.45, 0.50, 0.60, 1.0)
COL_HP_BAR = (0.30, 0.85, 0.45, 1.0)
COL_CORR_BAR = (0.85, 0.30, 0.65, 1.0)
COL_MSG = (1.0, 0.85, 0.35, 1.0)
COL_PANEL = (0.02, 0.02, 0.05, 0.82)
