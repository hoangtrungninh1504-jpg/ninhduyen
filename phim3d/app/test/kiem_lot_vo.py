"""Người cao lên, xuống xe có mui: giày không thò qua vỏ trước, đầu không lòi qua nóc, vách trên cửa. Điểm da nào bị vỏ xe ngăn với khớp liền trước của chính nó là đang xuyên vỏ;
chỗ nào lúc ngồi yên đã chìm sẵn (bàn chân sau gờ sàn, mắt không thấy) thì không tính.
    python kiem_lot_vo.py [--het]      -> dòng đầu là JSON {xe/chỗ/người: [phần da chìm lớn nhất %, giây, lúc nào và bộ phận, mức chìm cộng theo thời gian]}; --het: mọi chỗ, thêm người"""
import json, os, sys
sys.path.insert(0, os.environ.get('NTV_NGUON') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, phim, len_xe as LX, nv_ghep
from mathutils.bvhtree import BVHTree
from mathutils import Vector
phim.canh_bao = lambda c: None
HET = '--het' in sys.argv; XE = ('lam_lam', 'bac_buyt', 'cuu_hoa', 'ben_ut', 'canh_sat', 'cuu_thuong', 'may_xuc', 'tau_hoa', 'gio'); KINH = ('gio',); AI = ('ong_noi', 'anh_tuan', 'Hươu Cao Ráo')+(('co_lan',) if HET else ())
HAN = 4.5      # phần trăm da chìm nhân với số giây chìm: cả đầu lòi ra một phần mười giây là 5
LIEN = (('co_chan', 'goi'), ('mui_chan', 'goi'), ('ban_chan', 'goi'), ('goi', 'hang'))

def vo(x, kinh=False):
    """Cây tam giác vỏ xe trong hệ gốc xe; kinh: chỉ lấy tấm kính chắn gió của xe mui trần."""
    phim.bpy.context.view_layer.update(); V, F, n = [], [], 0
    for o in x.xe.children_recursive:
        ten = o.name.split('.')[0]
        if o.type != 'MESH' or not ten.endswith('_CHITIET' if kinh else '_VO'): continue
        M = np.linalg.inv(np.array(x.xe.matrix_world))@np.array(o.matrix_world); v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); V.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); k = [m and m.name.split('.')[0].endswith('_kinh') for m in o.data.materials]
        F += [tuple(a+n for a in p.vertices) for p in o.data.polygons if not kinh or k[p.material_index]]; n += len(v)//3
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), F)

def do(a, cay, r, ky=0, kinh=False):      # kinh: đo cả cẳng chân duỗi sang bên kia kính, tính từ hông
    q = a._dung_san(); X = a.X; T = q['T']; M = q['R'].ma_tran(); D, J, W = a._mau_da(); P = q['R'].P; C = r.duong(T, False).W; dau = X.so('dau'); cap = []
    for i, t in enumerate(X.ten[j] for j in J[np.arange(len(J)), W.argmax(1)]):
        g = next((g for c, g in LIEN if t.startswith(c)), None); g = g and f'{g}_{"T" if "T" in t.split("_") else "P"}' or ('hong' if t.startswith(('nguc', 'lung')) else None)
        if g: cap.append((i, X.so(g)))
    if kinh: cap = [(i, X.so('hong')) for i, _ in cap]; cap_chan = [i for i, t in enumerate(X.ten[j] for j in J[np.arange(len(J)), W.argmax(1)]) if t.startswith(('co_chan', 'mui_chan', 'ban_chan', 'goi'))]; cap = [c for c in cap if c[0] in set(cap_chan)]+[c for c in cap if c[0] not in set(cap_chan)]
    cap.sort(key=lambda c: not kinh and X.ten[c[1]] == 'hong'); m2 = len(cap_chan) if kinh else sum(X.ten[g] != 'hong' for _, g in cap); k, goc = np.array(cap).T; V = np.concatenate([nv_ghep._dinh(o) for o in a.t.dau_vat]); c = X.tam_dau; n_ = np.linalg.norm(V-c, axis=1); V = V[(n_ < 1.35*X.co_mat) & (V[:, 2] > c[2]-.5*X.co_mat)]; V = V[::max(1, len(V)//90)]; V = np.c_[V, np.ones(len(V))]
    def chim(i):
        ve = lambda p: ((a._nghieng[i]@(p*a.co*a._co_xe[i]).T).T+q['pos'][i]-C[i][:3, 3])@C[i][:3, :3]
        p = ve(np.concatenate([np.einsum('vkab,vb,vk->va', M[i][J[k]], D[k], W[k]), np.einsum('ab,vb->va', M[i][dau], V)])); o = ve(np.concatenate([P[i, goc], np.repeat(P[i, X.so('nguc')][None], len(V), 0)])); ra = []
        for e, g in zip(p, o): d = e-g; l = float(np.linalg.norm(d)); h = cay.ray_cast(Vector(g), Vector(d/l), l)[3]; ra.append(h is not None and l-h > .02)
        return np.array(ra)
    yen = ~chim(int((r.t1+.02)*24)+2); m = len(k); tot = (0., 0., ''); tb = 0.
    for i in np.flatnonzero((T > r.t0) & (T < r.t1+.1) | (T > r.t2) & (T < r.t3)):
        s = chim(i) & yen; len_ = T[i] < r.t1+.1; x, y = 100*s[:m2].mean(), 100*max(s[m:].mean(), s[m2:m].mean()); tb += (x+y)/2/24
        if ky > 1: print(f'{T[i]-r.t0:.2f} chân {x:.0f} đầu {y:.0f}', end=' | ')
        if max(x, y) > tot[0]: tot = round(float(max(x, y)), 1), round(float(T[i]-(r.t0 if len_ else r.t2)), 2), ('lên ' if len_ else 'xuống ')+('chân' if x > y else 'đầu, thân')
    return (*tot, round(float(tb), 2)) if ky else tot

if __name__ == '__main__':
    ra = {}
    for k in XE:
        p = phim.Phim('phong', giay=4); x = p.them(k, s=60, lan=0, toc_do=0); cho = [c for c, v in LX.cac_cho(x).items() if v.get('tran') or k in KINH]; cay = None
        for c in cho if HET else cho[:2]:
            for n in AI: cx, cy = LX.cac_cho(x)[c]['cua']; a = p.dien_vien(n, s=60-cy, ngang=cx); t = a.len_xe(.1, x, c); a.xuong_xe(t+.2); cay = cay or vo(x, k in KINH); ra[f'{k}/{c}/{n}'] = do(a, cay, a.chuyen_xe[0], 1, k in KINH); p.nv.remove(a)
    print(json.dumps(ra, ensure_ascii=False)); loi = {k: v for k, v in ra.items() if v[3] > HAN or k.split('/')[0] in KINH and v[0] > 1.5}; print('\n'.join(f'{k}: {v}' for k, v in loi.items()) or 'ĐẠT'); sys.exit(bool(loi))
