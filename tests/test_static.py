"""Static source checks for Void Breaker (no window needed).

Reads project/*.py and the root files as text and confirms: asset-free generation,
procedural geometry, the exact graded strings, every graded numeric constant, no em
dashes anywhere (this task has no load-bearing em-dash strings), no other hidden /
invisible characters, a single update task, the bound controls, frame-rate-
independent logic (only main reads the clock), and the exact Config.prc /
requirements.txt values plus README coverage.

Run:  python tests/test_static.py       Exit 0 = all passed.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "..", "project")
sys.path.insert(0, PROJECT)

PY_FILES = ["theme.py", "geom.py", "gamestate.py", "pickups.py", "vfx.py",
            "player.py", "abilities.py", "enemies.py", "crystal.py", "levels.py",
            "upgrade.py", "hud.py", "game.py", "main.py"]

LOGIC_FILES = ["gamestate.py", "pickups.py", "vfx.py", "player.py", "abilities.py",
               "enemies.py", "crystal.py", "levels.py", "upgrade.py", "game.py"]

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS" if ok else "FAIL") + "  " + label + (("   [" + str(detail) + "]") if detail else ""))


def read(name):
    with open(os.path.join(PROJECT, name), "r", encoding="utf-8") as fh:
        return fh.read()


SRC = {name: read(name) for name in PY_FILES}
ALL_SRC = "\n".join(SRC.values())

# ------------------------------------------------------------- asset-free
banned = [r"loadModel\s*\(", r"loadTexture\s*\(", r"loadSfx\s*\(",
          r"loadMusic\s*\(", r"loadFont\s*\(", r"OnscreenImage",
          r"\.egg\b", r"\.bam\b", r"\.png\b", r"\.jpg\b", r"\.wav\b",
          r"\.ogg\b", r"\.ttf\b", r"\.mp3\b", r"\.glb\b", r"\.gltf\b"]
hits = sorted({b for b in banned if re.search(b, ALL_SRC)})
check("No external asset / media loads", not hits, "found: " + ", ".join(hits) if hits else "none")

check("No audio code (scope excludes audio)",
      not re.search(r"loadSfx|loadMusic|AudioManager|base\.sfx|base\.music", ALL_SRC))

# ------------------------------------------------------------- procedural geometry
check("Procedural geometry primitives present in geom.py",
      "GeomVertexData" in SRC["geom.py"] and "GeomTriangles" in SRC["geom.py"]
      and "LineSegs" in SRC["geom.py"])

# ------------------------------------------------------------- exact strings
import theme as T

check("Window title exact", T.WINDOW_TITLE == "Void Breaker", repr(T.WINDOW_TITLE))
check("Level names exact + order",
      T.LEVEL_NAMES == ["Collapsing Station", "Corrupted Planet Surface", "Void Core"])
check("Ability names exact",
      T.ABILITY_NAMES == ["Void Burst", "Nova Chain", "Void Shield"])
check("Enemy names exact",
      T.ENEMY_NAMES == ["Void Drone", "Corrupted Guardian", "Void Stalker", "Void Lord"])
check("VOID CONSUMED string exact", T.MSG_VOID_CONSUMED == "VOID CONSUMED", repr(T.MSG_VOID_CONSUMED))
check("Upgrade options exact",
      T.UPGRADE_OPTIONS == ["Attack Power +5", "HP +20", "Void Resistance +10"])

# ------------------------------------------------------------- graded numeric constants
nums = {
    "PLAYER_START_HP": 100, "PLAYER_START_ATTACK": 15, "PLAYER_START_RESISTANCE": 0,
    "DODGE_IFRAME_TIME": 0.8, "DODGE_COOLDOWN": 3.0,
    "BURST_COST": 5, "BURST_DAMAGE": 40, "BURST_RADIUS": 4.0,
    "NOVA_COST": 8, "NOVA_DAMAGE": 25, "NOVA_MAX_TARGETS": 5,
    "SHIELD_COST": 6, "SHIELD_DURATION": 3.0,
    "CORRUPTION_MAX": 100, "CORRUPTION_RESET": 30, "CORRUPTED_DURATION": 10.0,
    "CORR_VOID_HIT": 8, "CORR_LORD_ATTACK": 20, "CORR_BURST": 5, "CORR_NOVA": 8, "CORR_SHIELD": 3,
    "DRONE_DAMAGE": 5, "GUARDIAN_DAMAGE": 15, "STALKER_DAMAGE": 20,
    "STALKER_TELEPORT_INTERVAL": 6.0,
    "DRONE_DROP": 1, "GUARDIAN_DROP": 2, "STALKER_DROP": 2, "VOIDLORD_DROP": 10,
    "STATION_TIME_LIMIT": 180.0, "CRYSTAL_COUNT": 4, "CRYSTAL_HP": 50,
    "LORD_BOLT_DAMAGE": 20, "LORD_WAVE_DAMAGE": 10, "LORD_SLAM_DAMAGE": 20,
    "UPGRADE_ATTACK": 5, "UPGRADE_HP": 20, "UPGRADE_RESISTANCE": 10,
}
bad = ["{}={}!={}".format(k, getattr(T, k), v) for k, v in nums.items() if getattr(T, k) != v]
check("All graded numeric constants match the prompt", not bad, "; ".join(bad))
check("Speed order Drone > Stalker > Guardian",
      T.DRONE_SPEED > T.STALKER_SPEED > T.GUARDIAN_SPEED,
      (T.DRONE_SPEED, T.STALKER_SPEED, T.GUARDIAN_SPEED))
check("Void Lord HP is the highest enemy HP",
      T.VOIDLORD_HP > max(T.GUARDIAN_HP, T.STALKER_HP, T.DRONE_HP), T.VOIDLORD_HP)
check("Station has exactly 3 waves of Drones + Guardians",
      len(T.STATION_WAVES) == 3 and all(set(w) == {"drones", "guardians"} for w in T.STATION_WAVES))
check("Four crystal positions defined", len(T.CRYSTAL_POSITIONS) == T.CRYSTAL_COUNT == 4)

# ------------------------------------------------------------- em dash + hidden chars
EM = "\u2014"
em_counts = {n: SRC[n].count(EM) for n in PY_FILES}
check("No em dashes in any source file (none are load-bearing here)",
      all(c == 0 for c in em_counts.values()),
      ", ".join("{}:{}".format(n, c) for n, c in em_counts.items() if c))
hidden = {"\u200b": "zero-width space", "\u00a0": "nbsp", "\u00ad": "soft hyphen",
          "\u200d": "zwj", "\ufeff": "bom", "\u2013": "en dash"}
found_hidden = [name for ch, name in hidden.items() if ch in ALL_SRC]
check("No hidden / invisible characters in source", not found_hidden, ", ".join(found_hidden))

# ------------------------------------------------------------- single update task / bind-once
main_src = SRC["main.py"]
check("Exactly one taskMgr.add in main.py", main_src.count("taskMgr.add(") == 1)
check("main.py binds WASD movement", 'for key in ("w", "a", "s", "d")' in main_src)
for binding in ('"j"', '"mouse1"', '"space"', '"1"', '"2"', '"3"', '"r"', '"escape"'):
    check("main.py binds {}".format(binding), "self.accept({}".format(binding) in main_src)

# ------------------------------------------------------------- frame-rate independence
clock_in_logic = {n: ("getDt(" in SRC[n] or "getGlobalClock(" in SRC[n]) for n in LOGIC_FILES}
check("Logic modules never read the clock (dt is injected)",
      not any(clock_in_logic.values()),
      ", ".join(n for n, v in clock_in_logic.items() if v))
check("Only main.py reads the global clock", "getDt(" in main_src)

# ------------------------------------------------------------- Config.prc
prc = read("Config.prc")
check("Config.prc has exact window-title", "window-title Void Breaker" in prc)
check("Config.prc has win-size 1280 720", "win-size 1280 720" in prc)
check("Config.prc has audio-library-name null", "audio-library-name null" in prc)

# ------------------------------------------------------------- requirements.txt
req = [r for r in read("requirements.txt").splitlines() if r.strip() and not r.strip().startswith("#")]
check("requirements.txt is exactly panda3d>=1.10.13", req == ["panda3d>=1.10.13"], repr(req))

# ------------------------------------------------------------- README coverage
readme = read("README.md").lower()
need = ["python main.py", "1.10.16", "100", "15 attack", "dodge", "0.8", "3 s",
        "void burst", "nova chain", "void shield", "5 shards", "8 shards", "6 shards",
        "corruption", "resistance", "6.4", "drone", "guardian", "stalker", "void lord",
        "collapsing station", "corrupted planet", "void core", "180 s", "50 hp",
        "void consumed", "restart", "external runtime assets", "stability", "esc"]
missing = [w for w in need if w not in readme]
check("README documents the required topics", not missing, "missing: " + ", ".join(missing))

# ------------------------------------------------------------- summary
passed = sum(1 for r in RESULTS if r)
total = len(RESULTS)
print("\n{} / {} static checks passed".format(passed, total))
sys.exit(0 if passed == total else 1)
