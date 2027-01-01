"""Đặt đồ bên đường trong rừng: đứng trên đất chứ không trên đỉnh cọc tiêu, không chạm cọc hay rào, không lơ lửng."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from phim import Phim
p = Phim('rung', giay=2); K = p.kho_tn; loi = []
cay = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [f.vertices[:] for f in o.data.polygons]) for o in (bpy.data.objects[t] for t in ('CocTieu', 'HangRao'))]
dat = [bpy.data.objects[t] for t in ('DiaHinh', 'MatDuong')]


def cao(x, y, z):
    """Mặt đất thật, chỉ tính địa hình và mặt đường."""
    from mathutils import Vector
    ra = []
    for o in dat:
        m = o.matrix_world.inverted(); k, c, _, _ = o.ray_cast(m @ Vector((x, y, z + 3)), (m.to_3x3() @ Vector((0, 0, -1))).normalized())
        if k: ra.append((o.matrix_world @ c).z)
    return max(ra)


# ở mét 90 và 288 hai bên đường có cọc tiêu ngay lề 5,3 m; mét 260 lều nằm giữa cọc và rào
for ma, q, n in (('dv_dongho', 288, 5.3), ('dv_dongho', 288, -5.3), ('dv_banhkm', 90, 5.6), ('dv_banhkm', 90, -5.6), ('dv_leutri', 260, 6.7), ('dv_leutri', 129, 6.7), ('dv_caythg', 200, 7.), ('dv_bongda', 150, 5.5)):
    K.do_vat(ma, q, n, 0., 1., 0., None); o = K.vat[-1]['o']; bpy.context.view_layer.update(); W = [o.matrix_world @ v.co for v in o.data.vertices]; L = np.array([v.co[:] for v in o.data.vertices]); ten = f'{ma} mét {q} ngang {n}'
    if any(BVHTree.FromPolygons(W, [f.vertices[:] for f in o.data.polygons]).overlap(c) for c in cay): loi.append(f'{ten}: chạm cọc hoặc rào')
    h = [cao(W[i].x, W[i].y, o.location.z) - W[i].z for i in np.nonzero(L[:, 2] < .05 * L[:, 2].max() + .02)[0][::7]]
    if max(h) < -.02: loi.append(f'{ten}: lơ lửng {-max(h):.2f} m')
    if max(h) > .35: loi.append(f'{ten}: lún {max(h):.2f} m')
    P = p.ven_duong(q, n, 0); d = math.hypot(o.location.x - P.x, o.location.y - P.y)
    if d > 2.7: loi.append(f'{ten}: bị dời {d:.1f} m')
    if ma == 'dv_bongda' and d > 1e-3: loi.append(f'{ten}: chỗ trống mà vẫn bị dời')
print(json.dumps(dict(so=len(K.vat), loi=loi), ensure_ascii=False))
