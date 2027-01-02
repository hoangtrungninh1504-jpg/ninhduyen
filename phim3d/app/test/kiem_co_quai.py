"""Luật cỡ quái vật: mặc định khổng lồ, ở giữa đường thì không cạ vào gì, lệch thì app đưa về, máy quay không nằm trong thân xe, co thu nhỏ được.  python kiem_co_quai.py <bối cảnh>...; thoát khác 0 khi có lỗi."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import xuat_nhanh; xuat_nhanh.che_do_nhe()
import numpy as np, phim
from phim import Phim, Vector
loi, nhac = [], []; phim.canh_bao = lambda c: nhac.append(c)
def can(dung, chu):
    if not dung: loi.append(chu)
QUAI = ('quai_thu', 'quai_buyt', 'quai_ham_doc', 'quai_cop', 'quai_bac_do', 'mau_quai_tim')
def hop(n): K = n._do(); return K['hi']-K['lo']
p = Phim('phong', giay=1); thuong = hop(p.them('canh_sat', s=40)); co = {}
for i, k in enumerate(QUAI): co[k] = hop(p.them(k, s=60+16*i, toc_do=0))
for k, v in co.items(): can(float(np.prod(v/thuong)**(1/3)) >= 2, f'{k}: chưa gấp đôi xe thường, {v.round(1)}')
can(np.allclose(co['mau_quai_tim'][2], co['quai_thu'][2], atol=.9), 'quái vật mẫu tự tạo khác cỡ Quái Lửa')
for bc in sys.argv[1:]:
    for k in QUAI[:5]:
        p = Phim(bc, giay=5); nhac.clear(); n = p.them(k, s=150, lan=0, toc_do=9); p.may_theo(n); p.hoan_tat(); xau = [c for c in [*nhac, *p.nhac_hu] if 'cạ vào' in c or 'bên đường' in c]; can(not xau, f'{bc} {k}: chạy giữa đường mà {xau}')
        M = np.linalg.inv(n.vet[25]['M']); K = n._do()
        for (o, f), (q, _) in p._quay.items():
            if f == 24: x = M[:3, :3]@np.array(q)+M[:3, 3]; can(bool(((x < K['lo'])|(x > K['hi'])).any()), f'{bc} {k}: máy quay nằm trong thân xe')
p = Phim('pho', giay=1); nhac.clear(); n = p.them('quai_cop', s=100, lan=3, toc_do=0); can(abs(n._lan(0)) < 2.2 and any('bên đường' in c for c in nhac), 'quái vật đặt sát lề mà app không đưa về, không nhắc')
nhac.clear(); m = p.them('quai_bac_do', s=140, lan=2.4, toc_do=0, co=.42); can(hop(m)[2] < 3.2 and m.lan_max is None and not nhac, 'co=.42 mà vẫn bị coi là khổng lồ')
p = Phim('mau_dem_trang', giay=1); n = p.them('quai_bac_do', s=84, lan=0, toc_do=0); p.may_theo(n); p.hoan_tat(); can(any('cạ vào' in c for c in p.nhac_hu), 'chạm dây đèn treo ngang đường mà không nhắc')
try: p.them('bac_buyt', s=40, co=2); loi.append('co cho xe thường mà không báo')
except ValueError as e: can('quái vật' in str(e), str(e))
print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
