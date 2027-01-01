"""Xem thử một xe biết nói ở nhiều góc, nhiều nét mặt, có hoặc không có người ngồi: ghi cảnh cho máy vẽ nhanh, vẽ bằng xem_xe.mjs.
    python xem_xe.py <thư mục ra> <tên xe | mô đun:hàm | mã mau_...> [người lái, người ngồi sau...] [--goc 0,1,2]
Mỗi nửa giây một góc: 0 chéo trước, 1 chính diện, 2 ngang trái, 3 chéo sau, 4 trên cao, 5 há miệng, 6 cười nheo mắt, 7 giận và đánh lái, 8 chéo trước phải, 9 cận cảnh chỗ ngồi."""
import sys, os, importlib, math
NG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'); sys.path.insert(0, NG)
ra, xe, *nguoi = sys.argv[1:]; chon = list(range(10))
if '--goc' in nguoi: i = nguoi.index('--goc'); chon = [int(x) for x in nguoi[i+1].split(',')]; del nguoi[i:i+2]
import xuat_nhanh; xuat_nhanh.che_do_nhe()
import xe_song as X
from phim import Phim, Vector
if ':' in xe: m, f = xe.split(':'); os.environ['NTV_KHO_DEM'] = 'tat'; X.XE[f] = (getattr(importlib.import_module(m), f), f, 5, ''); xe = f
p = Phim('phong', giay=max(1, len(chon)*.5)); x = p.them(xe, s=100, toc_do=0); nut = {5: dict(ham=1, cuoi=.6), 6: dict(cuoi=1, nham_mat=.45), 7: dict(may=-1, cuoi=-1, lai=.5, nhin_x=.6), 8: dict(tron=1, ham=.3, may=1)}
for i, m in enumerate(nguoi): p.dien_vien(m, s=100).len_xe(0, x)
K = x._do(); D, R, H = K['hi'][1]-K['lo'][1], K['hi'][0]-K['lo'][0], K['hi'][2]; c = (K['lo'][1]+K['hi'][1])/2; d = max(D, R*1.1, H*1.5); P = p.duong(100)[0]
if nguoi: H = max(H, max(n.diem_mat(.1).z for n in p.nv[1:])+.3)
v = {0: (.95, -1.35, .55), 1: (0, -1.9, .22), 2: (1.9, 0, .2), 3: (-1.1, 1.4, .6), 4: (.5, -.9, 1.5), 5: (.55, -1.35, .25), 6: (.3, -1.3, .2), 7: (.6, -1.3, .3), 8: (-.95, -1.35, .4), 9: (.75, -.95, .55)}
for i, g in enumerate(chon):
    t = i*.5; a = Vector(v[g])*d; nhin = P+Vector((0, c, H*.46))
    for k, q in {**dict.fromkeys(('ham', 'tron', 'nham_mat', 'lai', 'nhin_x', 'may'), 0), 'cuoi': .5, **nut.get(g, {})}.items(): x.dat(t, trong=.001, **{k: q})
    if g == 9 and nguoi: nhin = p.nv[1].diem_mat(t+.1)-Vector((0, 0, .15)); a = Vector((.9, -2.1, .5))*1.15
    p.may_dung(nhin+a if g == 9 else P+Vector((0, c, 0))+Vector((a.x, a.y, H*.46+a.z)), nhin, 40, tu=t, den=t+.5)
xuat_nhanh.xuat_canh(p, ra, 960, 600); open(os.path.join(ra, 'so.txt'), 'w').write(str(len(chon)))
