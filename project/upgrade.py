"""Void Breaker - the Upgrade Station between levels.

Offers three upgrade options and applies exactly one free choice to the carry-over
stats. There are three distinct upgrades (Attack Power +5, HP +20, Void Resistance
+10), so "3 randomly selected" presents the three in randomized slot order with no
duplicates; the player's single pick always applies a real stat that affects the
next level.
"""

import random

import theme as T


class UpgradeStation:
    def __init__(self, gamestate):
        self.gamestate = gamestate
        self.options = []

    def roll(self):
        """Pick three distinct options in randomized slot order."""
        self.options = T.UPGRADE_OPTIONS[:]
        random.shuffle(self.options)
        return self.options

    def choose(self, index):
        """Apply the chosen upgrade to the carry-over stats; returns its label."""
        if not self.options or index < 0 or index >= len(self.options):
            return None
        label = self.options[index]
        self.gamestate.apply_upgrade(label)
        return label
