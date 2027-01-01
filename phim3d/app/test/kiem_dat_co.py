"""Người đứng trên vỉa hè, bãi cỏ không lún chân, kể cả khi từ lòng đường bước lên ôm người khác; cổ áo không đen khi đầu đang cúi; lộn xong không quay ngược.
    python kiem_dat_co.py      -> dòng cuối là JSON {tên phép đo: số}"""
import json, os, sys, tempfile
os.environ['NTV_KHO_TINH_MB'] = '0'      # phép đo cổ áo theo dõi lúc dựng khối, lấy kết quả nhớ sẵn thì không có lúc đó
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import xuat_nhanh

do = {}
def lun(p, n, t):
    """Mặt đất thật (dò tia qua cả cảnh) cao hơn chỗ người đứng bao nhiêu mét ở giây t."""
    P = A_(n._dung_san()['pos'][round(t*24)+1]); dg = bpy.context.evaluated_depsgraph_get(); z = P[2]+1.2
    for _ in range(20):
        ok, q, _, _, o, _ = bpy.context.scene.ray_cast(dg, Vector((P[0], P[1], z)), (0, 0, -1))
        if not ok: return 9.
        if o.name.startswith(('PHO_Dat', 'PHO_VachKe', 'MatDuong', 'DiaHinh')): return float(q.z-P[2])      # bỏ qua người, chậu hoa, thân cây
        z = q.z-.001
A_ = lambda v: np.array(v, float)

p = Phim('pho', giay=5); ong = p.dien_vien('ong_noi', s=30, ngang=6.5, quay=90); be = p.dien_vien('be_na', s=30, ngang=3, quay=90); p.tuong_tac('om', 2.5, ong, be); ong.cam_xuc(0, 'cuoi')
do['via_he'] = lun(p, ong, .5); do['buoc_len_via_he'] = lun(p, be, 4); do['long_duong'] = lun(p, be, 0)

p = Phim('rung', giay=2); na = p.dien_vien('be_na', s=200, ngang=8); do['bai_co'] = lun(p, na, 1)

# khối dùng để tính tối khe: đầu phải nằm đúng trên cổ của dáng dựng hình, dù lúc đó người đang cúi gập
khoi = []; cu = xuat_nhanh.CheTroi.__init__
def ghi(s, V, T, dat=None, o=None):
    if o is not None: khoi.append(float(np.ptp(V[:, 2])))
    cu(s, V, T, dat, o)
xuat_nhanh.CheTroi.__init__ = ghi
for cui in (0, 1):
    p = Phim('phong', giay=2); a = p.dien_vien('ong_noi', s=92, ngang=0)
    if cui: a.lam(0, [(0, dict(than='cúi 60')), (1, dict(than='cúi 60'))], bpm=60, den=2)
    p.may_dung(p.ven_duong(97, 0, 1.2), p.ven_duong(92, 0, .8), 40); p.hoan_tat()
    with tempfile.TemporaryDirectory() as d: xuat_nhanh.xuat_canh(p, d, 320, 180)

# lộn xong tiếp đất là đứng yên, không quay tít ngược lại một vòng
p = Phim('phong', giay=8); n = p.dien_vien('be_na', s=92, ngang=0); ds = []
for t, ten in ((.5, 'lộn trên không'), (4.2, 'nhào lộn')):
    x = n.lam(t, ten); ds.append(x)
R = n._dung_san()['R']; d = R.P[:, n.X.vai_tro['dau']]-R.P[:, n.X.vai_tro['hong']]; do['nga_sau_khi_lon'] = float(max(np.degrees(np.arccos(d[round((x-.15)*24):round((x+.4)*24), 2]/np.linalg.norm(d[round((x-.15)*24):round((x+.4)*24)], axis=1))).max() for x in ds))
do['dau_lech_khi_cui'] = abs(khoi[0]-khoi[1])
print(json.dumps(do))
