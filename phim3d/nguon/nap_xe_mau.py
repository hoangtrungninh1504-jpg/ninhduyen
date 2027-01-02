"""Đổi tệp .glb một chiếc xe tách mảnh (thân, hàm dưới, bánh) thành bộ phận ghép cho xe_quai.py. Chỉ chạy lúc thêm mẫu mới, app không dùng tới.

    python nap_xe_mau.py <xe.glb> <ra.npz> [tỉ lệ]
Hình sơn dán bằng ảnh được đổi thành màu từng đỉnh. Mỗi mảnh: tên bộ phận, đỉnh, mặt, pháp tuyến góc, vật liệu, màu đỉnh nếu có."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import numpy as np


def manh(me):
    """Số đảo của từng mặt: các mặt dính nhau (kể cả đỉnh trùng chỗ) là một đảo."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(me.vertices); v = np.empty(n*3); me.vertices.foreach_get('co', v); _, g = np.unique(np.round(v.reshape(-1, 3), 4), axis=0, return_inverse=True); g = g.ravel(); F = [tuple(p.vertices) for p in me.polygons]
    a = np.concatenate([[f[0]]*len(f) for f in F]); b = np.concatenate(F); c = connected_components(coo_matrix((np.ones(len(a)), (g[a], g[b])), shape=(g.max()+1,)*2), directed=False)[1]; return v.reshape(-1, 3), F, np.array([c[g[f[0]]] for f in F])


def ten_bo(goc, vl, lo, hi):
    """Mảnh này thuộc bộ phận nào. lo, hi: hộp bao theo mét của tệp gốc."""
    x = 'T' if lo[0] > -.05 else 'P' if hi[0] < .05 else ''; t = (lo+hi)/2
    if goc.startswith('Banh'): return 'banh' if 'truoc_P' in goc else None
    if goc == 'Ham_duoi': return 'ham'
    if goc == 'Lua_ong_xa': return 'lua'
    if goc == 'Xe': return 'truc'
    if vl == 'Mat': return 'mat_'+x
    if vl == 'Dong_tu' and lo[1] < -2.4 and .3 < abs(t[0]) < .6: return 'nguoi_'+x
    if vl == 'Son_tron' and hi[1] < -2.0 and lo[2] > 2.28 and hi[2] > 2.8: return 'may_'+x
    if vl == 'Den' and lo[1] < -2.4 and hi[2] > 2.9: return 'may_'+x
    if vl == 'Sung': return 'sung'
    if vl == 'Son_tron' and lo[1] > 1.3 and hi[2] > 3.4: return 'vay'
    if lo[2] > 3.5 and -.5 < t[1] < .3 and abs(t[0]) < .55: return 'den'
    if lo[1] > -2.1 and hi[1] < -.35 and lo[2] > 2.62 and abs(t[0]) < 1.15 and not (vl == 'Den' and abs(t[0]) > .9): return 'dong_co'
    if vl == 'Thep' and abs(t[0]) > 1.0 and hi[2] > 2.55: return 'gai'
    return 'than'


def chay(vao, ra, ti_le=.745):
    canh_moi(); bpy.ops.import_scene.gltf(filepath=vao); bpy.context.view_layer.update(); D = {}; vls = []; dem = {}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        goc = o.parent.name if o.parent else o.name; m = o.data.materials[0]; vl = m.name.split('.')[0]; anh = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None); me = o.data
        if anh:
            md = o.modifiers.new('s', 'SUBSURF'); md.subdivision_type = 'SIMPLE'; md.levels = 1; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            W, H = anh.size; px = np.array(anh.pixels[:], 'f4').reshape(H, W, 4)[..., :3]; uv = np.empty(len(me.loops)*2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); c = px[np.clip((uv[:, 1]*H).astype(int), 0, H-1), np.clip((uv[:, 0]*W).astype(int), 0, W-1)]; c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
            L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); mau = np.zeros((len(me.vertices), 3)); k = np.zeros(len(mau)); np.add.at(mau, L, c); np.add.at(k, L, 1); mau /= np.maximum(k, 1)[:, None]
        else: mau = None
        v, F, dao = manh(me); M = np.array(o.matrix_world); v = v@M[:3, :3].T+M[:3, 3]; N = np.empty(len(me.vertices)*3); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)@M[:3, :3].T
        for d in np.unique(dao):
            fs = [F[i] for i in np.flatnonzero(dao == d)]; u = np.unique(np.concatenate(fs)); b = ten_bo(goc, vl, v[u].min(0), v[u].max(0))
            if b is None: continue
            doi = {int(a): i for i, a in enumerate(u)}; T = [(f[0], f[i], f[i+1]) for f in fs for i in range(1, len(f)-1)]; dem.setdefault((b, vl), []).append((v[u]*ti_le, np.array([[doi[int(q)] for q in t] for t in T]), N[u], None if mau is None else mau[u]))
    for i, ((b, vl), ds) in enumerate(sorted(dem.items())):
        n = np.cumsum([0]+[len(q[0]) for q in ds]); D[f'{b}|{vl}|v'] = np.vstack([q[0] for q in ds]).astype('f4'); D[f'{b}|{vl}|f'] = np.vstack([q[1]+k for q, k in zip(ds, n)]).astype('i4'); D[f'{b}|{vl}|n'] = (np.vstack([q[2] for q in ds])*127).round().astype('i1')
        if ds[0][3] is not None: D[f'{b}|{vl}|c'] = (np.clip(np.vstack([q[3] for q in ds]), 0, 1)**.5*255).round().astype('u1')
        print(f'{b:10} {vl:10} {len(ds):3} mảnh {n[-1]:6} đỉnh')
    for o in bpy.data.objects:
        if o.type == 'EMPTY': D['goc|'+o.name] = np.array(o.matrix_world.translation)*ti_le
    np.savez_compressed(ra, **D); print(round(os.path.getsize(ra)/1e6, 2), 'MB')


if __name__ == '__main__': chay(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:4]))
