# Void Breaker

[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Panda3D 1.10.16](https://img.shields.io/badge/Panda3D-1.10.16-E34F26)](https://www.panda3d.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> Runtime source lives in `project/`. Commands that use `main.py` or `requirements.txt`
> should be run from that directory unless the command explicitly starts at the repository root.

![Void Burst striking enemies in the Collapsing Station](project/docs/images/void-burst.png)

A top-down cosmic-horror action RPG prototype built in Panda3D. A Void Breaker warrior
clears three dying-star-system levels, fighting four enemy types, spending Void Shards on
three abilities while managing a Corruption risk meter, choosing a free upgrade between
levels, and facing a Void Lord boss, behind a persistent HUD with a death / restart screen.
Every visual is generated in code from Panda3D primitives and built-in text; no external
models, textures, sounds, fonts, or images are loaded.

## Run

```
pip install -r requirements.txt
python main.py
```

Tested with Panda3D 1.10.16 on Python 3.13.3 (any Panda3D >= 1.10.13 should work).

## Controls

| Input | Action |
|-------|--------|
| W A S D | Move (top-down) |
| J or Left Mouse | Primary melee attack - a front arc that hits every enemy in range at once |
| Space | Dodge roll in the movement direction (0.8 s invincibility, 3 s cooldown) |
| 1 | Void Burst (5 Shards) - 40 damage to all enemies within 4 units |
| 2 | Nova Chain (8 Shards) - chains up to 5 enemies, 25 damage each |
| 3 | Void Shield (6 Shards) - 3 seconds of complete immunity |
| 1 / 2 / 3 | At the Upgrade Station, pick that upgrade |
| R | Restart from the VOID CONSUMED / victory screen |
| Esc | Quit |

## Player

- Starts at 100 HP, 15 Attack Power, 0% Void Resistance.
- The primary attack deals damage equal to Attack Power (15 at base) to all enemies in the
  front arc simultaneously.
- The dodge roll grants exactly 0.8 s of invincibility and then a 3 s cooldown, both timed
  off the frame delta so behavior is frame-rate independent.

## Void Shards and abilities

Defeated enemies drop Shards (Drone 1, Guardian 2, Stalker 2, Void Lord 10), collected by
moving near them. Shards power the three abilities above. An ability is blocked when you have
fewer Shards than its cost and allowed at exactly the cost.

## Corruption

A 0-100 meter. It rises when a Void enemy hits you (Guardian / Stalker +8, any Void Lord
attack +20) and when you use an ability (Burst +5, Nova +8, Shield +3). Void Resistance
reduces every corruption gain proportionally: at 20% Resistance an 8 gain becomes 6.4 (the
exact float is kept internally and the HUD shows a rounded value). At 100 Corruption you
enter the Corrupted State for exactly 10 seconds: control is taken over and your warrior
auto-moves to and auto-attacks the nearest enemy, after which Corruption resets to 30.

## Enemies

- Void Drone - fast, weak, 5 physical contact damage (no corruption), drops 1 Shard.
- Corrupted Guardian - slow, tanky, 15 Void damage (+8 corruption), drops 2 Shards.
- Void Stalker - medium speed, teleports behind you every 6 seconds then strikes for 20 Void
  damage (+8 corruption), drops 2 Shards.
- Void Lord (boss) - the highest HP; cycles three patterns in order: a melee slam, a ranged
  Void bolt (20 damage, 20 corruption), and a sweeping Void wave (10 damage). Drops 10 Shards.

Speed order is Drone > Stalker > Guardian. Only Void hits add corruption.

## Levels and objectives

1. Collapsing Station (dark metal blue) - clear 3 sequential waves of Drones and Guardians
   before a 3-minute (180 s) countdown expires; running out of time ends the run. Each wave
   spawns only after the previous one is cleared.
2. Corrupted Planet Surface (purple rocky) - destroy 4 Stalker-guarded Void Crystals (50 HP
   each); the level completes when the fourth is destroyed. Crystals are smashed with the
   melee attack and drop no Shards.
3. Void Core (black / deep purple) - defeat the Void Lord; the level completes at 0 boss HP.

Between levels the Upgrade Station offers 3 options (the three distinct upgrades in random
order) and you pick exactly 1 for free: Attack Power +5, HP +20, or Void Resistance +10. The
choice carries into the next level.

## Death and restart

When HP reaches 0 (or the Station timer expires) a VOID CONSUMED screen shows the level
reached, enemies defeated, and total Shards collected this run. Press R to restart at level 1
with base stats.

## HUD

A persistent HUD shows the HP bar, the Corruption meter, the current Shard count, the dodge
cooldown, the current level name, the live objective with progress, and the cost of all three
Void abilities (dimmed when unaffordable).

## Design notes (judgment calls)

- Void Resistance is applied as an exact float to every corruption source, including ability
  self-corruption; the HUD shows a rounded value.
- "3 random upgrades" presents the three distinct options in randomized slots (no duplicates).
- Physical vs Void damage is tracked through one take_damage path; only Void hits add
  corruption (Drone contact is physical).
- The Station timeout routes through the same VOID CONSUMED screen as a death.

## Scope

No audio, networking, or external runtime assets are used. All geometry, effects,
and interface elements are generated from Panda3D primitives.

## Project structure

```text
project/main.py        guarded Panda3D entry point and application setup
project/game.py        run state, level transitions, input, and update loop
project/player.py      movement, combat, dodge, damage, and Corruption state
project/enemies.py     enemy roster and Void Lord behavior
project/levels.py      the three objectives, waves, crystals, and boss level
project/abilities.py   Void Burst, Nova Chain, and Void Shield
project/hud.py         persistent HUD and end-state overlays
tests/                 source, gameplay-logic, and offscreen launch checks
```

## Assets and provenance

No third-party runtime assets are bundled. Models, effects, level geometry, and
the interface are generated in code with Panda3D primitives and built-in text.

## Stability

The simulation is driven by the frame delta (frame-rate independent), and every level
transition, the upgrade screen, death, restart, and the Corrupted State tear down and clear
their nodes, tasks, and handlers so nothing duplicates. A headless test harness under
`../tests/` asserts every graded number and a reset-safety (no node/task growth) invariant.

## Verification

Run the source, 90-check gameplay-logic, and offscreen launch suites from the
repository root:

```bash
python -B tests/test_static.py
python -B tests/test_logic.py
python -B tests/smoke_launch.py
```

## License

The original source code and documentation are available under the [MIT License](LICENSE).
Third-party assets, where present, retain the terms recorded in the asset notice.
