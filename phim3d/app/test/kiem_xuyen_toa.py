"""Lên, xuống toa sau tàu hỏa: phần nhiều nhất của thân người nằm trong vách toa ở một khung."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import len_xe as LX
from phim import Phim

def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

def do(xe, cho, nguoi):
    p = Phim('phong', giay=7); x = p.them(xe, s=60, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)[cho]['cua']; a = p.dien_vien(nguoi, s=60-cy-1, ngang=cx*1.3); t = a.len_xe(.1, x, cho); a.xuong_xe(t+.6)
    p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(60, 0, 1), 30); p.hoan_tat(); r = a.chuyen_xe[0]; vo = next(o for o in x.xe.children_recursive if o.type == 'MESH' and o.name.split('.')[0].endswith('_VO')); cay = None; ra = []
    for t in np.r_[np.arange(r.t0+.2, r.t1, 1/24), np.arange(r.t2+.15, r.t3, 1/24)]:
        bpy.context.scene.frame_set(round(t*24)+1); dg = bpy.context.evaluated_depsgraph_get(); cay = cay or BVHTree.FromObject(vo, dg); I = np.array(vo.evaluated_get(dg).matrix_world.inverted()); V = np.concatenate([dinh(o, dg)[::9] for o in a.luoi])@I[:3, :3].T+I[:3, 3]
        n = 0
        for q in map(Vector, V): P, N, _, xa = cay.find_nearest(q); n += xa > .04 and (q-P).dot(N) < 0
        ra.append(n/len(V))
    return max(ra)

if __name__ == '__main__':
    loi = []
    for cho in ('sau', 'sau_2'):
        for n in ('anh_tuan', 'be_na'): v = do('tau_hoa', cho, n); print(cho, n, round(v, 3)); loi += [f'{n} lên ghế {cho}: {v*100:.0f}% thân xuyên vách toa'] if v > .03 else []
    assert not loi, loi
