"""Offscreen screenshot generator for Void Breaker (visual reference).

Renders the three visually distinct levels (blue Station, purple Planet, black /
deep-purple Void Core), the full HUD, a melee swing, a Void Burst, the Corrupted
State tint, the Upgrade Station, and the VOID CONSUMED death screen, saving PNGs
under tests/shots/. Useful for the rubric's visual-distinction check.

Run:  python tests/capture.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "..", "project")
sys.path.insert(0, PROJECT)

from panda3d.core import loadPrcFileData
loadPrcFileData("", "window-type offscreen")
loadPrcFileData("", "audio-library-name null")
loadPrcFileData("", "win-size 1280 720")
loadPrcFileData("", "clock-mode non-real-time")
loadPrcFileData("", "clock-frame-rate 60")

from panda3d.core import ClockObject, Filename
import main

SHOTS = os.path.join(HERE, "shots")


def run():
    if not os.path.isdir(SHOTS):
        os.makedirs(SHOTS)
    app = main.VoidBreakerApp()
    clk = ClockObject.getGlobalClock()
    clk.setMode(ClockObject.MNonRealTime)
    clk.setDt(1.0 / 60.0)
    d = app.director

    def render(n=4):
        for _ in range(int(n)):
            app.taskMgr.step()

    def shot(name):
        app.graphicsEngine.renderFrame()
        path = os.path.join(SHOTS, name + ".png")
        app.win.saveScreenshot(Filename.fromOsSpecific(path))
        print("saved", path)

    # three distinct levels
    for i, name in ((0, "01_collapsing_station"), (1, "02_corrupted_planet"), (2, "03_void_core")):
        d.start_level(i)
        render(6)
        shot(name)

    # full HUD with live values
    d.start_level(0)
    d.gamestate.shards = 12
    d.player.corruption = 45.0
    render(3)
    shot("04_hud")

    # melee swing
    d.enemy_mgr.clear()
    d.enemy_mgr.spawn("drone", d.player.x, d.player.y + 2.0)
    d.player.face_x, d.player.face_y = 0.0, 1.0
    d.player.attack_cd = 0.0
    d.do_attack()
    render(1)
    shot("05_melee_arc")

    # void burst
    d.enemy_mgr.clear()
    for off in (-2, 0, 2):
        d.enemy_mgr.spawn("guardian", d.player.x + off, d.player.y + 2.5)
    d.gamestate.shards = 5
    d.cast(0)
    render(1)
    shot("06_void_burst")

    # corrupted state tint
    d.player.corruption = 100.0
    d.player._enter_corrupted()
    render(2)
    shot("07_corrupted_state")

    # upgrade station
    d.player.exit_corrupted()
    d.enter_upgrade()
    render(2)
    shot("08_upgrade_station")

    # death screen
    d.start_level(0)
    d.gamestate.enemies_killed = 9
    d.gamestate.total_shards = 21
    d.player.hp = 0
    render(2)
    shot("09_void_consumed")

    print("capture done")


if __name__ == "__main__":
    run()
