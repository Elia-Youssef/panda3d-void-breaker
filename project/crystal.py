"""Void Breaker - Void Crystals (the Corrupted Planet objective).

Four destructible crystals, each with 50 HP, scattered across the map and guarded
by Void Stalkers. They are valid melee-arc targets (the player smashes them with the
primary attack); the level completes only when the fourth is destroyed. Crystals
drop no Shards (the prompt lists drops for enemies only). Truth is plain numbers so
the harness can verify HP and the all-destroyed completion condition.
"""

import theme as T
import geom


class Crystal:
    def __init__(self, manager, x, y):
        self.x, self.y = x, y
        self.hp = T.CRYSTAL_HP
        self.alive = True
        self.spin = 0.0
        node = geom.make_crystal("crystal", T.CRYSTAL_RADIUS, 2.2, T.COL_CRYSTAL)
        node.reparentTo(manager.parent)
        node.setPos(x, y, 0.0)
        self.node = node

    def take_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            if self.node is not None:
                self.node.removeNode()
                self.node = None

    def update(self, dt):
        if self.alive and self.node is not None:
            self.spin = (self.spin + dt * 45.0) % 360.0
            self.node.setH(self.spin)


class CrystalManager:
    def __init__(self, parent):
        self.parent = parent
        self.crystals = []

    def spawn_all(self, positions):
        for x, y in positions:
            self.crystals.append(Crystal(self, x, y))

    def living(self):
        return [c for c in self.crystals if c.alive]

    def remaining(self):
        return sum(1 for c in self.crystals if c.alive)

    def destroyed_count(self):
        return sum(1 for c in self.crystals if not c.alive)

    def all_destroyed(self):
        return bool(self.crystals) and self.remaining() == 0

    def update(self, dt):
        for c in self.crystals:
            c.update(dt)

    def clear(self):
        for c in self.crystals:
            if c.node is not None:
                c.node.removeNode()
                c.node = None
        self.crystals = []
