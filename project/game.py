"""Void Breaker - the game director.

Owns the run state and every subsystem, routes the three levels with the Upgrade
Station between them, drives the per-frame simulation in the right order, arbitrates
the Corrupted State (auto-move to and auto-attack the nearest enemy for 10 s), and
handles death / restart. Every level transition tears down the old level and clears
the shared managers so no tasks, handlers, nodes, enemies, shards or effects ever
duplicate. State is one of: playing, upgrade, dead, victory.
"""

import math

import theme as T
import abilities
from gamestate import GameState
from vfx import VfxManager
from pickups import ShardManager
from enemies import EnemyManager
from player import Player
from upgrade import UpgradeStation
from hud import Hud
from levels import make_level


class GameDirector:
    def __init__(self, app):
        self.app = app
        self.gamestate = GameState()
        self.vfx = VfxManager(app.render)
        self.shard_mgr = ShardManager(app.render, self.gamestate)
        self.enemy_mgr = EnemyManager(app.render, self.gamestate, self.shard_mgr, self.vfx)
        self.player = Player(app.render, self.gamestate, self.vfx)
        self.upgrade = UpgradeStation(self.gamestate)
        self.level = None
        self.state = "playing"
        self.hud = Hud(app, self)
        self.start_level(0)

    # --------------------------------------------------------------- transitions
    def start_level(self, index):
        if self.level is not None:
            self.level.teardown()
        self.enemy_mgr.clear()
        self.shard_mgr.clear()
        self.vfx.clear()
        self.gamestate.level_index = index
        self.level = make_level(self, index)
        self.player.set_bounds(self.level.half_x, self.level.min_y, self.level.max_y)
        sx, sy = self.level.player_spawn()
        self.player.reset(sx, sy)
        self.hud.hide_overlays()
        self.state = "playing"
        self._update_camera()

    def advance(self):
        if self.level.index < len(T.LEVEL_NAMES) - 1:
            self.enter_upgrade()
        else:
            self.enter_victory()

    def enter_upgrade(self):
        self.state = "upgrade"
        options = self.upgrade.roll()
        self.hud.show_upgrade(options)

    def select_upgrade(self, index):
        if self.state != "upgrade":
            return
        self.upgrade.choose(index)
        nxt = self.level.index + 1
        if nxt >= len(T.LEVEL_NAMES):    # defensive: never enter a non-existent level
            self.enter_victory()
            return
        self.start_level(nxt)

    def enter_dead(self, reason):
        self.state = "dead"
        self.hud.show_death(self.level.index, self.gamestate.enemies_killed,
                            self.gamestate.total_shards)

    def enter_victory(self):
        self.state = "victory"
        self.hud.show_victory(self.gamestate.enemies_killed, self.gamestate.total_shards)

    def full_restart(self):
        if self.level is not None:
            self.level.teardown()
            self.level = None
        self.enemy_mgr.clear()
        self.shard_mgr.clear()
        self.vfx.clear()
        self.gamestate.reset_run()
        self.hud.reset()
        self.start_level(0)

    # --------------------------------------------------------------- input
    def do_attack(self):
        if self.state == "playing" and not self.player.corrupted:
            self.player.melee(self.level.targets())

    def do_dodge(self):
        if self.state == "playing" and not self.player.corrupted:
            self.player.start_dodge()

    def cast(self, index):
        """Cast ability 0/1/2 (Burst/Nova/Shield) with the Shard gate + corruption."""
        if self.state != "playing" or self.player.corrupted:
            return
        if index == 0:
            self._cast(T.BURST_COST, abilities.void_burst, T.CORR_BURST)
        elif index == 1:
            self._cast(T.NOVA_COST, abilities.nova_chain, T.CORR_NOVA)
        elif index == 2:
            self._cast(T.SHIELD_COST, abilities.void_shield, T.CORR_SHIELD)

    def _cast(self, cost, fn, corruption):
        if not self.player.try_spend(cost):
            self.hud.flash("Not enough Shards")
            return
        fn(self.player, self.enemy_mgr.living(), self.vfx)
        self.player.add_corruption(corruption)

    def key_number(self, index):
        if self.state == "upgrade":
            self.select_upgrade(index)
        else:
            self.cast(index)

    def restart(self):
        if self.state in ("dead", "victory"):
            self.full_restart()

    # --------------------------------------------------------------- corrupted state
    def _drive_corrupted(self, dt):
        p = self.player
        target = self.enemy_mgr.nearest_to(p.x, p.y)
        if target is not None:
            dx, dy = target.x - p.x, target.y - p.y
            d = math.hypot(dx, dy)
            if d > 1e-6:
                p.face_x, p.face_y = dx / d, dy / d
            if d > T.ATTACK_ARC_RADIUS * 0.8:
                p.x += p.face_x * T.MOVE_SPEED * dt
                p.y += p.face_y * T.MOVE_SPEED * dt
                p._clamp()
            else:
                p.melee(self.enemy_mgr.living())
        p.corrupted_t -= dt
        if p.corrupted_t <= 0.0:
            p.exit_corrupted()

    # --------------------------------------------------------------- camera
    def _update_camera(self):
        cam = self.app.camera
        cam.setPos(self.player.x, self.player.y, T.CAM_HEIGHT)
        cam.setHpr(0, -90, 0)

    # --------------------------------------------------------------- per-frame
    def update(self, dt):
        if self.state == "playing":
            self.level.update(dt)
            self.enemy_mgr.update(dt, self.player)
            if self.player.corrupted:
                self._drive_corrupted(dt)
            self.player.update(dt)
            self.shard_mgr.update(dt, self.player)
            self.vfx.update(dt)
            self._update_camera()
            if self.player.hp <= 0:
                self.enter_dead("Slain")
            elif self.level.failed:
                self.enter_dead("Station collapsed")
            elif self.level.complete:
                self.advance()
        else:
            self.vfx.update(dt)
        self.hud.update(dt)
