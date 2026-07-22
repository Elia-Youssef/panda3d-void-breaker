"""Void Breaker - enemies and the boss.

Four enemy types, all driven by an injected dt with plain-number state:
  Void Drone        - fast, weak, 5 physical contact damage, drops 1 Shard.
  Corrupted Guardian- slow, tanky, 15 Void damage (+8 corruption), drops 2.
  Void Stalker      - medium, teleports behind the player every 6 s then strikes
                      for 20 Void (+8 corruption), drops 2.
  Void Lord (boss)  - highest HP, cycles three patterns in order: melee slam ->
                      ranged bolt (20 dmg / 20 corruption) -> sweeping wave (10
                      dmg). All Lord attacks add 20 corruption. Drops 10.

Speeds satisfy Drone > Stalker > Guardian. Physical hits add no corruption; only
Void hits do, through the player's single take_damage choke point.
"""

import math

import theme as T
import geom

_EPS = 1e-9


class EnemyBase:
    kind = "enemy"

    def __init__(self, manager, x, y):
        self.manager = manager
        self.x, self.y = x, y
        self.alive = True
        self.attack_cd = 0.0
        # subclass sets: speed, hp, max_hp, radius, contact_damage, is_void,
        #                corruption_add, shard_drop, and builds self.node.

    def _attach(self, node):
        node.reparentTo(self.manager.parent)
        node.setPos(self.x, self.y, 0.0)
        self.node = node

    def _sync(self):
        if self.node is not None:
            self.node.setPos(self.x, self.y, 0.0)

    def take_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self._die()

    def _die(self):
        self.alive = False
        if self.node is not None:
            self.node.removeNode()
            self.node = None
        self.manager.on_death(self)

    # chase toward the player, stopping at contact distance
    def _move_toward(self, player, speed, dt):
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy)
        contact = self.radius + T.PLAYER_RADIUS
        if d > contact and d > _EPS:
            step = min(speed * dt, d - contact * 0.9)
            self.x += dx / d * step
            self.y += dy / d * step

    def _contact_attack(self, player):
        d = math.hypot(player.x - self.x, player.y - self.y)
        if d <= self.radius + T.PLAYER_RADIUS + 0.15 and self.attack_cd <= 0.0:
            player.take_damage(self.contact_damage, self.is_void, self.corruption_add)
            self.attack_cd = T.ENEMY_ATTACK_COOLDOWN

    def update(self, dt, player):
        if not self.alive:
            return
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self._move_toward(player, self.speed, dt)
        self._contact_attack(player)
        self._sync()


class Drone(EnemyBase):
    kind = "drone"

    def __init__(self, manager, x, y):
        super().__init__(manager, x, y)
        self.speed = T.DRONE_SPEED
        self.hp = self.max_hp = T.DRONE_HP
        self.radius = T.DRONE_RADIUS
        self.contact_damage = T.DRONE_DAMAGE
        self.is_void = False               # physical -> no corruption
        self.corruption_add = 0
        self.shard_drop = T.DRONE_DROP
        self._attach(geom.make_uv_sphere("drone", T.DRONE_RADIUS, T.COL_DRONE, 12, 8))


class Guardian(EnemyBase):
    kind = "guardian"

    def __init__(self, manager, x, y):
        super().__init__(manager, x, y)
        self.speed = T.GUARDIAN_SPEED
        self.hp = self.max_hp = T.GUARDIAN_HP
        self.radius = T.GUARDIAN_RADIUS
        self.contact_damage = T.GUARDIAN_DAMAGE
        self.is_void = True                # Void -> +8 corruption
        self.corruption_add = T.CORR_VOID_HIT
        self.shard_drop = T.GUARDIAN_DROP
        node = geom.make_box("guardian", 1.5, 1.5, 1.5, T.COL_GUARDIAN)
        self._attach(node)
        self.node.setZ(0.0)


class Stalker(EnemyBase):
    kind = "stalker"

    def __init__(self, manager, x, y):
        super().__init__(manager, x, y)
        self.speed = T.STALKER_SPEED
        self.hp = self.max_hp = T.STALKER_HP
        self.radius = T.STALKER_RADIUS
        self.contact_damage = T.STALKER_DAMAGE
        self.is_void = True                # Void -> +8 corruption
        self.corruption_add = T.CORR_VOID_HIT
        self.shard_drop = T.STALKER_DROP
        self.teleport_t = T.STALKER_TELEPORT_INTERVAL
        self._attach(geom.make_octahedron("stalker", T.STALKER_RADIUS,
                                          T.STALKER_RADIUS, T.STALKER_RADIUS * 1.6,
                                          T.COL_STALKER))
        self.node.setZ(T.STALKER_RADIUS * 1.6)

    def update(self, dt, player):
        if not self.alive:
            return
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.teleport_t -= dt
        if self.teleport_t <= 0.0:
            # snap directly behind the player (opposite their facing), then strike
            self.x = player.x - player.face_x * T.STALKER_TELEPORT_BACK_DIST
            self.y = player.y - player.face_y * T.STALKER_TELEPORT_BACK_DIST
            player.take_damage(self.contact_damage, self.is_void, self.corruption_add)
            self.teleport_t = T.STALKER_TELEPORT_INTERVAL
        else:
            self._move_toward(player, self.speed, dt)
        self._sync()


class VoidLord(EnemyBase):
    kind = "lord"

    def __init__(self, manager, x, y):
        super().__init__(manager, x, y)
        self.speed = T.LORD_SPEED
        self.hp = self.max_hp = T.VOIDLORD_HP
        self.radius = T.VOIDLORD_RADIUS
        self.contact_damage = 0            # the Lord harms only through its patterns
        self.is_void = True
        self.corruption_add = T.CORR_LORD_ATTACK
        self.shard_drop = T.VOIDLORD_DROP
        self.pattern_i = 0
        self.pattern_t = T.LORD_PATTERN_INTERVAL
        self.pattern_log = []
        body = geom.make_cylinder("lord-body", T.VOIDLORD_RADIUS, 2.4, T.COL_VOIDLORD, 22)
        head = geom.make_uv_sphere("lord-head", T.VOIDLORD_RADIUS * 0.7, T.COL_VOIDLORD, 16, 10)
        head.reparentTo(body)
        head.setZ(2.9)
        self._attach(body)

    def _slam(self, player):
        self.pattern_log.append("slam")
        if math.hypot(player.x - self.x, player.y - self.y) <= T.LORD_SLAM_RADIUS:
            player.take_damage(T.LORD_SLAM_DAMAGE, True, T.CORR_LORD_ATTACK)
        self.manager.vfx.wave_band(self.x, self.y)

    def _bolt(self, player):
        self.pattern_log.append("bolt")
        player.take_damage(T.LORD_BOLT_DAMAGE, True, T.CORR_LORD_ATTACK)
        self.manager.vfx.bolt(self.x, self.y, player.x, player.y)

    def _wave(self, player):
        self.pattern_log.append("wave")
        player.take_damage(T.LORD_WAVE_DAMAGE, True, T.CORR_LORD_ATTACK)
        self.manager.vfx.wave_band(player.x, player.y)

    def update(self, dt, player):
        if not self.alive:
            return
        self._move_toward(player, self.speed, dt)
        self.pattern_t -= dt
        if self.pattern_t <= 0.0:
            (self._slam, self._bolt, self._wave)[self.pattern_i](player)
            self.pattern_i = (self.pattern_i + 1) % 3
            self.pattern_t = T.LORD_PATTERN_INTERVAL
        self._sync()


_KINDS = {"drone": Drone, "guardian": Guardian, "stalker": Stalker, "lord": VoidLord}


class EnemyManager:
    def __init__(self, parent, gamestate, shard_mgr, vfx):
        self.parent = parent
        self.gamestate = gamestate
        self.shard_mgr = shard_mgr
        self.vfx = vfx
        self.enemies = []

    def spawn(self, kind, x, y):
        e = _KINDS[kind](self, x, y)
        self.enemies.append(e)
        return e

    def on_death(self, enemy):
        self.shard_mgr.spawn(enemy.x, enemy.y, enemy.shard_drop)
        self.gamestate.add_kill()

    def living(self):
        return [e for e in self.enemies if e.alive]

    def living_count(self):
        return sum(1 for e in self.enemies if e.alive)

    def all_dead(self):
        return self.living_count() == 0

    def nearest_to(self, x, y):
        best, bd = None, None
        for e in self.enemies:
            if not e.alive:
                continue
            d = math.hypot(e.x - x, e.y - y)
            if bd is None or d < bd:
                best, bd = e, d
        return best

    def update(self, dt, player):
        for e in self.enemies:
            if e.alive:
                e.update(dt, player)

    def clear(self):
        for e in self.enemies:
            if e.node is not None:
                e.node.removeNode()
                e.node = None
        self.enemies = []
