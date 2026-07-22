"""On-screen launch test for Void Breaker (opens the real window).

Launches exactly like `python main.py` (a real onscreen window, top-down camera),
steps ~90 real frames so the window actually renders, then exits cleanly. Confirms
the game opens with no traceback and no missing-asset error in the terminal.

Run:  python tests/onscreen_run.py        Exit 0 = launched + rendered clean.
"""

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "..", "project")
sys.path.insert(0, PROJECT)

from panda3d.core import loadPrcFileData
loadPrcFileData("", "audio-library-name null")   # no audio device needed

import main


def run():
    app = main.VoidBreakerApp()
    d = app.director
    # render ~90 frames of real play, nudging the warrior so movement is exercised
    d.player.set_key("w", True)
    for i in range(90):
        if i == 45:
            d.player.set_key("w", False)
            d.player.set_key("d", True)
        app.taskMgr.step()
    print("onscreen OK: window opened and rendered 90 frames, state=%s" % d.state)
    return True


if __name__ == "__main__":
    try:
        ok = run()
    except Exception:
        traceback.print_exc()
        sys.exit(2)
    sys.exit(0 if ok else 1)
