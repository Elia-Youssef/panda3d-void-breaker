"""Void Breaker - a top-down cosmic-horror action RPG (Panda3D).

Launch:  python main.py

A Void Breaker warrior clears three dying-star-system levels (the Collapsing
Station, the Corrupted Planet Surface, and the Void Core), fighting four enemy
types, spending Void Shards on three abilities while managing a Corruption risk
meter, choosing a free upgrade between levels, and facing a Void Lord boss, behind
a persistent HUD with a death / restart screen. Every visual is generated from
Panda3D primitives and built-in text; no external models, textures, sounds, fonts
or images are loaded.

Controls:
    WASD     move (top-down)
    J / LMB  primary melee attack (a front arc, hits all enemies in range)
    Space    dodge roll (0.8 s i-frames, 3 s cooldown)
    1 / 2 / 3  Void Burst / Nova Chain / Void Shield  (or pick an upgrade)
    R        restart from the death / victory screen
    Esc      quit

Module layout (leaf-first): theme -> geom -> gamestate -> pickups -> vfx ->
player -> abilities -> enemies -> crystal -> levels -> upgrade -> hud -> game ->
main. The simulation is driven by an injected dt so it is frame-rate independent
and headless-testable.
"""

import os

from panda3d.core import (
    loadPrcFile, Filename, ConfigVariableString, ClockObject,
)

# Load Config.prc (title / size / null audio) before the window opens.
_HERE = os.path.dirname(os.path.abspath(__file__))
_PRC = os.path.join(_HERE, "Config.prc")
if os.path.exists(_PRC):
    loadPrcFile(Filename.fromOsSpecific(_PRC))

from direct.showbase.ShowBase import ShowBase

import theme as T
from game import GameDirector


def _is_headless():
    return ConfigVariableString("window-type", "onscreen").getValue() == "offscreen"


class VoidBreakerApp(ShowBase):
    def __init__(self):
        super().__init__()
        self.headless = _is_headless()

        self.disableMouse()                       # fixed top-down camera, no mouse drive
        self.camLens.setFov(T.CAM_FOV)
        self.camLens.setNear(0.1)
        self.camLens.setFar(400)
        self.render.setShaderAuto()               # per-level ambient + directional lighting
        self.setBackgroundColor(*T.STATION_BG)

        self.director = GameDirector(self)
        self._bind_inputs()

        self.clock = ClockObject.getGlobalClock()
        self.taskMgr.add(self._update, "void-update")

    # --------------------------------------------------------------- input (bound once)
    def _bind_inputs(self):
        d = self.director
        for key in ("w", "a", "s", "d"):
            self.accept(key, d.player.set_key, [key, True])
            self.accept(key + "-up", d.player.set_key, [key, False])
        self.accept("j", d.do_attack)
        self.accept("mouse1", d.do_attack)
        self.accept("space", d.do_dodge)
        self.accept("1", d.key_number, [0])
        self.accept("2", d.key_number, [1])
        self.accept("3", d.key_number, [2])
        self.accept("r", d.restart)
        self.accept("escape", self.userExit)

    # --------------------------------------------------------------- frame
    def _update(self, task):
        dt = self.clock.getDt()
        if dt > T.DT_CLAMP:
            dt = T.DT_CLAMP
        self.director.update(dt)
        return task.cont


def main():
    VoidBreakerApp().run()


if __name__ == "__main__":
    main()
