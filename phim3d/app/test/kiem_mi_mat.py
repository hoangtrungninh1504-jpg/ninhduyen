"""Mí mắt xe và thú không có bóng nướng sẵn: nướng lúc mắt mở thì chớp mắt là lộ vệt đen. Vỏ xe thì vẫn phải có bóng."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from phim import Phim

p = Phim('phong', giay=2); xe = p.them('may_xuc', s=60, toc_do=0); ho = p.them('ho', s=80, toc_do=0); quai = p.them('quai_thu', s=100, toc_do=0); moi = [p.them(k, s=s, toc_do=0) for k, s in (('quai_bac_do', 125), ('quai_ham_doc', 140), ('quai_cop', 155), ('quai_buyt', 175))]
for x in (xe, ho, quai, *moi): x.chop(1.)
p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30)
with tempfile.TemporaryDirectory() as ra:
    xuat_nhanh.xuat_canh(p, ra, 320, 180); d = json.load(open(os.path.join(ra, 'canh.json'), encoding='utf-8')); b = open(os.path.join(ra, 'canh.bin'), 'rb').read()
sang = {l['ten']: float(np.frombuffer(b, 'f4', l['dinh']['n']*4, l['dinh']['mau'])[3::4].min()) for l in d['luoi'] if not l['ten'].endswith('_xa')}
mi = {k: v for k, v in sang.items() if any(q in k.lower() for q in ('mitren', 'miduoi', 'mi_tren', 'mi_duoi', '_mi_t', '_mi_p'))}; print(mi)
assert sum('may_xuc' in k for k in mi) >= 2 and sum('ho_' in k for k in mi) >= 1 and sum('quai_thu' in k for k in mi) == 2, sorted(sang)
for k in ('quai_bac_do', 'quai_hdoc', 'quai_cop', 'quai_buyt'): assert sum(k in q for q in mi) >= 2, (k, sorted(mi))
assert min(mi.values()) > .99, f'mí mắt còn bóng nướng: {mi}'
khac = min(v for k, v in sang.items() if k.startswith('may_xuc') and k not in mi)
assert khac < .6, f'phần còn lại của xe mất bóng nướng: {khac}'
