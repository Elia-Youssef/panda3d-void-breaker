"""Void Breaker - the heads-up display and overlay panels.

A persistent HUD (created once, update-only) shows everything the player needs:
an HP bar, the Corruption meter, the current Shard count, the dodge cooldown, the
level name, the live objective with progress, and the cost of all three Void
abilities (dimmed when unaffordable). A single overlay panel is reused for the
VOID CONSUMED death screen, the Upgrade Station, and the victory screen. All UI
lives in aspect2d / 2D space and is unaffected by the per-level 3D lighting.
"""

from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectWaitBar
from panda3d.core import TextNode

import theme as T


class Hud:
    def __init__(self, app, director):
        self.app = app
        self.director = director
        a2d = app.aspect2d

        self.hp_bar = DirectWaitBar(
            range=T.PLAYER_START_HP, value=T.PLAYER_START_HP,
            pos=(-0.95, 0, 0.92), scale=0.42,
            barColor=T.COL_HP_BAR, frameColor=(0.0, 0.0, 0.0, 0.5), parent=a2d)
        self.hp_text = self._text(a2d, "HP 100/100", (-1.31, 0.83), 0.045, TextNode.ALeft)

        self.corr_bar = DirectWaitBar(
            range=T.CORRUPTION_MAX, value=0,
            pos=(-0.95, 0, 0.75), scale=0.42,
            barColor=T.COL_CORR_BAR, frameColor=(0.0, 0.0, 0.0, 0.5), parent=a2d)
        self.corr_text = self._text(a2d, "Corruption 0", (-1.31, 0.66), 0.045, TextNode.ALeft)

        self.shard_text = self._text(a2d, "Shards 0", (-1.31, 0.57), 0.05, TextNode.ALeft)
        self.dodge_text = self._text(a2d, "Dodge READY", (-1.31, 0.50), 0.045, TextNode.ALeft)

        self.level_text = self._text(a2d, "", (0.0, 0.90), 0.06, TextNode.ACenter)
        self.objective_text = self._text(a2d, "", (0.0, 0.82), 0.05, TextNode.ACenter)

        self.ability_lines = [
            self._text(a2d, "", (1.31, 0.86 - 0.07 * i), 0.045, TextNode.ARight)
            for i in range(3)
        ]

        self.control_text = self._text(a2d, T.CONTROL_LINE, (0.0, -0.95), 0.038, TextNode.ACenter)
        self.msg_text = self._text(a2d, "", (0.0, 0.30), 0.07, TextNode.ACenter, T.COL_MSG)
        self.msg_t = 0.0

        self.overlay = OnscreenText(
            text="", pos=(0.0, 0.10), scale=0.075, fg=T.COL_HUD, bg=T.COL_PANEL,
            align=TextNode.ACenter, mayChange=True, parent=a2d)
        self.overlay.hide()

    # --------------------------------------------------------------- helpers
    def _text(self, parent, text, pos, scale, align, fg=T.COL_HUD):
        return OnscreenText(text=text, pos=pos, scale=scale, fg=fg, align=align,
                            mayChange=True, parent=parent)

    def flash(self, text, duration=1.2):
        self.msg_text.setText(text)
        self.msg_t = duration

    # --------------------------------------------------------------- per-frame
    def update(self, dt):
        p = self.director.player
        gs = self.director.gamestate
        level = self.director.level

        self.hp_bar["range"] = max(1, p.max_hp)
        self.hp_bar["value"] = max(0, p.hp)
        self.hp_text.setText("HP {}/{}".format(int(p.hp), int(p.max_hp)))

        self.corr_bar["value"] = max(0, min(T.CORRUPTION_MAX, p.corruption))
        corr_label = "CORRUPTED!" if p.corrupted else "Corruption {}".format(int(round(p.corruption)))
        self.corr_text.setText(corr_label)

        self.shard_text.setText("Shards {}".format(gs.shards))
        if p.dash_cd > 0.0:
            self.dodge_text.setText("Dodge {:.1f}s".format(p.dash_cd))
        else:
            self.dodge_text.setText("Dodge READY")

        if level is not None:
            self.level_text.setText(T.LEVEL_NAMES[level.index])
            self.objective_text.setText(level.objective_text())

        costs = (T.BURST_COST, T.NOVA_COST, T.SHIELD_COST)
        for i, line in enumerate(self.ability_lines):
            line.setText("{}  {}  {} Shards".format(i + 1, T.ABILITY_NAMES[i], costs[i]))
            line["fg"] = T.COL_HUD if gs.shards >= costs[i] else T.COL_HUD_DIM

        if self.msg_t > 0.0:
            self.msg_t -= dt
            if self.msg_t <= 0.0:
                self.msg_text.setText("")

    # --------------------------------------------------------------- overlays
    def show_death(self, level_index, kills, total_shards):
        self.overlay.setText(
            "{}\n\nLevel reached: {}\nEnemies defeated: {}\nTotal Shards collected: {}"
            "\n\nPress R to restart".format(
                T.MSG_VOID_CONSUMED, T.LEVEL_NAMES[level_index], kills, total_shards))
        self.overlay.show()

    def show_upgrade(self, options):
        lines = "\n".join("[{}] {}".format(i + 1, opt) for i, opt in enumerate(options))
        self.overlay.setText(
            "UPGRADE STATION\nChoose 1 upgrade (free):\n\n{}".format(lines))
        self.overlay.show()

    def show_victory(self, kills, total_shards):
        self.overlay.setText(
            "{}\n\nEnemies defeated: {}\nTotal Shards: {}\n\nPress R to restart".format(
                T.MSG_VICTORY, kills, total_shards))
        self.overlay.show()

    def hide_overlays(self):
        self.overlay.hide()

    def reset(self):
        self.msg_text.setText("")
        self.msg_t = 0.0
        self.hide_overlays()
