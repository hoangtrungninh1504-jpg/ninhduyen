"""Đo lún và hở giữa các diễn viên trên chính lưới Blender đã cử động (không dùng phép tính của tua_nhau.py)."""
import math
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def luoi(nv, dg):
    """(đỉnh, tam giác) ngoài đời của một diễn viên ở khung hiện tại; bỏ đuôi, râu, đồ cầm tay."""
    V, Ts, n = [], [], 0
    for o in [*(o for o, _ in nv.t.da), *(o for o, k in nv.t.cung if o.type == 'MESH' and '_vat_' not in o.name)]:
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, 'i'); me.loop_triangles.foreach_get('vertices', t)
        M = np.array(e.matrix_world); V.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); Ts.append(t.reshape(-1, 3)+n); n += len(V[-1]); e.to_mesh_clear()
    return np.concatenate(V), np.concatenate(Ts)


def trong(W, S, P):
    """Số vòng quấn của lưới quanh từng điểm: trên 0,5 là nằm bên trong (lưới hở cổ áo, nhiều lớp vẫn đúng)."""
    a, b, c = (W[S[:, k]][None]-P[:, None] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    t = np.einsum('ijk,ijk->ij', a, np.cross(b, c)); m = la*lb*lc+(a*b).sum(2)*lc+(b*c).sum(2)*la+(c*a).sum(2)*lb; return np.arctan2(t, m).sum(1)/(2*math.pi)


def le(b, p):
    """Có tia nào bắn từ p cắt vỏ của b số lẻ lần không."""
    for d in ((.31, .22, .925), (-.71, .53, .46), (.12, -.83, .55)):
        d = Vector(d).normalized(); q = Vector(p); k = 0
        for _ in range(40):
            h = b.ray_cast(q, d)
            if h[0] is None: break
            k += 1; q = h[0]+d*1e-4
        if k % 2: return True
    return False


def cap(A_, B_):
    """(lún sâu nhất, khoảng hở nhỏ nhất, chỗ lún) mét giữa hai lưới."""
    lun, ho, cho = 0., 9., None
    for (V, _), (W, S) in ((A_, B_), (B_, A_)):
        b = BVHTree.FromPolygons(W.tolist(), S.tolist()); lo, hi = W.min(0)-.05, W.max(0)+.05; g = V[((V > lo) & (V < hi)).all(1)]
        if not len(g): ho = min(ho, .05); continue
        d = np.array([b.find_nearest(Vector(p))[3] for p in g]); ho = min(ho, float(d.min())); o = np.argsort(-d)
        for i in o:      # từ điểm xa mặt nhất trở vào; dò nhanh bằng tia rồi xác nhận bằng số vòng quấn
            if d[i] <= max(lun, .002): break
            if le(b, g[i]) and abs(trong(W, S, g[i:i+1])[0]) > .5: lun, cho = float(d[i]), g[i]; break
    return lun, ho, cho


def do(ds, khung):
    """{(i, j): (lún, hở)} ở một khung, và độ chìm xuống đất từng con."""
    bpy.context.scene.frame_set(khung); dg = bpy.context.evaluated_depsgraph_get(); L = [luoi(x, dg) for x in ds]; ra = {}
    for i in range(len(ds)):
        for j in range(i): ra[j, i] = cap(L[i], L[j])
    return ra, [float(-v[:, 2].min()) for v, _ in L]


def phan(nv, khop, dg):
    """Đỉnh ngoài đời của phần da mà xương trong khop kéo nhiều nhất."""
    V = []
    for o, W in [*nv.t.da, *((o, {k: None}) for o, k in nv.t.cung if o.type == 'MESH' and '_vat_' not in o.name and k in khop)]:
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); M = np.array(e.matrix_world); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; e.to_mesh_clear(); ten = list(W)
        if W[ten[0]] is None: V.append(v); continue
        B = np.stack([np.asarray(W[k], float) for k in ten], 1); assert len(B) == len(v); V.append(v[np.isin(np.array(ten)[B.argmax(1)], khop)])
    return np.concatenate(V)


def cham_phan(A_, nv, khop, khung):
    """Con A_ cách phần thân khop của nv bao nhiêu mét."""
    bpy.context.scene.frame_set(khung); dg = bpy.context.evaluated_depsgraph_get(); b = BVHTree.FromPolygons(*(x.tolist() for x in luoi(A_, dg))); return min(b.find_nearest(Vector(p))[3] for p in phan(nv, khop, dg))
