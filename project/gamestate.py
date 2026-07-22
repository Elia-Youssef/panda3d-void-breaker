"""Void Breaker - the run state.

A plain data container (no Panda3D nodes) that holds everything which must survive
a level transition but be wiped on a full restart: the carry-over player stats
(max HP, Attack Power, Void Resistance), the current spendable Shard count, and the
run totals shown on the death screen (level reached, enemies defeated, total Shards
collected). Keeping this engine-free lets the headless harness read every value.
"""

import theme as T


class GameState:
    def __init__(self):
        self.reset_run()

    def reset_run(self):
        """Back to level 1 with base stats and zeroed totals (used on restart)."""
        self.level_index = 0
        self.enemies_killed = 0
        self.total_shards = 0          # lifetime collected this run (for the death screen)
        self.shards = 0               # current spendable balance
        self.max_hp = T.PLAYER_START_HP
        self.attack = T.PLAYER_START_ATTACK
        self.resistance = T.PLAYER_START_RESISTANCE

    def add_kill(self):
        self.enemies_killed += 1

    def collect_shards(self, n):
        self.shards += n
        self.total_shards += n

    def spend(self, n):
        self.shards -= n

    def can_afford(self, n):
        return self.shards >= n

    def apply_upgrade(self, label):
        """Apply exactly one of the three free upgrade choices."""
        if label == T.UPGRADE_OPTIONS[0]:        # Attack Power +5
            self.attack += T.UPGRADE_ATTACK
        elif label == T.UPGRADE_OPTIONS[1]:      # HP +20
            self.max_hp += T.UPGRADE_HP
        elif label == T.UPGRADE_OPTIONS[2]:      # Void Resistance +10
            self.resistance += T.UPGRADE_RESISTANCE
