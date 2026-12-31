"""Phòng chụp: nền cỏ phẳng, trời xanh nhạt, dùng để xem thử nhân vật tự tạo."""
import bpy, math
from chung import *

DAI = 600


def duong(s): return Vector((0., -float(s), 0.)), 0.


def dung(col):
    s = bpy.context.scene
    vat_the('San', mesh('San', [(-400, -900, 0), (400, -900, 0), (400, 300, 0), (-400, 300, 0)], [(0, 1, 2, 3)], [vat_lieu('San', (.40, .62, .30), .8)]), col)
    w = bpy.data.worlds.new('Phong'); s.world = w; w.use_nodes = True
    n = w.node_tree.nodes['Background']; n.inputs[0].default_value = (.50, .70, .95, 1); n.inputs[1].default_value = .8
    mat_troi(48, 38, 3.4, goc_mem=1.5, col=col)
    return {'duong': duong, 'dai': DAI}
