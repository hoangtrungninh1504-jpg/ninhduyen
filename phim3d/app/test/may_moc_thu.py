"""Tạo dáng thử cho nguon/may_moc.py: xoay khớp theo trọng số rồi vẽ bằng máy vẽ nhanh của app.

    python may_moc_thu.py <thư mục ra> '<json>'
json: {"rong", "cao", "o": [{"ct": "tên mẫu" hoặc công thức, "dang": "dung", "nut": {...}, "xoay": độ, "goc": [x, y]}], "may": [x, y, z], "dich": [x, y, z], "tieu_cu": 50}
Ghi canh.json, canh.bin; vẽ ảnh bằng may_moc_ve.mjs."""
import sys, os, json, time
NG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'); sys.path.insert(0, NG)
import bpy, numpy as np
from math import radians as rad, cos, sin, pi
import chung, thu, xuat_nhanh, may_moc as mm
from mathutils import Matrix, Vector
A = np.array

def hai(**k): return {f'{a}_{t}': (v[0], v[1]*s, v[2]*s) for a, v in k.items() for t, s in (('T', 1), ('P', -1))}
def ngon(cong): return {f'ngon_{n}_{t}_{i}': (0, cong*s, 0) for n in ('tro', 'giua', 'ut') for t, s in (('T', 1), ('P', -1)) for i in (1, 2)}
DANG = {
    'T': {}, 'dung': dict(hai(vai=(0, 68, 0), khuyu=(0, 6, -22)), **ngon(18)),
    'vay': dict(hai(vai=(0, 68, 0), khuyu=(0, 6, -22)), vai_P=(0, 38, 0), khuyu_P=(0, 62, 0), dau=(0, 8, 0), nguc=(0, 5, 0), **ngon(8)),
    'gap': dict(hai(vai=(0, 55, 0), khuyu=(0, 0, -115), co_tay=(0, 25, 0), hang=(-85, 0, 0), goi=(95, 0, 0), co_chan=(-12, 0, 0)), nguc=(12, 0, 0), dau=(-8, 0, 0), **ngon(60)),
    'di': dict(vai_T=(0, 66, 38), khuyu_T=(0, 0, -30), vai_P=(0, -66, 38), khuyu_P=(0, 0, 45), hang_T=(28, 0, 0), goi_T=(18, 0, 0), mui_chan_T=(-25, 0, 0), hang_P=(-34, 0, 0), goi_P=(12, 0, 0), co_chan_P=(-10, 0, 0), nguc=(4, 0, -6), dau=(0, 0, 6), **ngon(30)),
    'nhay': dict(hai(vai=(0, -52, 0), khuyu=(0, -28, 0), hang=(-30, -14, 0), goi=(55, 0, 0), mui_chan=(18, 0, 0)), nguc=(-8, 0, 0), dau=(-10, 0, 0), **ngon(-4)),
    'nghieng': dict(hai(vai=(0, 40, 0), khuyu=(0, 0, -70)), lung=(0, 10, 12), nguc=(0, 12, 14), co=(0, 8, 8), dau=(0, 12, 12), **ngon(25)),
    'chong_hong': dict(hai(vai=(0, 48, 28), khuyu=(0, 78, -40), hang=(0, -8, 0)), dau=(0, -8, 0), **ngon(40)),
    'nam_tay': dict(hai(vai=(0, 20, -62), khuyu=(0, 0, -35)), **{f'ngon_{n}_{t}_{i}': (0, 82*s, 0) for n in ('tro', 'giua', 'ut') for t, s in (('T', 1), ('P', -1)) for i in (1, 2)}, ngon_cai_T_1=(30, 40, 20), ngon_cai_P_1=(30, -40, -20))}
CHA = dict(lung='hong', nguc='lung', co='nguc', dau='co'); CHA.update({f'{a}_{t}': (f'{b}_{t}' if b in ('vai', 'khuyu', 'co_tay', 'hang', 'goi', 'co_chan') else b) for t in 'TP' for a, b in (('vai', 'nguc'), ('khuyu', 'vai'), ('co_tay', 'khuyu'), ('ban_tay', 'co_tay'), ('hang', 'hong'), ('goi', 'hang'), ('co_chan', 'goi'), ('mui_chan', 'co_chan'))})
for t in 'TP':
    for n in ('cai', 'tro', 'giua', 'ut'): CHA[f'ngon_{n}_{t}_1'] = 'ban_tay_'+t; CHA[f'ngon_{n}_{t}_2'] = f'ngon_{n}_{t}_1'
CHA.update(duoi_1='hong', duoi_2='duoi_1', duoi_3='duoi_2', duoi_4='duoi_3')

def xoay3(d): return mm.Rz(rad(d[2]))@mm.Ry(rad(d[1]))@mm.Rx(rad(d[0]))
def khop_xoay(r, dang):
    """{khớp: (R, t)}: điểm gốc p -> R p + t."""
    d = dict(dang); K, C, ra = r['khop'], dict(CHA, **r['cha']), {}
    for k, (g, h) in r['theo'].items():
        if g in d: d[k] = tuple(h*x for x in d[g])
    for k, h in r['he_so'].items():
        if k in d: d[k] = tuple(h*x for x in d[k])
    def tinh(k):
        if k in ra: return ra[k]
        p = A(K[k]); R0, t0 = tinh(C[k]) if k in C else (np.eye(3), np.zeros(3)); R = R0@xoay3(d.get(k, (0, 0, 0))); ra[k] = R, R0@p+t0-R@p; return ra[k]
    for k in K: tinh(k)
    return ra

def tao_dang(r, dang, nut, col, R0, t0, ten):
    """Bản đứng yên của nhân vật ở dáng này; trả empty cha."""
    J = khop_xoay(r, dang); goc = chung.vat_the(ten, None, col); dau = r['mat']
    for k, v in nut.items(): dau[k] = float(v)
    dau.update_tag(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); lo = 9.
    M4 = lambda R, t: Matrix([[*R[i], t[i]] for i in range(3)]+[[0, 0, 0, 1]])
    def chep(o, co=None):
        khoa = bool(o.data.shape_keys); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)) if khoa else o.data if co is None else o.data.copy()
        if co is not None: me.vertices.foreach_set('co', co.astype('f').ravel()); me.update()
        me['rieng'] = khoa; return me
    ds = []
    for o, W in r['da']:
        v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); p = 0; Rv = 0
        for k, w in W.items(): R, t = J[k]; p = p+w[:, None]*(v@R.T+t); Rv = Rv+w[:, None, None]*R
        me = chep(o, p); a = me.attributes.get('huong_long')
        if a: h = np.empty(len(v)*3, 'f'); a.data.foreach_get('vector', h); a.data.foreach_set('vector', np.einsum('nij,nj->ni', Rv, h.reshape(-1, 3)).astype('f').ravel())
        ds.append((me, np.eye(3), np.zeros(3), None)); lo = min(lo, p[:, 2].min())
    for o, k in r['cung']: v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); R, t = J[k]; lo = min(lo, (v.reshape(-1, 3)@R.T+t)[:, 2].min()); ds.append((o.data, R, t, None))
    for o in dau.children_recursive:
        if o.type == 'MESH': ds.append((chep(o), *J['dau'], o.evaluated_get(dg).matrix_world.copy()))
    for me, R, t, M in ds:
        o = chung.vat_the(ten, me, col, goc); me.get('rieng') and mm.rieng(o); o.matrix_parent_inverse = M4(R0, A(t0)-A((0, 0, lo)))@M4(R, t)@(M or Matrix.Identity(4))      # ma trận mí mắt có xô lệch, chỉ chỗ này giữ được đủ
    return goc

class Nv:
    def __init__(s, goc, r): s.xe, s.mat = goc, r['mat']
    def _vi_tri(s, t): return (Vector((0, 0, 0)),)
class Phim:
    def _kieu_xe(s, nv): return None
    def __getattr__(s, k):      # phim giả: thứ riêng nào máy xuất hỏi thêm thì coi như không có
        if k.startswith('_') and not k.startswith('__'): return None
        raise AttributeError(k)
    _k = 0; _viec_hu = _chu = _mau = _mo = (); _tk = None; so_khung = 1; hinh_goc = [(1, None)]
    def __init__(s, cot): s.cot, s.nv = cot, []
    def hoan_tat(s): pass
    def gio(s, t): return t
    def cu_hien(s): return []

def canh(ra, y):
    t0 = time.time(); xuat_nhanh.che_do_nhe(); s = chung.canh_moi(); s.frame_end = 1; kho = chung.bo_suu_tap('KHO'); cot = chung.bo_suu_tap('DIEN_VIEN'); nen = chung.bo_suu_tap('BOI_CANH'); p = Phim(cot); da = {}; do = {}
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background']; n.inputs[0].default_value = (*y.get('nen', (.62, .80, 1.)), 1); n.inputs[1].default_value = .75
    chung.vat_the('san', chung.mesh('san', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], [chung.vat_lieu('san', y.get('san', (.50, .68, .86)), .95)]), nen)
    n = max(1, int(np.ceil(len(y['o'])/y.get('hang', 1)))); b = y.get('buoc', 1.7)
    for i, o in enumerate(y['o']):
        k = json.dumps(o['ct'], sort_keys=True)
        if k not in da: t = time.time(); ct = o['ct']; da[k] = mm.dung(mm.MAU[ct] if isinstance(ct, str) else ct, kho); r = da[k]; do[k[:40]] = dict(giay=round(time.time()-t, 2), tam_giac=so_tam_giac(r), cao=r['so_do']['cao'])
        g = o.get('goc') or ((i % n-(n-1)/2)*b, (i//n)*b*1.25); dang = o.get('dang', 'dung'); nt = {a: v[0] for a, v in mm.NUT.items()}; nt.update(may=da[k].setdefault('nghi', (da[k]['mat']['may'], da[k]['mat']['cuoi']))[0], cuoi=da[k]['nghi'][1], **{}) ; nt.update(o.get('nut', {}))
        d = DANG[dang] if isinstance(dang, str) else dang; e = tao_dang(da[k], d, nt, cot, mm.Rz(rad(o.get('xoay', 0))), (g[0], g[1], o.get('nhac', 0)), f'o{i}'); p.nv.append(Nv(e, da[k]))
    for o in kho.all_objects: o.hide_render = True
    m = chung.may_quay(y.get('may', (0, -9, 2.2)), y.get('dich', (0, 0, .62)), y.get('tieu_cu', 50)); m.data.clip_end = 200; chung.mat_troi(48, -32, 2.9, goc_mem=2.); xuat_nhanh.xuat_canh(p, ra, y['rong'], y['cao']); print(json.dumps(dict(do=do, tong=round(time.time()-t0, 1)), ensure_ascii=False))

def so_tam_giac(r):
    n = 0
    for o in [o for o, _ in r['da']+r['cung']]+[o for o in r['mat'].children_recursive if o.type == 'MESH']: o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n

if __name__ == '__main__':
    ra = sys.argv[1]; os.makedirs(ra, exist_ok=True); y = sys.argv[2]; y = json.load(open(y, encoding='utf-8')) if os.path.isfile(y) else json.loads(y); canh(ra, y)
