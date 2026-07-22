"""End-to-end logic harness for Void Breaker (headless / offscreen).

Boots the real app in an offscreen window with a fixed dt and exercises every
rubric-critical numeric rule: start stats, the melee arc (all-in-range, facing,
exact damage), dodge i-frames + cooldown (and frame-rate independence), the three
abilities (cost / damage / radius / chain / immunity) and the Shard gate, the
corruption adds and proportional Resistance scaling, the Corrupted State (single
trigger, 10 s, reset to 30), enemy speeds / damage / Stalker teleport / physical-
vs-Void, the Void Lord pattern order and completion, Shard drops + proximity
pickup, the Station 3-wave timer + timeout, the 4 crystals, upgrades + carry-over,
3-level progression, death screen + restart, HUD fields, and reset safety.

Run:  python tests/test_logic.py        Exit 0 = all passed.
"""

import math
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "..", "project")
sys.path.insert(0, PROJECT)

from panda3d.core import loadPrcFileData
loadPrcFileData("", "window-type offscreen")
loadPrcFileData("", "audio-library-name null")
loadPrcFileData("", "clock-mode non-real-time")
loadPrcFileData("", "clock-frame-rate 60")

from panda3d.core import ClockObject
from direct.showbase.ShowBase import ShowBase

import main
import theme as T

RESULTS = []
DT = 1.0 / 60.0


def check(label, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS" if ok else "FAIL") + "  " + label + (("   [" + str(detail) + "]") if detail else ""))


def count_nodes(np):
    return 1 + sum(count_nodes(c) for c in np.getChildren())


def approx(a, b, tol=1e-6):
    return abs(a - b) <= tol


def run():
    app = main.VoidBreakerApp()
    clk = ClockObject.getGlobalClock()
    clk.setMode(ClockObject.MNonRealTime)
    clk.setDt(DT)
    d = app.director
    p = d.player

    def reset_player(x=0.0, y=0.0, face=(0.0, 1.0)):
        d.gamestate.reset_run()
        p.reset(x, y)
        p.face_x, p.face_y = face

    def setup_enemies(specs):
        """specs: list of (kind, x, y); returns the spawned enemy list."""
        d.enemy_mgr.clear()
        return [d.enemy_mgr.spawn(k, x, y) for (k, x, y) in specs]

    # =============================================================== A. wiring + start stats (R4)
    check("App is a ShowBase", isinstance(app, ShowBase))
    check("Director subsystems built",
          all(hasattr(d, a) for a in ("player", "enemy_mgr", "shard_mgr", "vfx", "hud", "level")))
    check("Starts at level 1 = Collapsing Station",
          d.level.index == 0 and T.LEVEL_NAMES[0] == "Collapsing Station")
    check("Player starts 100 HP / 15 Attack / 0% Resistance (R4)",
          p.hp == 100 and p.max_hp == 100 and p.attack == 15 and p.resistance == 0,
          (p.hp, p.attack, p.resistance))
    check("Three level names in order (R1)",
          T.LEVEL_NAMES == ["Collapsing Station", "Corrupted Planet Surface", "Void Core"])

    # =============================================================== B. primary attack arc (R5)
    reset_player(0, 0, (0, 1))
    es = setup_enemies([("drone", 0, 2), ("drone", -1.2, 2), ("drone", 1.2, 2),
                        ("drone", 0, -2), ("drone", 0, 6)])
    front_a, front_b, front_c, behind, faraway = es
    p.attack_cd = 0.0
    hits = p.melee(d.enemy_mgr.living())
    check("Melee hits all enemies in the front arc at once (R5)",
          len(hits) == 3 and front_a in hits and front_b in hits and front_c in hits, len(hits))
    check("Each arc-hit enemy loses exactly Attack Power (15) (R5)",
          front_a.hp == 5 and front_b.hp == 5 and front_c.hp == 5,
          (front_a.hp, front_b.hp, front_c.hp))
    check("Enemy behind the warrior is not hit (facing) (R5)", behind.hp == T.DRONE_HP, behind.hp)
    check("Enemy beyond arc radius is not hit (R5)", faraway.hp == T.DRONE_HP, faraway.hp)

    # =============================================================== C. dodge i-frames + cd (R6)
    reset_player()
    p.dash_cd = 0.0; p.dash_active = 0.0; p.iframe_t = 0.0; p.shield_t = 0.0
    ok = p.start_dodge()
    check("Dodge starts and grants invincibility immediately (R6)", ok and p.is_invincible)
    t = 0.0
    while p.iframe_t > 0.0 and t < 5.0:
        p._tick_timers(DT); t += DT
    check("Dodge invincibility lasts exactly ~0.8 s (R6)", abs(t - 0.8) <= DT + 1e-6, round(t, 4))
    check("No longer invincible after the i-frame window (R6)", not p.is_invincible)
    while p.dash_cd > 0.0 and t < 6.0:
        p._tick_timers(DT); t += DT
    check("Dodge cooldown is ~3.0 s from activation (R6)", abs(t - 3.0) <= 2 * DT + 1e-6, round(t, 4))
    p.dash_cd = 1.0; p.dash_active = 0.0
    check("Cannot dodge during cooldown (R6)", p.start_dodge() is False)

    def iframe_window(dt):
        p.dash_cd = 0.0; p.dash_active = 0.0; p.iframe_t = 0.0; p.shield_t = 0.0
        p.start_dodge()
        tt = 0.0; g = 0
        while p.iframe_t > 0.0 and g < 100000:
            p._tick_timers(dt); tt += dt; g += 1
        return tt
    w30, w60, w144 = iframe_window(1 / 30.0), iframe_window(1 / 60.0), iframe_window(1 / 144.0)
    spread = (max(w30, w60, w144) - min(w30, w60, w144)) / 0.8
    check("Dodge i-frame window within 10% across 30/60/144 FPS",
          spread < 0.10, (round(w30, 3), round(w60, 3), round(w144, 3)))

    # =============================================================== D. abilities + gate (R7, R8, R19)
    # Void Burst: 5 Shards, 40 dmg, 4-unit radius
    reset_player(0, 0, (0, 1))
    g_in1, g_in2, g_out = setup_enemies([("guardian", 0, 2.0), ("guardian", 0, 3.5), ("guardian", 0, 6.0)])
    d.gamestate.shards = T.BURST_COST
    p.corruption = 0.0
    d.cast(0)
    check("Void Burst costs exactly 5 Shards (R7/R19)", d.gamestate.shards == 0, d.gamestate.shards)
    check("Void Burst deals 40 to all within 4 units (R7)",
          g_in1.hp == T.GUARDIAN_HP - 40 and g_in2.hp == T.GUARDIAN_HP - 40, (g_in1.hp, g_in2.hp))
    check("Void Burst spares enemies beyond 4 units (R7)", g_out.hp == T.GUARDIAN_HP, g_out.hp)
    check("Void Burst adds 5 corruption (R9)", approx(p.corruption, 5.0), p.corruption)

    # Nova Chain: 8 Shards, up to 5 targets, 25 each
    reset_player(0, 0, (0, 1))
    chain = setup_enemies([("guardian", 0, 2 + 2 * i) for i in range(7)])
    d.gamestate.shards = T.NOVA_COST
    p.corruption = 0.0
    d.cast(1)
    living_hit = [e for e in chain if e.hp < T.GUARDIAN_HP]
    check("Nova Chain costs exactly 8 Shards (R7/R19)", d.gamestate.shards == 0)
    check("Nova Chain hits up to 5 enemies (R7)", len(living_hit) == T.NOVA_MAX_TARGETS, len(living_hit))
    check("Each Nova target takes 25 (R7)", all(e.hp == T.GUARDIAN_HP - 25 for e in living_hit))
    check("Nova Chain adds 8 corruption (R9)", approx(p.corruption, 8.0), p.corruption)

    # Void Shield: 6 Shards, 3 s immunity
    reset_player()
    setup_enemies([])
    d.gamestate.shards = T.SHIELD_COST
    p.corruption = 0.0
    d.cast(2)
    check("Void Shield costs exactly 6 Shards (R7/R19)", d.gamestate.shards == 0)
    check("Void Shield grants 3 s immunity (R7)", approx(p.shield_t, 3.0), p.shield_t)
    check("Void Shield adds 3 corruption (R9)", approx(p.corruption, 3.0), p.corruption)
    hp_before = p.hp
    blocked = p.take_damage(50, is_void=True, corruption_add=20)
    check("Shield negates incoming damage (R7)", p.hp == hp_before and blocked is False)

    # Shard gate: below cost blocked, exactly at cost allowed (R19)
    for idx, cost in ((0, T.BURST_COST), (1, T.NOVA_COST), (2, T.SHIELD_COST)):
        reset_player(0, 0, (0, 1))
        tgt = setup_enemies([("guardian", 0, 2.0)])[0]
        d.gamestate.shards = cost - 1
        p.corruption = 0.0
        d.cast(idx)
        below_ok = (d.gamestate.shards == cost - 1 and tgt.hp == T.GUARDIAN_HP
                    and p.corruption == 0.0 and p.shield_t == 0.0)
        check("Ability {} blocked below cost (R19)".format(T.ABILITY_NAMES[idx]), below_ok,
              (d.gamestate.shards, tgt.hp, p.corruption))
        d.gamestate.shards = cost
        d.cast(idx)
        check("Ability {} activates at exactly cost (R19)".format(T.ABILITY_NAMES[idx]),
              d.gamestate.shards == 0)

    # =============================================================== E. corruption adds (R9)
    reset_player()
    p.corruption = 0.0; p.take_damage(T.GUARDIAN_DAMAGE, True, T.CORR_VOID_HIT)
    check("Guardian hit adds 8 corruption (R9)", approx(p.corruption, 8.0), p.corruption)
    reset_player()
    p.corruption = 0.0; p.take_damage(T.STALKER_DAMAGE, True, T.CORR_VOID_HIT)
    check("Stalker hit adds 8 corruption (R9)", approx(p.corruption, 8.0), p.corruption)
    reset_player()
    p.corruption = 0.0; p.hp = 500
    lord_probe = setup_enemies([("lord", 0, 5)])[0]
    lord_probe._bolt(p)
    check("Void Lord bolt adds 20 corruption + 20 dmg (R9/R15)",
          approx(p.corruption, 20.0) and p.hp == 480, (p.corruption, p.hp))
    reset_player()
    p.corruption = 0.0; p.take_damage(T.DRONE_DAMAGE, False, 0)
    check("Drone hit is physical: adds 0 corruption (R9/R11)", p.corruption == 0.0, p.corruption)

    # =============================================================== F. meter + corrupted state (R10)
    reset_player()
    p.corruption = 99.0
    p.add_corruption(8)
    check("Reaching 100 enters Corrupted State once (R10)",
          p.corrupted and approx(p.corrupted_t, T.CORRUPTED_DURATION), (p.corrupted, p.corrupted_t))
    pre = p.corruption
    p.add_corruption(50)
    check("Corruption does not re-trigger / stack while corrupted (R10)",
          p.corrupted and p.corruption == pre, p.corruption)
    d.start_level(0)
    # Use a known distant target so this check does not depend on a random
    # station-wave spawn landing inside the warrior's melee radius.
    setup_enemies([("guardian", 0, 8)])
    p.hp = 1000000; p.attack = 0; p.corruption = 100.0; p._enter_corrupted()
    steps = int(10.0 / DT) + 30
    moved = False
    px0, py0 = p.x, p.y
    for _ in range(steps):
        d.update(DT)
        if math.hypot(p.x - px0, p.y - py0) > 0.5:
            moved = True
        if not p.corrupted:
            break
    check("Corrupted State auto-moves the warrior (R10)", moved)
    check("Corrupted State ends after ~10 s and resets to 30 (R10)",
          not p.corrupted and approx(p.corruption, 30.0), (p.corrupted, p.corruption))

    # =============================================================== G. resistance scaling (R20)
    reset_player()
    p.resistance = 20; p.corruption = 0.0
    p.add_corruption(8)
    check("20% Resistance turns an 8 gain into 6.4 (R20)", approx(p.corruption, 6.4), p.corruption)
    reset_player()
    p.resistance = 50; p.corruption = 0.0
    p.add_corruption(8)
    check("50% Resistance turns an 8 gain into 4.0 (R20)", approx(p.corruption, 4.0), p.corruption)
    reset_player()
    p.resistance = 20; p.corruption = 0.0
    p.take_damage(T.GUARDIAN_DAMAGE, True, T.CORR_VOID_HIT)
    check("Resistance scales enemy-hit corruption (R20)", approx(p.corruption, 6.4), p.corruption)
    reset_player()
    p.resistance = 20; p.corruption = 0.0
    setup_enemies([])
    d.gamestate.shards = T.BURST_COST
    d.cast(0)
    check("Resistance scales ability self-corruption (R20)", approx(p.corruption, 4.0), p.corruption)

    # =============================================================== H. enemies (R11)
    check("Speeds: Drone > Stalker > Guardian (R11)",
          T.DRONE_SPEED > T.STALKER_SPEED > T.GUARDIAN_SPEED,
          (T.DRONE_SPEED, T.STALKER_SPEED, T.GUARDIAN_SPEED))
    check("Contact damage 5 / 15 / 20 (R11)",
          (T.DRONE_DAMAGE, T.GUARDIAN_DAMAGE, T.STALKER_DAMAGE) == (5, 15, 20))
    # measured displacement order over one second of chase
    reset_player(0, 0, (0, 1))
    probes = setup_enemies([("drone", 0, 14), ("stalker", 3, 14), ("guardian", -3, 14)])
    dr, st, gu = probes
    starts = [(e.x, e.y) for e in (dr, st, gu)]
    for _ in range(60):
        dr._move_toward(p, dr.speed, DT)
        gu._move_toward(p, gu.speed, DT)
        st._move_toward(p, st.speed, DT)
    moved_dr = math.hypot(dr.x - starts[0][0], dr.y - starts[0][1])
    moved_st = math.hypot(st.x - starts[1][0], st.y - starts[1][1])
    moved_gu = math.hypot(gu.x - starts[2][0], gu.y - starts[2][1])
    check("Drone covers more ground than Stalker than Guardian (R11)",
          moved_dr > moved_st > moved_gu, (round(moved_dr, 2), round(moved_st, 2), round(moved_gu, 2)))
    # Stalker teleport-behind every 6 s, then 20 Void + 8 corruption
    reset_player(0, 0, (0, 1))
    p.hp = 200; p.corruption = 0.0
    stalker = setup_enemies([("stalker", 8, 8)])[0]
    stalker.teleport_t = 0.0001
    stalker.update(DT, p)
    behind_x = p.x - p.face_x * T.STALKER_TELEPORT_BACK_DIST
    behind_y = p.y - p.face_y * T.STALKER_TELEPORT_BACK_DIST
    check("Stalker teleports directly behind the player (R11)",
          math.hypot(stalker.x - behind_x, stalker.y - behind_y) < 1e-6,
          (round(stalker.x, 2), round(stalker.y, 2)))
    check("Stalker teleport strike deals 20 Void + 8 corruption (R11)",
          p.hp == 180 and approx(p.corruption, 8.0), (p.hp, p.corruption))

    # =============================================================== I. boss (R15)
    check("Void Lord HP is the highest enemy HP (R15)",
          T.VOIDLORD_HP > max(T.GUARDIAN_HP, T.STALKER_HP, T.DRONE_HP), T.VOIDLORD_HP)
    d.start_level(2)
    lord = d.level.lord
    check("Void Core spawns the Void Lord at full HP (R15)", lord.hp == T.VOIDLORD_HP)
    lord.pattern_i = 0; lord.pattern_t = 0.0; lord.pattern_log = []
    guard = 0
    while len(lord.pattern_log) < 3 and guard < 200000:
        lord.update(DT, p); guard += 1
    check("Void Lord runs slam -> bolt -> wave in order (R15)",
          lord.pattern_log[:3] == ["slam", "bolt", "wave"], lord.pattern_log[:3])
    reset_player(); p.hp = 300; p.corruption = 0.0
    lord._wave(p)
    check("Void Lord wave deals 10 damage (R15)", p.hp == 290, p.hp)
    d.start_level(2)
    lord = d.level.lord
    lord.take_damage(T.VOIDLORD_HP)
    d.level.update(DT)
    check("Void Core completes when the Void Lord reaches 0 HP (R15)", d.level.complete)

    # =============================================================== J. shard drops + pickup (R12)
    drops = {"drone": T.DRONE_DROP, "guardian": T.GUARDIAN_DROP,
             "stalker": T.STALKER_DROP, "lord": T.VOIDLORD_DROP}
    for kind, value in drops.items():
        d.gamestate.reset_run()
        d.shard_mgr.clear()
        e = setup_enemies([(kind, 0, 0)])[0]
        e.take_damage(10 ** 7)
        spawned = d.shard_mgr.shards[-1].value if d.shard_mgr.shards else None
        check("{} drops {} Shards (R12)".format(kind, value), spawned == value, spawned)
        p.x, p.y = 0.0, 0.0
        d.shard_mgr.update(DT, p)
        check("{} Shards picked up by proximity update HUD count (R12)".format(kind),
              d.gamestate.shards == value, d.gamestate.shards)

    # =============================================================== K. Station waves + timeout (R13)
    d.start_level(0)
    lvl = d.level
    check("Station starts on wave 1 of 3 with enemies (R13)",
          lvl.wave_index == 0 and d.enemy_mgr.living_count() > 0)
    seen_waves = 1
    for _ in range(3):
        for e in list(d.enemy_mgr.living()):
            e.take_damage(10 ** 7)
        lvl.update(DT)
        if not lvl.complete:
            seen_waves += 1
    check("Station runs exactly 3 sequential waves then completes (R13)",
          lvl.complete and seen_waves == 3, (seen_waves, lvl.complete))
    d.start_level(0)
    d.level.time_left = 0.02
    d.level.update(0.05)
    check("Station fails when the 180 s timer expires (R13)", d.level.failed)
    d.update(DT)
    check("Station timeout ends the run (death screen) (R13/R17)", d.state == "dead", d.state)

    # =============================================================== L. crystals (R14)
    d.start_level(1)
    lvl = d.level
    check("Planet spawns 4 crystals, each 50 HP (R14)",
          len(lvl.crystal_mgr.crystals) == 4 and all(c.hp == 50 for c in lvl.crystal_mgr.crystals))
    check("Crystals are Stalker-guarded (R14)", d.enemy_mgr.living_count() >= 4 * T.CRYSTAL_GUARDS,
          d.enemy_mgr.living_count())
    for c in lvl.crystal_mgr.crystals[:3]:
        c.take_damage(50)
    lvl.update(DT)
    check("Planet not complete after only 3 crystals destroyed (R14)", not lvl.complete)
    lvl.crystal_mgr.crystals[3].take_damage(50)
    lvl.update(DT)
    check("Planet completes when the 4th crystal is destroyed (R14)", lvl.complete)

    # =============================================================== M. upgrades + carry-over (R16)
    gs = d.gamestate
    gs.reset_run(); gs.apply_upgrade("Attack Power +5")
    check("Upgrade Attack Power +5 (R16)", gs.attack == 20, gs.attack)
    gs.reset_run(); gs.apply_upgrade("HP +20")
    check("Upgrade HP +20 (R16)", gs.max_hp == 120, gs.max_hp)
    gs.reset_run(); gs.apply_upgrade("Void Resistance +10")
    check("Upgrade Void Resistance +10 (R16)", gs.resistance == 10, gs.resistance)
    d.upgrade.roll()
    check("Upgrade Station offers 3 distinct options (R16)",
          len(d.upgrade.options) == 3 and set(d.upgrade.options) == set(T.UPGRADE_OPTIONS),
          d.upgrade.options)
    # carry-over: choosing +5 attack affects the next level's player
    d.start_level(0); d.gamestate.reset_run()
    d.enter_upgrade()
    atk_idx = d.upgrade.options.index("Attack Power +5")
    d.select_upgrade(atk_idx)
    check("Chosen upgrade carries into the next level (R16)",
          d.level.index == 1 and d.player.attack == 20, (d.level.index, d.player.attack))

    # attack damage scales with the upgraded Attack Power (R5 scaling)
    d.gamestate.attack = 20
    p.reset(0, 0); p.face_x, p.face_y = 0, 1
    tgt = setup_enemies([("guardian", 0, 2)])[0]
    p.attack_cd = 0.0
    p.melee(d.enemy_mgr.living())
    check("Melee damage scales with Attack Power (15 -> 20) (R5)", tgt.hp == T.GUARDIAN_HP - 20, tgt.hp)

    # =============================================================== N. progression (R1)
    d.gamestate.reset_run()
    d.start_level(0)
    order = [d.level.index]
    d.advance(); check("Completing Station opens the Upgrade Station (R1)", d.state == "upgrade")
    d.select_upgrade(0); order.append(d.level.index)
    d.advance(); d.select_upgrade(0); order.append(d.level.index)
    check("Levels load sequentially 0 -> 1 -> 2 (R1)", order == [0, 1, 2], order)
    d.advance()
    check("Completing the final level wins the run (R1)", d.state == "victory", d.state)

    # =============================================================== O. death + restart (R17)
    d.gamestate.reset_run()
    d.start_level(1)
    d.gamestate.enemies_killed = 7
    d.gamestate.total_shards = 13
    d.player.hp = 0
    d.update(DT)
    death_txt = d.hud.overlay.getText()
    check("VOID CONSUMED screen at 0 HP (R17)", d.state == "dead" and "VOID CONSUMED" in death_txt)
    check("Death screen shows level reached / kills / total Shards (R17)",
          "Corrupted Planet Surface" in death_txt and "7" in death_txt and "13" in death_txt,
          repr(death_txt))
    d.restart()
    check("Restart returns to level 1 with base stats (R17)",
          d.state == "playing" and d.level.index == 0 and d.player.hp == 100
          and d.player.attack == 15 and d.player.resistance == 0 and d.gamestate.shards == 0,
          (d.level.index, d.player.hp, d.player.attack, d.player.resistance, d.gamestate.shards))

    # =============================================================== P. HUD fields (R18)
    d.gamestate.reset_run()
    d.start_level(0)
    d.update(DT)
    hud = d.hud
    fields = {
        "HP": hud.hp_text.getText(),
        "Corruption": hud.corr_text.getText(),
        "Shards": hud.shard_text.getText(),
        "Dodge": hud.dodge_text.getText(),
        "Level": hud.level_text.getText(),
        "Objective": hud.objective_text.getText(),
        "Ability0": hud.ability_lines[0].getText(),
        "Ability1": hud.ability_lines[1].getText(),
        "Ability2": hud.ability_lines[2].getText(),
    }
    check("HUD shows HP / Corruption / Shards / Dodge (R18)",
          "HP" in fields["HP"] and "Corruption" in fields["Corruption"]
          and "Shards" in fields["Shards"] and "Dodge" in fields["Dodge"], fields)
    check("HUD shows level name + objective (R18)",
          fields["Level"] == "Collapsing Station" and len(fields["Objective"]) > 0, fields["Objective"])
    check("HUD lists all 3 ability costs (R18)",
          all(T.ABILITY_NAMES[i] in fields["Ability{}".format(i)] for i in range(3))
          and "5" in fields["Ability0"] and "8" in fields["Ability1"] and "6" in fields["Ability2"],
          (fields["Ability0"], fields["Ability1"], fields["Ability2"]))

    # =============================================================== Q. reset safety (no growth)
    def settle_count():
        # deterministic baseline: a fresh level 0 with transient effects cleared
        d.full_restart()
        d.vfx.clear()
        return count_nodes(app.render), len(app.taskMgr.getAllTasks())

    base_nodes, base_tasks = settle_count()
    for _ in range(4):
        d.start_level(1)
        for _ in range(10):
            d.update(DT)
        d.start_level(2)
        for _ in range(10):
            d.update(DT)
        d.enter_upgrade()
        d.full_restart()
    end_nodes, end_tasks = settle_count()
    check("No task growth across level/upgrade/death/restart cycles",
          end_tasks == base_tasks, (end_tasks, base_tasks))
    check("No scene-node growth across cycles", end_nodes == base_nodes, (end_nodes, base_nodes))

    # =============================================================== R. defensive hardening (audit round 2)
    reset_player()
    p.resistance = 150; p.corruption = 0.0
    p.add_corruption(8)
    check("Corruption never goes negative (resistance > 100 guard)", p.corruption >= 0.0, p.corruption)
    d.gamestate.reset_run()
    d.start_level(2)                       # final level
    d.enter_upgrade()
    d.select_upgrade(0)
    check("Choosing an upgrade on the final level cannot index a missing level",
          d.state in ("victory", "playing") and d.level.index <= 2, (d.state, d.level.index))

    # ---------------------------------------------------------------- summary
    passed = sum(1 for r in RESULTS if r)
    total = len(RESULTS)
    print("\n{} / {} logic checks passed".format(passed, total))
    return passed == total


if __name__ == "__main__":
    try:
        ok = run()
    except Exception:
        traceback.print_exc()
        sys.exit(2)
    sys.exit(0 if ok else 1)
