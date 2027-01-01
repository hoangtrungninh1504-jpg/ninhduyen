"""Kiểm nhân vật có tay chân: da uốn trong Blender trùng phép tính của máy vẽ nhanh, chân không trượt, xương không giãn, không chìm, không giật.
    python kiem_dien_vien.py <thư mục tạm>      -> dòng cuối là JSON {tên phép đo: số}"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import xuat_nhanh, da_xuong, dien_vien
from xuong import *

ra = sys.argv[1]; p = Phim('phong', giay=6); do = {}
ds = [p.dien_vien(m, s=92, ngang=x) for m, x in (('na', 1.4), ('cun', 0), ('bip', -1.4))]
for n, d in zip(ds, ('lac_hong', 'vong_tay', 'nguoi_may')): n.di(.2, s=93.5); n.quay(2.2, 60); n.lam(2.8, d, den=5.6, bpm=120); n.cam_xuc(2, 'cuoi')
p.may_dung(p.ven_duong(100, 0, 1.2), p.ven_duong(93, 0, .6), 40); p.hoan_tat()

# 1. Blender và numpy ra cùng một lưới
sc = bpy.context.scene; lech = 0.
for f in (1, 40, 90, 120):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for n in ds:
        k = n._dung_san(); M = k['R'].ma_tran()[f]; o = n.luoi[0]; g = [n.X.so(v.name) for v in o.vertex_groups]; me = o.data; e = o.evaluated_get(dg).to_mesh()
        for i in range(0, len(me.vertices), 397):
            v = me.vertices[i]; w = A([q.weight for q in v.groups]); j = [g[q.group] for q in v.groups]; T = (M[j]*(w/w.sum())[:, None, None]).sum(0); lech = max(lech, float(np.linalg.norm(T[:, :3]@A(v.co)+T[:, 3]-A(e.vertices[i].co))))
        o.evaluated_get(dg).to_mesh_clear()
do['lech_blender'] = lech

# 2. động tác lành lặn
for n in ds:
    k = n._dung_san(); R, X, pos = k['R'], n.X, k['pos']; Z = quanh(LEN, k['h']); t = n.ma
    for c in X.chi.values():
        a, b, e = R.P[:, c.tren], R.P[:, c.duoi], R.P[:, c.ban]; do['gian_'+t] = max(do.get('gian_'+t, 0), float(abs(np.linalg.norm(b-a, axis=1)-c.d1).max()), float(abs(np.linalg.norm(e-b, axis=1)-c.d2).max()))
        if c.loai == 'chan' and c.goc == X.vai_tro['hong']:
            W = pos+nhan(Z, R.diem(c.ban, A(c.mui_diem)))*n.co; W2 = pos+nhan(Z, R.diem(c.ban, A(c.got_diem)))*n.co; cham = k['dat'][c.ten][2] > .98; cap = cham[1:] & cham[:-1]; s_ = np.minimum(np.linalg.norm(np.diff(W, axis=0), axis=1), np.linalg.norm(np.diff(W2, axis=0), axis=1))*cap; do['truot_'+t] = max(do.get('truot_'+t, 0), float(s_.max()/n.L)); do['chim_'+t] = max(do.get('chim_'+t, 0), float(-min(W[:, 2].min(), W2[:, 2].min(), 0)/n.L))
    H = R.P[:, X.vai_tro['hong']]; do['giat_'+t] = float(np.linalg.norm(np.diff(H, 3, axis=0), axis=1).max()/n.L); do['xuyen_'+t] = float(n.kiem.get('xuyen', 0))

# 3. xuất cho máy vẽ nhanh: có xương, trọng số cộng lại bằng 255, ma trận hữu hạn
d = xuat_nhanh.xuat_canh(p, ra, 320, 180); J = json.load(open(os.path.join(ra, 'canh.json'), encoding='utf-8')); B = open(os.path.join(ra, 'canh.bin'), 'rb').read(); co = [x for x in J['dong'] if 'xuong' in x]; do['so_co_xuong'] = len(co)
for x in co:
    l = J['luoi'][x['luoi']]; w = np.frombuffer(B, 'u1', l['dinh']['n']*4, l['xuong']['trong']).reshape(-1, 4); m = np.frombuffer(B, '<f4', J['khung']*x['xuong']['so']*12, x['xuong']['ma_tran']); i = np.frombuffer(B, 'u1', l['dinh']['n']*4, l['xuong']['chi_so']); do['trong_so_sai'] = max(do.get('trong_so_sai', 0), int(abs(w.astype(int).sum(1)-255).max())); do['chi_so_vuot'] = do.get('chi_so_vuot', 0)+int(i.max() >= x['xuong']['so']); do['ma_tran_hong'] = do.get('ma_tran_hong', 0)+int(not np.isfinite(m).all())
do['giay_xuat'] = d['tong']; print(json.dumps(do))
