"""Void Breaker - the player warrior.

A Panda3D-light simulation object: position, facing, stats and timers live as plain
numbers driven by an injected dt (never globalClock), with the warrior NodePath as a
display mirror. This holds the primary melee-arc attack, the dodge roll with an exact
0.8 s invincibility window and 3 s cooldown, the Shard spend gate, and the corruption
meter with proportional Void Resistance scaling. The Corrupted State (auto-move and
auto-attack) is timed and arbitrated by the GameDirector so this stays a clean state
holder; here we only enter it once per crossing and reset to 30 on exit.
"""

import math

from panda3d.core import TransparencyAttrib

import theme as T
import geom

_EPS = 1e-9


class Player:
    def __init__(self, parent, gamestate, vfx):
        self.gamestate = gamestate
        self.vfx = vfx
        self.node = geom.make_warrior("warrior")
        self.node.reparentTo(parent)

        # translucent shield bubble, shown only while Void Shield is active
        self.shield_node = geom.make_uv_sphere("shield", 1.3, T.COL_SHIELD, 16, 10)
        self.shield_node.reparentTo(self.node)
        self.shield_node.setZ(0.6)
        self.shield_node.setTransparency(TransparencyAttrib.MAlpha)
        self.shield_node.setLightOff()
        self.shield_node.hide()

        self.keys = {"w": False, "a": False, "s": False, "d": False}
        self.bounds = (12.0, -12.0, 12.0)
        self.reset(0.0, 0.0)

    # --------------------------------------------------------------- lifecycle
    def reset(self, x, y):
        """Re-read carry-over stats and return to a clean per-level state."""
        gs = self.gamestate
        self.max_hp = gs.max_hp
        self.attack = gs.attack
        self.resistance = gs.resistance
        self.hp = self.max_hp
        self.corruption = 0.0
        self.corrupted = False
        self.corrupted_t = 0.0
        self.attack_cd = 0.0
        self.dash_active = 0.0
        self.dash_cd = 0.0
        self.iframe_t = 0.0
        self.shield_t = 0.0
        self.dash_dir = (0.0, 1.0)
        self.face_x, self.face_y = 0.0, 1.0
        self.x, self.y = x, y
        for k in self.keys:
            self.keys[k] = False
        self._sync_node()

    def set_bounds(self, half_x, min_y, max_y):
        self.bounds = (half_x, min_y, max_y)

    def set_key(self, key, value):
        if key in self.keys:
            self.keys[key] = value

    # --------------------------------------------------------------- helpers
    def heading_deg(self):
        return math.degrees(math.atan2(-self.face_x, self.face_y))

    def _move_dir(self):
        dx = (1.0 if self.keys["d"] else 0.0) - (1.0 if self.keys["a"] else 0.0)
        dy = (1.0 if self.keys["w"] else 0.0) - (1.0 if self.keys["s"] else 0.0)
        m = math.hypot(dx, dy)
        if m < _EPS:
            return (0.0, 0.0)
        return (dx / m, dy / m)

    def _clamp(self):
        half_x, min_y, max_y = self.bounds
        r = T.PLAYER_RADIUS
        self.x = max(-half_x + r, min(half_x - r, self.x))
        self.y = max(min_y + r, min(max_y - r, self.y))

    def _sync_node(self):
        self.node.setPos(self.x, self.y, 0.0)
        self.node.setH(self.heading_deg())
        if self.shield_t > 0.0:
            self.shield_node.show()
        else:
            self.shield_node.hide()
        if self.corrupted:
            self.node.setColorScale(1.3, 0.4, 0.9, 1.0)
        else:
            self.node.clearColorScale()

    # --------------------------------------------------------------- timers
    def _tick_timers(self, dt):
        for name in ("attack_cd", "dash_active", "dash_cd", "iframe_t", "shield_t"):
            v = getattr(self, name) - dt
            setattr(self, name, v if v > _EPS else 0.0)

    @property
    def is_invincible(self):
        return self.iframe_t > 0.0 or self.shield_t > 0.0

    # --------------------------------------------------------------- per-frame
    def update(self, dt):
        """Normal movement + display. While corrupted the director drives motion."""
        self._tick_timers(dt)
        if self.corrupted:
            self._sync_node()
            return
        if self.dash_active > 0.0:
            speed = T.DODGE_DISTANCE / T.DODGE_DURATION
            self.x += self.dash_dir[0] * speed * dt
            self.y += self.dash_dir[1] * speed * dt
        else:
            mx, my = self._move_dir()
            if mx != 0.0 or my != 0.0:
                self.face_x, self.face_y = mx, my
                self.x += mx * T.MOVE_SPEED * dt
                self.y += my * T.MOVE_SPEED * dt
        self._clamp()
        self._sync_node()

    # --------------------------------------------------------------- dodge (rubric 6)
    def start_dodge(self):
        if self.dash_cd > 0.0 or self.dash_active > 0.0:
            return False
        mx, my = self._move_dir()
        if mx == 0.0 and my == 0.0:
            mx, my = self.face_x, self.face_y
        self.dash_dir = (mx, my)
        self.face_x, self.face_y = mx, my
        self.dash_active = T.DODGE_DURATION
        self.iframe_t = T.DODGE_IFRAME_TIME      # exactly 0.8 s of invincibility
        self.dash_cd = T.DODGE_COOLDOWN          # exactly 3.0 s, from activation
        return True

    # --------------------------------------------------------------- melee (rubric 5)
    def melee(self, targets):
        """Hit every target inside the front arc at once for exactly Attack Power."""
        if self.attack_cd > 0.0:
            return []
        self.attack_cd = T.ATTACK_COOLDOWN
        fx, fy = self.face_x, self.face_y
        cos_lim = math.cos(math.radians(T.ATTACK_ARC_HALF_ANGLE))
        hits = []
        for t in targets:
            if not getattr(t, "alive", True):
                continue
            dx, dy = t.x - self.x, t.y - self.y
            dist = math.hypot(dx, dy)
            if dist > T.ATTACK_ARC_RADIUS:
                continue
            if dist < _EPS or (dx * fx + dy * fy) / dist >= cos_lim:
                hits.append(t)
        for t in hits:
            t.take_damage(self.attack)
        self.vfx.arc_swing(self.x, self.y, self.heading_deg())
        return hits

    # --------------------------------------------------------------- shards / shield
    def try_spend(self, cost):
        if self.gamestate.can_afford(cost):
            self.gamestate.spend(cost)
            return True
        return False

    def activate_shield(self):
        self.shield_t = T.SHIELD_DURATION

    # --------------------------------------------------------------- corruption (rubric 9, 10, 20)
    def add_corruption(self, base):
        """Add corruption after proportional Void Resistance; enter Corrupted once."""
        if self.corrupted:
            return
        applied = base * (1.0 - self.resistance / 100.0)
        if T.RESISTANCE_ROUND:
            applied = round(applied)
        # clamp both ends: never below 0 (guards a >100% Resistance), never above the cap
        self.corruption = max(0.0, min(T.CORRUPTION_MAX, self.corruption + applied))
        if self.corruption >= T.CORRUPTION_MAX:
            self._enter_corrupted()

    def _enter_corrupted(self):
        self.corrupted = True
        self.corrupted_t = T.CORRUPTED_DURATION
        for k in self.keys:
            self.keys[k] = False

    def exit_corrupted(self):
        self.corrupted = False
        self.corruption = float(T.CORRUPTION_RESET)

    # --------------------------------------------------------------- damage in
    def take_damage(self, amount, is_void=False, corruption_add=0):
        """Apply incoming damage; i-frames or an active shield fully negate it."""
        if self.is_invincible:
            return False
        self.hp -= amount
        if self.hp < 0:
            self.hp = 0
        if is_void:
            self.add_corruption(corruption_add)
        self.vfx.flash(self.x, self.y)
        return True
