"""Kiểm người lên xe: tay bám vành lái, người đi cùng thân xe, không thủng trần, không lún ghế, lên xuống liền mạch.
    python kiem_len_xe.py [xe... | --loi]      -> dòng cuối là JSON {phép đo: số}; cách nhau tính bằng mét"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from mathutils.bvhtree import BVHTree
from phim import *
from xuong import LEN, nhan, quanh
import len_xe as LX, khoang_xe as KX, xe_song

ds = sys.argv[1:] or list(KX.CHO); do = {}; NGUOI = ('anh_tuan', 'be_na', 'Gấu Nâu Bự', 'cu_ti', 'rb_ti_tach', 'Hổ Lửa')
def lon(k, v): do[k] = round(max(do.get(k, 0), float(v)), 4)
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

if ds == ['--thu']:      # xe bánh lớn của thú: khách ngồi trên hai chắn bùn sau, bám xe khi chạy, nhảy; lưng không lún vào mình thú
    import phim as PH; p = Phim('phong', giay=8); nhom = []
    for i, k in enumerate(PH.THU_TEN):
        x = p.them(k, s=50+16*i, lan=0, toc_do=0); a, b = p.dien_vien(NGUOI[i], s=49+16*i, ngang=3.6), p.dien_vien(NGUOI[(i+2) % 6], s=50+16*i); b.len_xe(0, x, 'sau_2'); t = a.len_xe(.1, x)
        x.toc(max(t, 2.6)+.1, 0); x.toc(4, 7); x.toc(5.4, 7); x.toc(6, 0); x.dat(4, lai=.4); x.dat(5, lai=-.4); x.dat(5.6, lai=0); x.nhay(4.6, doc=False); d = a.xuong_xe(6.4); a.di(d+.1, s=None, ngang=4.4, den=7.8); nhom.append((k, x, a, b, t, d)); do['giay_ngoi_'+k] = t
    p.may_dung(p.ven_duong(40, 8, 4), p.ven_duong(60, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene
    for t in (3.2, 4.3, 4.75, 5.1, 5.7):
        sc.frame_set(round(t*24)+1); dg = bpy.context.evaluated_depsgraph_get()
        for k, x, a, b, t0, d in nhom:
            goc_xe = x.xe.evaluated_get(dg).matrix_world.inverted(); cay = [(o, BVHTree.FromObject(o, dg), o.evaluated_get(dg).matrix_world.inverted()) for o in x.xe.children_recursive if o.type == 'MESH' and o.name.split('.')[0].endswith(('_mat', '_ong_xa', '_hai_tay'))]
            for n in (a, b):
                N = n.chuyen_xe[0].ngoi(); th = LX._than_xe(x).evaluated_get(dg).matrix_world; lon('lech_ghe_'+k, (th.inverted()@n.xe.evaluated_get(dg).matrix_world.translation-Vector(N['goc'])).length)
                for o in n.luoi:
                    V = dinh(o, dg); g = {q.index: q.name for q in o.vertex_groups}; i = [v.index for v in list(o.data.vertices)[::9] if v.groups and g[max(v.groups, key=lambda q: q.weight).group] in ('hong', 'lung', 'nguc', 'dau')]
                    for _, c, I in cay:
                        for j in i:
                            q = I@Vector(V[j]); h = c.find_nearest(q, .4)
                            if h[0] is not None and (q-h[0])@h[1] < 0: lon('lun_'+k, h[3])
    for k, x, a, b, t0, d in nhom:
        P = a._dung_san()['pos']; X = np.array([q['P'][:] for q in x.vet])[:len(P)]; lon('nhanh_nhat_'+k, np.linalg.norm(np.diff(P-X[:len(P)], axis=0), axis=1).max()*24); lon('cao_cuoi_'+k, abs(P[-1, 2]))
    print(json.dumps(do)); raise SystemExit
if ds != ['--loi']:
    p = Phim('phong', giay=11); nhom = []
    for i, k in enumerate(ds):
        x = p.them(k, s=60+14*i, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)['lai']['cua']; a, b = p.dien_vien(NGUOI[i % 6], s=60+14*i-cy-1, ngang=cx*1.3), p.dien_vien(NGUOI[(i+1) % 6], s=60)
        b.len_xe(0, x, next(c for c in LX.cac_cho(x) if c != 'lai')) if len(LX.cac_cho(x)) > 1 else None
        t = a.len_xe(.1, x, 'lai'); v = a.lam(5.2, 'vẫy', den=6.2); a.noi(5, 'Đi chơi thôi!'); x.toc(max(t, 4.4)+.1, 0); x.toc(5.4, 7); x.toc(6.6, 7); x.toc(7.2, 0); x.dat(5, lai=0); x.dat(5.3, lai=.45); x.dat(5.8, lai=-.45); x.dat(6.2, lai=0, nghieng=.1); x.dat(6.6, nghieng=0)
        if k != 'thuyen': x.nhay(6.3, doc=False)
        d = a.xuong_xe(7.5); a.di(d+.1, s=None, ngang=4.6, den=10.8); nhom.append((k, x, a, b, t, d)); do['giay_ngoi_'+k] = t
    p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene

    for t in (4.6, 5.3, 5.55, 5.8, 6.45, 6.9):
        sc.frame_set(round(t*24)+1); dg = bpy.context.evaluated_depsgraph_get()
        for k, x, a, b, t0, d in nhom:
            if t < t0: continue
            tay = [o for o in x.xe.children_recursive if o.type == 'MESH' and '_TAYLAI' in o.name]
            if tay:
                cay = BVHTree.FromObject(tay[0], dg); I = tay[0].evaluated_get(dg).matrix_world.inverted()
                for o in a.luoi:
                    V = dinh(o, dg); g = {q.index: q.name for q in o.vertex_groups}
                    for ben in 'TP':
                        if ben == 'P' and 5 < t < 6.4: continue      # tay phải đang vẫy
                        i = [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if g[q.group].startswith(('ngon_', 'ban_tay')) and g[q.group].split('_')[-1 if g[q.group][-1] in 'TP' else -2] == ben) > .6]
                        if i: lon('tay_xa_'+k, min(cay.find_nearest(I@Vector(V[j]))[3] for j in i[::3]))
            for n in (a, b):
                if not n.chuyen_xe: continue
                r = n.chuyen_xe[0]; N = r.ngoi(); th = LX._than_xe(x).evaluated_get(dg).matrix_world; goc = th.inverted()@n.xe.evaluated_get(dg).matrix_world.translation; lon('lech_ghe_'+k, (goc+Vector((0, 0, float(LX._than_xe(x).get('tam', .5))))-Vector(N['goc'])).length)
                if r.c.get('tran'):
                    W = np.array(th.inverted()); z = max((dinh(o, dg)@W[:3, :3].T+W[:3, 3])[:, 2].max() for o in n.luoi)+.5; lon('qua_tran_'+k, z-r.c['tran'])
                if n is a: lon('hut_'+k, N['hut']); do['co_'+k+'_'+n.ma] = round(N['f'], 2)
    for k, x, *_ in nhom: z = LX._nut_theo_khung(x.xe, 72)('nhun')[24:]; lon('may_rung_'+k, abs(np.diff(z, 2)).max())      # đỗ nổ máy: rung êm, không giật lên xuống từng khung làm cú cận bị nháy
    for k, x, a, b, t0, d in nhom:      # bước nốt rồi mới nhảy: bàn chân còn ở phía sau không được nhảy cóc về dưới thân
        q = a._dung_san(); r = a.chuyen_xe[0]; i = np.flatnonzero((q['T'] > r.t0-.15) & (q['T'] < r.t0+.15))
        for v in (v for ten, v in q['dat'].items() if ten.startswith('chan')):
            W = q['pos']+nhan(quanh(LEN, q['h']), v[0]*a.co); lon('chan_coc_'+k, np.linalg.norm(np.diff(W[i, :2], axis=0), axis=1).max())
        z = q['R'].P[:, a.X.vai_tro['hong'], 2]; t_ = r.t3-.16*(r.t3-r.t2); m = (q['T'] > t_) & (q['T'] < t_+.3); do['nhun_'+k] = round(float(np.interp(t_, q['T'], z)-z[m].min())/a.X.L, 3)      # lúc bàn chân tới đất người còn thẳng, chạm rồi mới nhún xuống
    for k, x, a, b, t0, d in nhom:      # lúc nhảy lên, nhảy xuống: phần người nằm sâu trong vỏ xe (cánh máy bay, mạn thuyền, vách buồng lái)
        if k not in ('may_bay', 'thuyen', 'tau_hoa'): continue
        r = a.chuyen_xe[0]; vo = next(o for o in x.xe.children_recursive if o.type == 'MESH' and o.name.split('.')[0].endswith('_VO')); cay = None
        for t in np.r_[np.arange(r.t0+.2, r.t1, 1/24), np.arange(r.t2+.15, r.t3, 1/24)]:
            sc.frame_set(round(t*24)+1); dg = bpy.context.evaluated_depsgraph_get(); cay = cay or BVHTree.FromObject(vo, dg); I = np.array(vo.evaluated_get(dg).matrix_world.inverted()); V = np.concatenate([dinh(o, dg)[::9] for o in a.luoi])@I[:3, :3].T+I[:3, 3]
            n = 0
            for p_ in map(Vector, V):
                P, N_, _, xa = cay.find_nearest(p_); n += xa > .04 and (p_-P).dot(N_) < 0
            lon('xuyen_vo_'+k, n/len(V))
    for k, x, a, b, t0, d in nhom:      # liền mạch: gốc người không nhảy cóc, xuống xong đứng trên mặt đường
        P = a._dung_san()['pos']; X = np.array([q['P'][:] for q in x.vet])[:len(P)]; q = np.linalg.norm(np.diff(P-X[:len(P)], axis=0), axis=1)*24; lon('nhanh_nhat_'+k, q.max()); lon('cao_cuoi_'+k, abs(P[-1, 2])); goc = [p.duong(a._xep_di()[-1]['b'][0])[0]]; lon('xa_dich_'+k, abs(np.linalg.norm(P[-1, :2]-np.array(goc[0])[:2])-4.6))
    print(json.dumps(do)); raise SystemExit
loi = {}
def bat(ten, f):
    try: f(); loi[ten] = ''
    except ValueError as e: loi[ten] = str(e)
q = Phim('phong', giay=3); x = q.them('gio', s=100); n = q.dien_vien('be_na', s=100); cho = q.dien_vien('Chó Đốm', s=100); m = q.dien_vien('cu_ti', s=100); ho = q.them('ho', s=130)
n.len_xe(0, x, 'lai'); bat('het_cho', lambda: m.len_xe(0, x, 'lai')); bat('cho_la', lambda: m.len_xe(0, x, 'noc')); bat('bon_chan', lambda: cho.len_xe(0, x)); bat('xe_thu', lambda: m.len_xe(0, ho, 'lai')); bat('dang_ngoi', lambda: n.len_xe(1, x)); bat('chua_ngoi', lambda: m.xuong_xe(1)); do['loi'] = loi
print(json.dumps(do, ensure_ascii=False))
