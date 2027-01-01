"""Hỏi chỗ đứng của diễn viên (đồ vật gắn theo người, hai người tương tác...) trong lúc viết đoạn nối bằng hiệu ứng: lúc đó chưa biết số khung hòa thêm, dựng xong không được lệch số khung."""
import os, sys, tempfile
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(G, 'nguon'), os.path.join(G, 'app')]
import phim, chay_canh
phim.Phim.do_vat = lambda s, *a, theo=None, **k: theo._vi_tri(0.)[0]      # đúng chỗ đồ vật thật hỏi, khỏi cần mô hình người dùng
CANH = '''from phim import Phim, Doan
def a(p):
    na = p.dien_vien('be_na', s=100, ngang=-2); na.di(.3, s=103, ngang=-2); p.do_vat('dv_soi0001', 0, 0, cao=1.3, theo=na); p.may_theo(na, lech=(2.5, -5, 1.6))
def b(p):
    na = p.dien_vien('be_na', s=100, ngang=-2); na.di(.3, s=103, ngang=-2); p.may_theo(na, lech=(2.5, -5, 1.6))
def tao(): return [Doan('phong', 3, a), Doan('phong', 3, b, vao='hoa')]
'''
with tempfile.TemporaryDirectory() as d:
    t = os.path.join(d, 'canh.py'); open(t, 'w', encoding='utf-8').write(CANH); pc = chay_canh.nap(t, 6); p = pc.mo(0)
    n = len(p.nv[0]._noi_cho()[0]); print('KQ', p._dau_duoi, n, round((p.giay+p._dau_duoi/24)*24)+3)
    os.chdir(G)      # Windows không xóa được thư mục đang đứng trong đó
