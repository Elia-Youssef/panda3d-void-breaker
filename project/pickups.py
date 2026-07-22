"""Void Breaker - Void Shard world pickups.

Defeated enemies drop Shards at their position; the player collects them by moving
near them (proximity pickup), which raises the spendable balance and the run total.
Each Shard's truth (position, value, collected flag) is plain Python so the harness
can verify drop counts and pickup; the spinning diamond is only a display mirror.
"""

import theme as T
import geom


class Shard:
    def __init__(self, manager, x, y, value):
        self.x = x
        self.y = y
        self.value = value
        self.collected = False
        self.spin = 0.0
        node = geom.make_octahedron("shard", T.SHARD_RADIUS, T.SHARD_RADIUS,
                                    T.SHARD_RADIUS * 1.4, T.COL_SHARD)
        node.reparentTo(manager.parent)
        node.setPos(x, y, 0.5)
        node.setLightOff()
        self.node = node

    def remove(self):
        if self.node is not None:
            self.node.removeNode()
            self.node = None


class ShardManager:
    def __init__(self, parent, gamestate):
        self.parent = parent
        self.gamestate = gamestate
        self.shards = []

    def spawn(self, x, y, value):
        self.shards.append(Shard(self, x, y, value))

    def update(self, dt, player):
        """Spin each shard and collect any within pickup range of the player."""
        remaining = []
        for s in self.shards:
            if s.collected:
                continue
            s.spin = (s.spin + dt * 180.0) % 360.0
            if s.node is not None:
                s.node.setH(s.spin)
            dx = s.x - player.x
            dy = s.y - player.y
            if (dx * dx + dy * dy) <= T.SHARD_PICKUP_RADIUS * T.SHARD_PICKUP_RADIUS:
                s.collected = True
                self.gamestate.collect_shards(s.value)
                s.remove()
            else:
                remaining.append(s)
        self.shards = remaining

    def clear(self):
        for s in self.shards:
            s.remove()
        self.shards = []
