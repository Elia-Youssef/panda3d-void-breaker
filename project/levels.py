"""Void Breaker - the three dying-star-system levels.

Each level builds its own scenery (distinct floor color, grid, walls and per-level
ambient + directional lighting) under one removable root, and owns its objective:

  0 Collapsing Station       - clear 3 sequential waves of Drones + Guardians under
                               a 180 s countdown; running out of time fails the run.
  1 Corrupted Planet Surface - destroy 4 Stalker-guarded Void Crystals (50 HP each).
  2 Void Core                - defeat the Void Lord boss.

Completing a level sets self.complete; the Station's timeout sets self.failed. The
GameDirector reads those flags to advance or end the run. Enemies are spawned into
the director's shared EnemyManager so teardown stays in one place.
"""

import random

from panda3d.core import AmbientLight, DirectionalLight

import theme as T
import geom
from crystal import CrystalManager


class LevelBase:
    def __init__(self, director, index):
        self.director = director
        self.index = index
        self.app = director.app
        self.enemy_mgr = director.enemy_mgr
        pal = T.LEVEL_PALETTE[index]
        self.half_x, self.min_y, self.max_y = pal["bounds"]
        self.complete = False
        self.failed = False
        self.crystal_mgr = None

        self.root = self.app.render.attachNewNode("level-root")
        self.light_nps = []
        self._build_scenery(pal)

    # --------------------------------------------------------------- scenery
    def _build_scenery(self, pal):
        floor = geom.make_floor("floor", self.half_x, self.min_y, self.max_y, pal["floor"])
        floor.reparentTo(self.root)
        grid = geom.make_grid("grid", self.half_x, self.min_y, self.max_y, pal["grid"], 2.0)
        grid.reparentTo(self.root)
        grid.setLightOff()
        walls = geom.make_walls("walls", self.half_x, self.min_y, self.max_y,
                                T.WALL_HEIGHT, T.WALL_THICK, pal["wall"])
        walls.reparentTo(self.root)
        self.app.setBackgroundColor(*pal["bg"])

        amb = AmbientLight("amb")
        amb.setColor(pal["ambient"])
        amb_np = self.root.attachNewNode(amb)
        self.app.render.setLight(amb_np)
        sun = DirectionalLight("sun")
        sun.setColor(pal["sun"])
        sun_np = self.root.attachNewNode(sun)
        sun_np.setHpr(-35, -60, 0)
        self.app.render.setLight(sun_np)
        self.light_nps = [amb_np, sun_np]

    # --------------------------------------------------------------- helpers
    def player_spawn(self):
        return (0.0, self.min_y + 2.5)

    def _rand_point(self, margin=2.0, min_from_center=5.0):
        for _ in range(40):
            x = random.uniform(-self.half_x + margin, self.half_x - margin)
            y = random.uniform(self.min_y + margin, self.max_y - margin)
            if (x * x + y * y) >= min_from_center * min_from_center:
                return x, y
        return self.half_x - margin, self.max_y - margin

    def targets(self):
        """Melee-arc targets: living enemies plus living crystals."""
        ts = list(self.enemy_mgr.living())
        if self.crystal_mgr is not None:
            ts.extend(self.crystal_mgr.living())
        return ts

    def objective_text(self):
        return ""

    def update(self, dt):
        pass

    def teardown(self):
        for np in self.light_nps:
            self.app.render.clearLight(np)
            np.removeNode()
        self.light_nps = []
        if self.crystal_mgr is not None:
            self.crystal_mgr.clear()
            self.crystal_mgr = None
        if self.root is not None:
            self.root.removeNode()
            self.root = None


class StationLevel(LevelBase):
    def __init__(self, director, index):
        super().__init__(director, index)
        self.time_left = T.STATION_TIME_LIMIT
        self.wave_index = 0
        self.spawn_wave(0)

    def spawn_wave(self, i):
        cfg = T.STATION_WAVES[i]
        for _ in range(cfg["drones"]):
            x, y = self._rand_point()
            self.enemy_mgr.spawn("drone", x, y)
        for _ in range(cfg["guardians"]):
            x, y = self._rand_point()
            self.enemy_mgr.spawn("guardian", x, y)

    def objective_text(self):
        return "Clear waves  {}/{}   Time {}s".format(
            self.wave_index + 1, len(T.STATION_WAVES), int(self.time_left + 0.999))

    def update(self, dt):
        if self.complete or self.failed:
            return
        self.time_left -= dt
        if self.time_left <= 0.0:
            self.time_left = 0.0
            self.failed = True
            return
        if self.enemy_mgr.all_dead():
            if self.wave_index < len(T.STATION_WAVES) - 1:
                self.wave_index += 1
                self.spawn_wave(self.wave_index)
            else:
                self.complete = True


class PlanetLevel(LevelBase):
    def __init__(self, director, index):
        super().__init__(director, index)
        self.crystal_mgr = CrystalManager(self.root)
        self.crystal_mgr.spawn_all(T.CRYSTAL_POSITIONS)
        for cx, cy in T.CRYSTAL_POSITIONS:
            for _ in range(T.CRYSTAL_GUARDS):
                ox = random.uniform(-2.0, 2.0)
                oy = random.uniform(-2.0, 2.0)
                self.enemy_mgr.spawn("stalker", cx + ox, cy + oy)

    def player_spawn(self):
        return (0.0, 0.0)

    def objective_text(self):
        return "Void Crystals  {}/{}".format(
            self.crystal_mgr.destroyed_count(), T.CRYSTAL_COUNT)

    def update(self, dt):
        if self.complete:
            return
        self.crystal_mgr.update(dt)
        if self.crystal_mgr.all_destroyed():
            self.complete = True


class VoidCoreLevel(LevelBase):
    def __init__(self, director, index):
        super().__init__(director, index)
        self.lord = self.enemy_mgr.spawn("lord", 0.0, self.max_y * 0.55)

    def objective_text(self):
        hp = self.lord.hp if self.lord.alive else 0
        return "Defeat the Void Lord   Boss HP {}/{}".format(hp, T.VOIDLORD_HP)

    def update(self, dt):
        if self.complete:
            return
        if not self.lord.alive:
            self.complete = True


def make_level(director, index):
    return (StationLevel, PlanetLevel, VoidCoreLevel)[index](director, index)
