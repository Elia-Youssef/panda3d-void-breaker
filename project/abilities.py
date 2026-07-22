"""Void Breaker - the three Void abilities (resolution only).

Stateless helpers that resolve an ability against the current enemy list and return
the enemies they affected (for tests and effects). The Shard cost gate and the
self-corruption add live at the call site (GameDirector / Player.try_spend) so the
"blocked below cost, allowed at exactly the cost" rule sits in one place.

  Void Burst  - 5 Shards, 40 damage to all enemies within a 4-unit radius.
  Nova Chain  - 8 Shards, a chain hitting up to 5 enemies in sequence, 25 each.
  Void Shield - 6 Shards, 3 seconds of complete damage immunity.
"""

import math

import theme as T


def void_burst(player, enemies, vfx):
    """Damage every living enemy within BURST_RADIUS of the player, all at once."""
    hits = []
    for e in enemies:
        if not e.alive:
            continue
        if math.hypot(e.x - player.x, e.y - player.y) <= T.BURST_RADIUS:
            hits.append(e)
    for e in hits:
        e.take_damage(T.BURST_DAMAGE)
    vfx.burst(player.x, player.y)
    return hits


def nova_chain(player, enemies, vfx):
    """Nearest-first chain: jump to the nearest unhit enemy within link range."""
    living = [e for e in enemies if e.alive]
    if not living:
        vfx.nova_links([(player.x, player.y)])
        return []
    living.sort(key=lambda e: math.hypot(e.x - player.x, e.y - player.y))
    current = living[0]
    remaining = living[1:]
    hits = [current]
    while len(hits) < T.NOVA_MAX_TARGETS and remaining:
        remaining.sort(key=lambda e: math.hypot(e.x - current.x, e.y - current.y))
        nxt = remaining[0]
        if math.hypot(nxt.x - current.x, nxt.y - current.y) > T.NOVA_LINK_RANGE:
            break
        hits.append(nxt)
        remaining = remaining[1:]
        current = nxt
    for e in hits:
        e.take_damage(T.NOVA_DAMAGE)
    vfx.nova_links([(player.x, player.y)] + [(e.x, e.y) for e in hits])
    return hits


def void_shield(player, enemies, vfx):
    """Grant SHIELD_DURATION seconds of complete damage immunity."""
    player.activate_shield()
    vfx.flash(player.x, player.y, T.COL_SHIELD)
    return []
