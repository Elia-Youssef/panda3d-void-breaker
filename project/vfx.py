"""Void Breaker - transient visual effects.

Short-lived display nodes (the melee swing wedge, the Void Burst ring, the Nova
Chain links, the Void Lord bolt and sweeping wave, hit flashes) each carry their
own lifetime and are removed when it expires. This layer is purely cosmetic: it
never reads or writes any gameplay number, so the simulation stays headless-clean
and reset hygiene is simple (clear() drops every live effect node).
"""

from panda3d.core import LineSegs, NodePath, TransparencyAttrib

import theme as T
import geom


class VfxManager:
    def __init__(self, parent):
        self.parent = parent
        self.effects = []            # list of [node, time_left]

    def _add(self, node, life):
        node.reparentTo(self.parent)
        node.setTransparency(TransparencyAttrib.MAlpha)
        node.setLightOff()
        self.effects.append([node, life])
        return node

    def arc_swing(self, x, y, heading):
        node = geom.make_arc_fan("vfx-arc", T.ATTACK_ARC_RADIUS,
                                 T.ATTACK_ARC_HALF_ANGLE, T.COL_ARC)
        node.setPos(x, y, 0.0)
        node.setH(heading)
        self._add(node, 0.14)

    def burst(self, x, y):
        node = geom.make_ring("vfx-burst", T.BURST_RADIUS, T.COL_BURST, 48, 0.35, 0.05)
        node.setPos(x, y, 0.0)
        self._add(node, 0.30)

    def nova_links(self, points):
        ls = LineSegs("vfx-nova")
        ls.setColor(*T.COL_NOVA)
        ls.setThickness(3.0)
        if points:
            ls.moveTo(points[0][0], points[0][1], 0.6)
            for px, py in points[1:]:
                ls.drawTo(px, py, 0.6)
        self._add(NodePath(ls.create()), 0.25)

    def bolt(self, x0, y0, x1, y1):
        ls = LineSegs("vfx-bolt")
        ls.setColor(*T.COL_BOLT)
        ls.setThickness(4.0)
        ls.moveTo(x0, y0, 0.6)
        ls.drawTo(x1, y1, 0.6)
        self._add(NodePath(ls.create()), 0.2)

    def wave_band(self, x, y):
        node = geom.make_ring("vfx-wave", T.LORD_SLAM_RADIUS * 1.4, T.COL_WAVE, 56, 0.5, 0.05)
        node.setPos(x, y, 0.0)
        self._add(node, 0.4)

    def flash(self, x, y, color=T.COL_FLASH):
        node = geom.make_disc("vfx-flash", 0.6, color, 18, 0.07)
        node.setPos(x, y, 0.0)
        self._add(node, 0.12)

    def update(self, dt):
        live = []
        for pair in self.effects:
            pair[1] -= dt
            if pair[1] <= 0.0:
                pair[0].removeNode()
            else:
                live.append(pair)
        self.effects = live

    def clear(self):
        for node, _ in self.effects:
            node.removeNode()
        self.effects = []
