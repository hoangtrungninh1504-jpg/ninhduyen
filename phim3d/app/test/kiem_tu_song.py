"""Kiểm phần nhân vật và bối cảnh tự sống bằng số, không vẽ hình. Cần bpy; tu_song.test.mjs tự gọi khi máy có bộ dựng hình."""
import json, os, sys, tempfile
NGUON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon')
sys.path[:0] = [NGUON, os.path.join(os.path.dirname(NGUON), 'app')]
import numpy as np
import bpy, phim, chung, chuyen_canh, xuat_nhanh as X
X.che_do_nhe(); os.chdir(tempfile.mkdtemp())


def duong(o, nut, n):
    c = next(c for l in o.animation_data.action.layers for t in l.strips for b in t.channelbags for c in b.fcurves if c.data_path == f'["{nut}"]'); return np.array([c.evaluate(f+1) for f in range(n)])


p = phim.Phim('phong', giay=10); a = p.them('ho', s=60, lan=-1.8); b = p.them('dom_dom', s=60, lan=1.8)
a.noi(3, 'Chào bạn nhé, hôm nay đẹp trời quá!'); b.dat(0, nhin_x=.2); b.dat(4, nhin_x=-.6); b.cam_xuc(6, 'ngac_nhien'); b.cam_xuc(8, 'cuoi'); p.may_theo(a); p.hoan_tat(); K = p.so_khung
for n in (a, b):
    v = duong(n.mat, 'nham_mat', K) > .8; so = int((v[1:] & ~v[:-1]).sum()); assert 2 <= so <= 8, f'{n.ten} chớp mắt {so} lần trong 10 giây'
x = duong(b.mat, 'nhin_x', K); assert abs(x[0]-.2) < .01 and np.abs(x[96:]+.6).max() < .01, 'cảnh đã đặt nhin_x thì phải theo cảnh'
g = duong(a.mat, 'dau_gat', K); assert np.ptp(g[72:120]) > .15 and np.abs(np.diff(g)).max() < .2, 'nói thì đầu phải gật, không giật'
t, h = duong(b.mat, 'tron', K), duong(b.mat, 'ham', K); assert t[168] > .9 and h[168] > .3 and t[100] < .01 and t[230] < .01, 'ngạc nhiên thì miệng há tròn rồi khép lại'
tm = tempfile.mkdtemp(); X.xuat_canh(p, tm, 320, 180); J = json.load(open(os.path.join(tm, 'canh.json'), encoding='utf-8')); ten = {q['ten'] for l in J['luoi'] for q in l['bien_dang']}
assert 'buon' not in ten and {'cuoi', 'tron', 'gat'} <= ten, f'khoá hình còn lại: {sorted(ten)}'; assert all(set(d['bien_dang']) == {q['ten'] for q in J['luoi'][d['luoi']]['bien_dang']} for d in J['dong'])

p = phim.Phim('phong', giay=5); a = p.them('ho', s=60, lan=-1.8); b = p.them('dom_dom', s=60, lan=1.8); b.noi(.2, 'Nhìn tớ này nhìn tớ này!'); a.cam_xuc(1, 'ngac_nhien'); p.may_theo(a); p.hoan_tat()
assert duong(a.mat, 'nhin_x', 48)[24] > .4 and duong(a.mat, 'dau_xoay', 48)[30] > .1, 'người khác nói thì nhìn về phía họ'
t, h, c = (duong(a.mat, k, 120) for k in ('tron', 'ham', 'cuoi')); assert t[36] > .9 and h[36] > .3 and c[36] < -.3 and max(t[84:].max(), h[84:].max()) < .01 and c[84] > 0, 'chỉ đặt ngạc nhiên một lần thì miệng cũng phải tự khép'

# rượt đuổi trên đường cong: người nói ở ngay sau lưng thì ngoái một bên, không đảo mắt qua lại
p = phim.Phim('rung', giay=6); a = p.them('ho', s=70, lan=0, toc_do=9); b = p.them('soi', s=60, lan=0, toc_do=9); het = b.noi(.5, 'Đứng lại ngay cho ta, ta bắt được bây giờ đây, đừng hòng chạy thoát!'); p.may_theo(a); p.hoan_tat()
x = duong(a.mat, 'nhin_x', 144)[20:int(het*24)]; assert np.abs(np.diff(x)).max() < .45 and np.abs(x).min() > .5 and np.ptp(np.sign(x)) == 0, 'người nói ở phía sau thì mắt không được giật từ mép này sang mép kia'

# xe nền: nối đuôi dừng ở cuối đường, không nhảy, không chồng lên nhau
D = [[0, 0], [0, 40], [30, 60]]; T = np.arange(0, 40, 1/24); xe = [((0, 5), 7.5, D), ((0, 25), 7.5, D)]; ds = X.duong_xe(xe, T, 10.)
assert max(np.linalg.norm(np.diff(P, axis=0), axis=1).max() for P, _ in ds) <= 7.5/24+1e-6 and np.linalg.norm(ds[0][0]-ds[1][0], axis=1).min() > 5
for giay in (8, 25):       # đi suốt phim
    v = np.linalg.norm(np.diff(X.duong_xe(xe, T, float(giay))[0][0], axis=0), axis=1)*24; assert v[:int(giay*18)].min() > 1.9, f'xe nền dừng sớm trong phim {giay} giây'
import chay_canh
D3 = [phim.Doan(b, g, print) for b, g in (('rung', 2), ('pho', 3), ('pho', 4), ('rung', 2))]; q = chay_canh.PhimChay(D3, '', 16/9); assert [q._nen(i) for i in range(4)] == [(0, 0, 2), (0, 0, 7), (72, 3, 7), (0, 0, 2)], 'hai đoạn liền nhau cùng bối cảnh thì bối cảnh chạy nối tiếp'

# ván mỏng đặt chéo không được mất mặt ở lưới xa
V, F = [], []
for i in range(12):
    q = np.array([[x, y, z] for x in (-5, 5) for y in (-.25, .25) for z in (-.08, .08)]) + [0, i*.55, 0]; V.append(q @ np.array([[.7071, .7071, 0], [-.7071, .7071, 0], [0, 0, 1]])); F.append(np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])+8*i)
V, F = np.concatenate(V), np.concatenate(F); L = X.Luoi('van', V, np.tile((0., 0, 1), (len(V), 1)), np.ones((len(V), 4)), None, F, np.zeros(len(F), 'i')); dt = lambda q: np.linalg.norm(np.cross(q.P[q.T[:, 1]]-q.P[q.T[:, 0]], q.P[q.T[:, 2]]-q.P[q.T[:, 0]]), axis=1).sum()
assert all(dt(q) > .6*dt(L) for q, _ in X.thua_khoi(L, 7.)), 'ván cầu mất ở lưới xa'

m = chuyen_canh.Chuyen('quet', mau='#ff0000').bang_mau('rung'); assert m == [[1., 0., 0.]]*3, m
t = np.arange(0, 12, 1/24)
for k in range(6):      # pháo hoa trên trời: bung ra, tàn hẳn rồi mới nở lại
    co, sang, _, tat = X.phao_no(t, k); no = np.flatnonzero(np.diff(co) < -.3); assert len(no) >= 2 and tat[no].all() and sang[no].max() < .01 and np.diff(co).max() < .2 and (~tat).mean() > .5, f'chùm pháo {k}'
print('ổn')
