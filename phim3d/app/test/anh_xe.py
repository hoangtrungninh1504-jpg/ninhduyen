"""Cảnh chụp ảnh giới thiệu một xe biết nói: python anh_xe.py <thư mục ra> <mã xe>. Vẽ bằng anh_xe.mjs."""
import sys, os
NG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'); sys.path.insert(0, NG)
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from phim import Phim, Vector
ra, xe = sys.argv[1:]; p = Phim('phong', giay=1); x = p.them(xe, s=100, toc_do=0); x.dat(0, ham=.38, cuoi=.95, may=.25, nhin_x=.25, sang=.5, nham_mat=0); x.chop(-5)
K = x._do(); lo, hi = K['lo'], K['hi']; P = p.duong(100)[0]; d = max(hi[1]-lo[1], (hi[0]-lo[0])*1.35, (hi[2])*1.7); c = P+Vector(((lo[0]+hi[0])/2, (lo[1]+hi[1])/2-.08*d, hi[2]*.47))
p.may_dung(c+Vector((.92, -1.62, .42)).normalized()*d*1.62, c, 44); xuat_nhanh.xuat_canh(p, ra, 1600, 1000)
