"""Headless full-playthrough smoke test for Void Breaker.

Boots the real app offscreen and drives it through every path on the real task
graph: clear the Collapsing Station's 3 waves under the timer, take an upgrade,
destroy the 4 Void Crystals, take an upgrade, defeat the Void Lord (victory),
restart, force a death, restart, then cycle several resets. Any traceback or a
stuck state machine fails the run.

Run:  python tests/smoke_launch.py        Exit 0 = clean.
"""

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "..", "project")
sys.path.insert(0, PROJECT)

from panda3d.core import loadPrcFileData
loadPrcFileData("", "window-type offscreen")
loadPrcFileData("", "audio-library-name null")
loadPrcFileData("", "clock-mode non-real-time")
loadPrcFileData("", "clock-frame-rate 60")

from panda3d.core import ClockObject
import main


def run():
    app = main.VoidBreakerApp()
    clk = ClockObject.getGlobalClock()
    clk.setMode(ClockObject.MNonRealTime)
    clk.setDt(1.0 / 60.0)
    d = app.director

    def step(n=1):
        for _ in range(int(n)):
            app.taskMgr.step()

    def kill_enemies():
        for e in list(d.enemy_mgr.living()):
            e.take_damage(10 ** 7)

    # ---- Level 0: clear the three waves
    guard = 0
    while d.state == "playing" and d.level.index == 0 and guard < 60:
        kill_enemies()
        step(2)
        guard += 1
    assert d.state == "upgrade", "Station did not complete to the Upgrade Station (state %s)" % d.state
    d.select_upgrade(0)
    assert d.level.index == 1, "Did not advance to the Planet"

    # ---- Level 1: destroy the four crystals
    guard = 0
    while d.state == "playing" and d.level.index == 1 and guard < 60:
        for c in d.level.crystal_mgr.living():
            c.take_damage(10 ** 7)
        kill_enemies()
        step(2)
        guard += 1
    assert d.state == "upgrade", "Planet did not complete (state %s)" % d.state
    d.select_upgrade(0)
    assert d.level.index == 2, "Did not advance to the Void Core"

    # ---- Level 2: defeat the boss
    guard = 0
    while d.state == "playing" and d.level.index == 2 and guard < 60:
        d.level.lord.take_damage(10 ** 7)
        step(2)
        guard += 1
    assert d.state == "victory", "Void Lord was not defeated (state %s)" % d.state

    # ---- restart from victory
    d.restart()
    assert d.state == "playing" and d.level.index == 0, "Restart did not return to level 1"
    step(5)

    # ---- force a death and restart
    d.player.hp = 0
    step(2)
    assert d.state == "dead", "Zero HP did not reach the death screen (state %s)" % d.state
    d.restart()
    assert d.state == "playing" and d.level.index == 0

    # ---- several reset cycles
    for _ in range(5):
        d.start_level(1)
        step(20)
        d.start_level(2)
        step(20)
        d.full_restart()
        step(5)

    print("smoke OK: full playthrough + restart + death + resets clean")
    return True


if __name__ == "__main__":
    try:
        ok = run()
    except Exception:
        traceback.print_exc()
        sys.exit(2)
    sys.exit(0 if ok else 1)
