"""Nhảy múa: các bài nhảy nguyên bản theo thể loại, bắt nhịp từ tệp nhạc, đội hình nhiều người.

    nh = bat_nhip('bai_hat.mp3')                       # {'bpm', 'nhip_dau', 'nhip': [giây], 'phach', 'cao_trao': [(từ, tới)], ...}
    dt = nhay('hip_hop', so_do=so_do_tu(nv['khop']))   # bài dài 8 câu, lặp được, đúng hợp đồng động tác trong DOT_2.md
    dt = nhay_theo_nhac('co_dong', nh, so_do=...)      # đủ dài cho cả bài nhạc, động tác mạnh rơi vào chỗ cao trào
    ds = nhom('thieu_nhi', 6, kieu='chu_v', lech=.5)   # sáu người, mỗi người lệch nửa nhịp: [{'dt', 'vi_tri', 'huong', 'lech'}]
    k = lay(dt, nhip_tai(dt, giay))                    # dáng ở một thời điểm: {'xoay': {khớp: ma trận 3x3}, 'hong': (x, y, z) mét, 'nut': {...}}

Vũ đạo do app tự đặt, không chép bài nhảy nào. Cách dựng: mỗi câu 8 nhịp chỉ ghi bàn chân đặt ở đâu, tay ở dáng nào, thân nghiêng ra sao.
Từ số đo của từng nhân vật, mã này tính ngược ra góc háng, gối, cổ chân, nên người cao, người lùn, thú bốn chân đều đặt đúng chân và bàn chân đang trụ không trượt.

Góc trong `moc`: độ, xoay quanh trục của khớp cha, thứ tự X rồi Y rồi Z (kiểu 'XYZ' của Blender: R = Rz·Ry·Rx). Mốc dày 1/8 nhịp nên nối thẳng giữa hai mốc
cũng được, nhưng nên nối bằng quaternion. `cham` ghi quãng bàn chân đứng yên trên đất. `hong` dời theo bề dài chân. Chỉ cần numpy, scipy; không cần bpy.
"""
import math, os, subprocess, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, uniform_filter1d

DO = math.pi/180
VAY_CAO = .13         # mặc váy thì bàn chân nhấc cao nhất chừng này chiều dài chân
O_NHIP = 8            # số mốc ghi ra trong một nhịp
NGON = ('ngon_cai', 'ngon_tro', 'ngon_giua', 'ngon_ut')


# ───────────────────────── phép xoay, tính cho cả dãy khung một lúc ─────────────────────────
def _truc(i, a):
    """Ma trận xoay quanh trục i, a tính bằng radian."""
    a = np.asarray(a, float); c, s = np.cos(a), np.sin(a); R = np.zeros(a.shape+(3, 3)); j, k = (i+1) % 3, (i+2) % 3
    R[..., i, i] = 1; R[..., j, j] = c; R[..., k, k] = c; R[..., k, j] = s; R[..., j, k] = -s; return R


def ma_tran(goc):
    """(..., 3) độ, thứ tự XYZ -> ma trận."""
    g = np.asarray(goc, float)*DO; return _truc(2, g[..., 2])@_truc(1, g[..., 1])@_truc(0, g[..., 0])


def goc_xyz(R):
    """(n, 3, 3) -> (n, 3) độ, liền mạch theo thời gian: mỗi khung chọn cách viết gần khung trước nhất, kể cả khi khóa trục (tay buông thẳng, y gần 90 độ)."""
    y = np.arcsin(np.clip(-R[:, 2, 0], -1, 1)); x = np.arctan2(R[:, 2, 1], R[:, 2, 2]); z = np.arctan2(R[:, 1, 0], R[:, 0, 0]); ra = np.empty((len(R), 3)); t = np.zeros(3)
    khoa = np.hypot(R[:, 0, 0], R[:, 1, 0]) < 1e-3; hieu = np.arctan2(-R[:, 0, 1], R[:, 1, 1])
    for i in range(len(R)):
        if khoa[i]:      # chỉ còn z - x (hoặc z + x) là có nghĩa: chia đều phần thay đổi cho hai trục
            d = 1 if y[i] > 0 else -1; h = hieu[i]; e = t[2]-d*t[0]; h += 2*math.pi*round((e-h)/(2*math.pi)); s = (h-e)/2; ra[i] = t = np.array([t[0]-d*s, y[i], t[2]+s]); continue
        ds = [np.array(v) for v in ((x[i], y[i], z[i]), (x[i]+math.pi, math.pi-y[i], z[i]+math.pi))]
        ds = [v+2*math.pi*np.round((t-v)/(2*math.pi)) for v in ds]; ra[i] = t = min(ds, key=lambda v: np.abs(v-t).sum())
    return ra/DO


def _quat(R):
    """(..., 3, 3) -> (..., 4) wxyz."""
    R = np.asarray(R, float); m = np.stack([1+R[..., 0, 0]+R[..., 1, 1]+R[..., 2, 2], 1+R[..., 0, 0]-R[..., 1, 1]-R[..., 2, 2], 1-R[..., 0, 0]+R[..., 1, 1]-R[..., 2, 2], 1-R[..., 0, 0]-R[..., 1, 1]+R[..., 2, 2]], -1)
    a, b, c = R[..., 2, 1]-R[..., 1, 2], R[..., 0, 2]-R[..., 2, 0], R[..., 1, 0]-R[..., 0, 1]; d, e, f = R[..., 1, 0]+R[..., 0, 1], R[..., 0, 2]+R[..., 2, 0], R[..., 2, 1]+R[..., 1, 2]
    Q = np.stack([np.stack(q, -1) for q in ((m[..., 0], a, b, c), (a, m[..., 1], d, e), (b, d, m[..., 2], f), (c, e, f, m[..., 3]))], -2)
    q = np.take_along_axis(Q, m.argmax(-1)[..., None, None], -2)[..., 0, :]; return q/np.linalg.norm(q, axis=-1, keepdims=True)


def _tu_quat(q):
    q = q/np.linalg.norm(q, axis=-1, keepdims=True); w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], -1).reshape(q.shape[:-1]+(3, 3))


def _pha(A, B, w):
    """Pha hai dãy phép xoay, w: 0..1 theo khung."""
    a, b = _quat(A), _quat(B); b = np.where((a*b).sum(-1, keepdims=True) < 0, -b, b); return _tu_quat(a+(b-a)*np.asarray(w)[..., None])


def _dv(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def _nhan(R, v): return np.einsum('...ij,...j->...i', R, v)
def _chuyen(R): return np.swapaxes(R, -1, -2)
def _muot(x): x = np.clip(x, 0, 1); return x*x*x*(x*(6*x-15)+10)
GUONG = np.diag([-1., 1., 1.])


# ───────────────────────── số đo nhân vật ─────────────────────────
CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co', **{f'duoi_{i}': f'duoi_{i-1}' if i > 1 else 'hong' for i in range(1, 5)}}
for _b in 'TP':
    CHA |= {f'vai_{_b}': 'nguc', f'khuyu_{_b}': f'vai_{_b}', f'co_tay_{_b}': f'khuyu_{_b}', f'ban_tay_{_b}': f'co_tay_{_b}', f'hang_{_b}': 'hong', f'goi_{_b}': f'hang_{_b}', f'co_chan_{_b}': f'goi_{_b}', f'mui_chan_{_b}': f'co_chan_{_b}',
            f'tai_{_b}': 'dau', **{f'{n}_{_b}_{i}': f'{n}_{_b}_1' if i == 2 else f'ban_tay_{_b}' for n in NGON for i in (1, 2)}}


def _hai_ben(d): return {**d, **{k[:-2]+'_P'+k[len(k):]: (-v[0], *v[1:]) for k, v in d.items() if k.endswith('_T')}, **{k.replace('_T_', '_P_'): (-v[0], *v[1:]) for k, v in d.items() if '_T_' in k}}


NGUOI = _hai_ben({'hong': (0, 0, .92), 'lung': (0, .01, 1.03), 'nguc': (0, .01, 1.2), 'co': (0, .01, 1.43), 'dau': (0, 0, 1.52), 'vai_T': (.17, .01, 1.38), 'khuyu_T': (.43, .01, 1.38), 'co_tay_T': (.67, .01, 1.38), 'ban_tay_T': (.70, .01, 1.38),
                  'hang_T': (.095, 0, .88), 'goi_T': (.095, -.01, .48), 'co_chan_T': (.095, .02, .08), 'mui_chan_T': (.095, -.11, .025),
                  **{f'{n}_T_{i}': (.78+.035*i-(.05 if n == 'ngon_cai' else 0), y, 1.38) for n, y in zip(NGON, (-.05, -.03, .005, .035)) for i in (1, 2)}})
THU4 = _hai_ben({'hong': (0, .32, .62), 'lung': (0, .1, .64), 'nguc': (0, -.18, .64), 'co': (0, -.34, .7), 'dau': (0, -.46, .86), 'vai_T': (.11, -.26, .56), 'khuyu_T': (.11, -.21, .32), 'co_tay_T': (.11, -.26, .07), 'ban_tay_T': (.11, -.30, .03),
                 'hang_T': (.11, .32, .56), 'goi_T': (.11, .25, .34), 'co_chan_T': (.11, .36, .08), 'mui_chan_T': (.11, .30, .03), 'duoi_1': (0, .42, .64), 'duoi_2': (0, .52, .66), 'duoi_3': (0, .62, .69), 'duoi_4': (0, .71, .73), 'tai_T': (.07, -.44, .98)})


def so_do_tu(khop=None, loai=None, vay=False):
    """Số đo để tính dáng, từ `khop` mà dung() trả về. loai: 'hai_chan' | 'bon_chan'; bỏ trống thì tự đoán từ tay chân của tư thế gốc.
    Khớp nào thiếu thì đặt tạm theo dáng chuẩn, tới lúc xuất mới bỏ ra. vay: đang mặc váy, đầm ngắn: chỉ nhấc chân thấp, không đá, để váy không bị hất lên."""
    co = {k: np.array([float(x) for x in v]) for k, v in (khop or {}).items()}
    if loai is None:
        a, b = co.get('vai_T'), co.get('co_tay_T', co.get('khuyu_T')); loai = 'bon_chan' if a is not None and b is not None and a[2]-b[2] > 2*abs(b[0]-a[0]) else 'hai_chan'
    if loai not in ('hai_chan', 'bon_chan'): raise ValueError(f"loại thân phải là 'hai_chan' hoặc 'bon_chan', đang là {loai!r}")
    mau = {k: np.array(v, float) for k, v in (NGUOI if loai == 'hai_chan' else THU4).items()}
    tl = max(.05, (co['hang_T'][2] if 'hang_T' in co else co['hong'][2] if 'hong' in co else mau['hang_T'][2]))/mau['hang_T'][2]; K = {}
    for k in sorted(mau, key=lambda k: _sau(k)):
        c = CHA.get(k); K[k] = co.get(k, (K[c]+(mau[k]-mau[c])*tl) if c else mau[k]*tl)
    chan = [('hang', 'goi', 'co_chan', 'mui_chan')]+([('vai', 'khuyu', 'co_tay', 'ban_tay')] if loai == 'bon_chan' else [])
    dai = lambda a, b: float(np.linalg.norm(K[a+'_T']-K[b+'_T']))
    return {'loai': loai, 'vay': bool(vay), 'K': K, 'co': sorted(co) if co else None, 'chan': chan, 'L': dai('hang', 'goi')+dai('goi', 'co_chan'), 'tay': dai('vai', 'khuyu')+dai('khuyu', 'co_tay')}


def _sau(k):
    n = 0
    while k in CHA: k = CHA[k]; n += 1
    return n


# ───────────────────────── dáng tay ─────────────────────────
# hướng cánh tay, hướng cẳng tay (ra ngoài, ra trước, lên trên) so với ngực | xoay cẳng tay | cổ tay (gập xuống lòng, lắc) | bàn tay
TAY = {
    'xuoi': ((.20, .04, -1), (.16, .30, -1), 0, 0, 'mem'), 'vung_truoc': ((.12, .45, -1), (.0, 1, -.35), 0, 0, 'mem'), 'vung_sau': ((.22, -.55, -1), (.16, -.25, -1), 0, 0, 'mem'),
    'nguc': ((.42, .20, -.9), (-.12, 1, .55), 40, 0, 'nam'), 'canh_ga': ((1, .1, -.25), (-.55, .82, -.05), 0, 0, 'nam'), 'ngang': ((1, .05, .02), (1, .22, .05), 0, 0, 'mo'), 'cheo_len': ((.75, .08, .72), (.72, .20, .78), 0, 0, 'mo'),
    'cheo_xuong': ((.72, .1, -.75), (.74, .28, -.7), 0, 0, 'mo'), 'chu_v': ((.50, .1, .9), (.42, .22, .95), 0, 0, 'mo'), 'tren': ((.36, .16, 1), (.02, .22, 1), 0, 0, 'mo'), 'vong_tren': ((.62, .16, .85), (-.42, .22, .95), 0, 10, 'mem'),
    'chu_u': ((1, .12, .02), (.10, .22, 1), 0, 0, 'mo'), 'chu_u_xuong': ((1, .05, .02), (.06, .16, -1), 0, 0, 'mo'), 'truoc': ((.12, 1, -.06), (.08, 1, .08), 0, 0, 'mo'), 'dam_truoc': ((.02, 1, .02), (-.10, 1, .10), 0, 0, 'nam'),
    'dam_len': ((.30, .18, 1), (.10, .26, 1), 0, 0, 'nam'), 'dam_xuong': ((.34, .34, -.9), (.1, .55, -.85), 0, 0, 'nam'), 'keo_sau': ((.30, -.75, -.55), (.05, .92, .12), 0, 0, 'nam'), 'om_bong': ((.66, .50, -.50), (-.36, .93, .08), 0, 0, 'mem'),
    'dua_ngang': ((.92, .38, -.12), (.86, .48, .22), 60, 0, 'mem'), 'dua_cheo': ((-.25, .95, .0), (-.85, .55, .25), 0, 0, 'mem'), 'chi_cheo': ((.72, .25, .68), (.70, .32, .72), 0, 0, 'chi'), 'chi_xuong': ((.55, .3, -.8), (.62, .42, -.72), 0, 0, 'chi'),
    'ngua_tay': ((.55, .32, -.72), (.72, .72, .12), 120, -10, 'mo'), 'vay': ((.72, .22, .30), (.35, .30, 1), 0, 0, 'mo'), 'tho': ((.55, .20, .82), (-.30, .16, 1), 0, 45, 'mo'), 'mat_troi': ((.9, .12, .45), (.62, .24, .78), 0, -10, 'xoe'),
    'may_90': ((.10, .06, -1), (.05, 1, .02), 0, 0, 'phang'), 'may_ngang': ((1, .06, 0), (.03, 1, .02), 0, 0, 'phang'), 'may_len': ((1, .06, .02), (.02, .12, 1), 0, 0, 'phang'), 'may_xuong': ((1, .06, .02), (.02, .10, -1), 0, 0, 'phang'),
    'sen_cao': ((.60, .28, .62), (.10, .36, .95), 0, -38, 'sen'), 'sen_ngang': ((.86, .36, -.12), (.72, .56, .38), 70, -38, 'sen'), 'sen_thap': ((.60, .34, -.76), (.62, .70, -.12), 100, -34, 'sen'), 'cuon': ((.52, .55, -.52), (-.42, .82, .42), 40, 30, 'sen'),
    'canh_len': ((.95, .10, .34), (.95, .18, .10), 0, 28, 'mem'), 'canh_xuong': ((.88, .16, -.48), (.92, .28, -.18), 0, -26, 'mem'), 'song_len': ((.88, .30, .46), (.92, .40, -.02), 0, 30, 'mem'), 'song_xuong': ((.84, .32, -.55), (.88, .46, .10), 0, -30, 'mem'),
}
# tay chạm một điểm trên người: (x theo nửa vai, ra trước theo bề dài tay, lên theo khoảng hông tới vai), hướng khuỷu, xoay, cổ tay, bàn tay
CHAM_NGUOI = {
    'vo_tay': ((.40, .70, .84), (.22, -.25, -1), 0, 0, 'phang'), 'vo_cao': ((.13, .34, 1.95), (1, .5, .1), 20, 0, 'phang'), 'vo_ben': ((.75, .58, 1.12), (.5, -.1, -1), 20, 0, 'phang'), 'chong_hong': ((1.12, .06, .10), (1, -.55, .25), 0, 20, 'nam'),
    'vai': ((1.02, .28, 1.12), (1, .35, -.35), 0, 30, 'mem'), 'tim': ((.24, .36, .82), (1, .2, -.3), 0, 0, 'mem'), 'cam': ((.3, .42, 1.12), (.8, .2, -1), 60, 0, 'nam'), 'dui': ((.9, .42, -.20), (1, -.4, .3), 0, 0, 'mo'),
}
# gập (ngón cái, trỏ, giữa, út) độ
BAN = {'mem': (12, 14, 20, 26), 'mo': (0, 3, 3, 4), 'xoe': (-14, -6, -6, -8), 'phang': (22, 0, 0, 0), 'nam': (48, 82, 84, 86), 'chi': (46, 2, 82, 84), 'sen': (34, 40, 4, -8)}


def _tay_goc(u, f, xoay, gap):
    """Tay TRÁI: hướng hai đoạn (ngoài, trước, lên) -> quaternion vai; góc khuỷu, xoay cẳng, cổ tay (độ). Khuỷu chỉ gập theo bản lề, không bẻ ngang."""
    u, f = (_dv(np.array([v[0], -v[1], v[2]], float)) for v in (u, f)); c = float(np.clip(u@f, -1, .9962)); s = math.sqrt(1-c*c); n = u*float(u@f)-f
    if np.linalg.norm(n) < .06: n = np.array([0., 1., 0.])-u*u[1]
    e2 = _dv(n); return _quat(np.stack([u, e2, np.cross(u, e2)], 1)), math.atan2(s, c)/DO, xoay, gap


def _hai_doan(d, a, b, khuyu):
    """Tay hai đoạn dài a, b với tới vectơ d: hướng cánh tay và hướng cẳng tay, khuỷu chỉa về phía `khuyu`."""
    r = np.linalg.norm(d, axis=-1, keepdims=True); k = np.clip(r, abs(a-b)*1.02+1e-4, (a+b)*.985); t = d/np.maximum(r, 1e-9); p = _dv(khuyu-t*(khuyu*t).sum(-1, keepdims=True)); c = np.clip((a*a+k*k-b*b)/(2*a*k), -1, 1)
    e = a*(c*t+np.sqrt(1-c*c)*p); return e/a, _dv(t*k-e)


def _dang_tay(ten, sd):
    ten, _, ban = ten.partition(':')
    if ten in TAY: u, f, x, g, b = TAY[ten]
    elif ten in CHAM_NGUOI:
        (x, y, z), kh, xo, g, b = CHAM_NGUOI[ten]; K = sd['K']; v, h = K['vai_T'], K['hong']; a, c = (float(np.linalg.norm(K[p]-K[q])) for p, q in (('khuyu_T', 'vai_T'), ('co_tay_T', 'khuyu_T')))
        dich = np.array([x*(min(v[0], .36*sd['tay']) if ten.startswith('vo_') else v[0]), v[1]-y*sd['tay'], h[2]+z*(v[2]-h[2])])
        if ten == 'vo_cao': dich[2] = max(dich[2], v[2]+.80*sd['tay'])
        u, f = _hai_doan(dich-v, a, c, _dv(np.array([kh[0], -kh[1], kh[2]], float))); u, f = (np.array([q[0], -q[1], q[2]]) for q in (u, f)); x = xo
    else: raise ValueError(f'không có dáng tay {ten!r}')
    q, k, x, g = _tay_goc(u, f, x, g); return np.array([*q, k, x, g, *BAN[ban or b]])


# ───────────────────────── vũ đạo ─────────────────────────
# Mỗi câu: chan "nhịp chân x trước [cao] [hướng]" (x dương là sang trái của người nhảy; cao > 0 là chân đang ở trên không), tay "nhịp trái phải" (= là hai tay như nhau),
# than "nhịp khớp gập nghiêng xoay ..." (gập dương là cúi, nghiêng và xoay dương là về bên trái), got "nhịp chân độ" (kiễng gót), nhay "nhịp bật nhịp đáp độ cao",
# quay "nhịp bắt đầu, số nhịp, chiều"; nhun: nhún theo nhịp, lac: hông đưa qua lại, doi: động tác đổi trong mấy nhịp (nhỏ là gọn, mạnh)
def C(chan='', tay='', than='', got='', nhay='', quay='', luc=1, nam='', **k): return dict(chan=chan, tay=tay, than=than, got=got, nhay=nhay, quay=quay, luc=luc, nam=nam, **k)


DIEU = {}
def _dieu(ma, ten, bpm, cau, phach=4, doi=.9, nhun=.05, nhip_nhun=1, lac=.02, cuoi=.7, **k): DIEU[ma] = dict(ten=ten, bpm=bpm, cau=cau, phach=phach, doi=doi, nhun=nhun, nhip_nhun=nhip_nhun, lac=lac, cuoi=cuoi, **k)


_dieu('nhay_vui', 'Nhảy vui', (96, 118, 136), [
    C('1 T .28 0; 2 P .28 0; 3 P -.05 0; 4 T 0 0; 5 P -.28 0; 6 T -.28 0; 7 T .05 0; 8 P 0 0', '0 nguc =; 1 ngang nguc; 2 vo_tay =; 3 nguc ngang; 4 vo_tay =; 5 nguc ngang; 6 vo_tay =; 7 ngang nguc; 8 vo_tay =',
      '1 nguc 0 8 12 dau 0 -6 10; 2 nguc 6 0 0 dau 4 0 0; 3 nguc 0 -8 -12 dau 0 6 -10; 4 nguc 6 0 0 dau 4 0 0; 5 nguc 0 -8 -12 dau 0 6 -10; 6 nguc 6 0 0 dau 4 0 0; 7 nguc 0 8 12 dau 0 -6 10; 8 nguc 6 0 0'),
    C('1 T .14 .34 .20; 2 T 0 0; 3 P -.14 .34 .20; 4 P 0 0; 5 T .30 .14 .24; 6 T 0 0; 7 P -.30 .14 .24; 8 P 0 0', '0 xuoi =; 1 vung_sau vung_truoc; 2 chu_u =; 3 vung_truoc vung_sau; 4 chu_u =; 5 chu_v xuoi; 6 nguc =; 7 xuoi chu_v; 8 nguc =',
      '1 nguc -4 0 -14 dau 0 0 8; 2 nguc 5 0 0 dau 0 0 0; 3 nguc -4 0 14 dau 0 0 -8; 4 nguc 5 0 0 dau 0 0 0; 5 nguc 0 -12 0 dau 0 8 12; 6 nguc 4 0 0 dau 0 0 0; 7 nguc 0 12 0 dau 0 -8 -12; 8 nguc 4 0 0 dau 0 0 0'),
    C(tay='0 xuoi =; 1 chu_v =; 2 canh_ga =; 3 chu_v =; 4 canh_ga =; 5 cheo_len chong_hong; 6 chong_hong cheo_len; 7 chu_v =; 8 nguc =', got='.6 T 22; 1.4 T 0; 1.6 P 22; 2.4 P 0; 2.6 T 22; 3.4 T 0; 3.6 P 22; 4.4 P 0', nhay='4.55 5 .06; 5.55 6 .06; 6.5 7 .12',
      chan='5 T .16 0; 5 P -.16 0; 6 T .16 0; 6 P -.16 0; 7 T .22 0; 7 P -.22 0; 7.6 T 0 0; 8 P 0 0', than='1 nguc -6 0 0 dau -8 0 0; 2 nguc 8 0 0 dau 6 0 0; 3 nguc -6 0 0 dau -8 0 0; 4 nguc 8 0 0 dau 6 0 0; 5 nguc 0 -8 14 dau 0 0 8; 6 nguc 0 8 -14 dau 0 0 -8; 7 nguc -8 0 0 dau -8 0 0; 8 nguc 4 0 0 dau 0 0 0', luc=2),
    C(quay='0 4 1', chan='5 T .22 0; 6 T 0 0; 7 P -.22 0; 8 P 0 0', tay='0 nguc =; 1 ngang =; 3 cheo_len =; 4 nguc =; 5 mat_troi nguc; 6 nguc =; 7 nguc mat_troi; 8 nguc =', than='5 nguc 0 10 0 dau 0 6 0; 6 nguc 0 0 0; 7 nguc 0 -10 0 dau 0 -6 0; 8 nguc 0 0 0 dau 0 0 0'),
])
_dieu('hien_dai', 'Nhảy hiện đại', (88, 108, 126), [
    C('1 T .34 .05; 2 P .18 -.16; 3 T .50 0; 4 P .30 0; 5 P -.10 .05; 6 T -.02 -.16; 7 P -.28 0; 7.6 T 0 0; 8 P 0 0', '0 xuoi =; 1 dua_ngang tim; 2 tim =; 3 cheo_len cheo_xuong; 4 chu_u nguc; 5 tim dua_ngang; 6 tim =; 7 cheo_xuong cheo_len; 8 om_bong =',
      '1 nguc 0 10 18 dau 0 0 16; 2 nguc 10 0 -10 dau 10 0 0; 3 nguc -6 16 10 dau -6 6 14; 4 nguc 4 0 0 dau 0 0 0; 5 nguc 0 -10 -18 dau 0 0 -16; 6 nguc 10 0 10 dau 10 0 0; 7 nguc -6 -16 -10 dau -6 -6 -14; 8 nguc 8 0 0 dau 0 0 0'),
    C('1 T .20 0; 1 P -.20 0; 4.5 T .02 0; 5 P -.42 0; 7 T 0 0; 8 P 0 0', '0 om_bong =; 1 truoc =; 1.5 ngang =; 2.5 tren =; 3.5 tim =; 5 dua_cheo ngang; 6 tren chong_hong; 7 chu_u chu_u_xuong; 8 chu_u_xuong chu_u',
      '0 hong 0 0 0; 1 nguc 14 0 0 dau 14 0 0; 2.5 nguc -14 0 0 dau -16 0 0; 3.5 nguc 10 0 0 dau 12 0 0; 5 nguc 0 -14 -16 dau 0 0 -18; 6 nguc 0 12 0 dau 0 8 12; 7 nguc 0 0 14 dau 0 0 0; 8 nguc 0 0 -14 dau 0 0 0', nhay='.5 1 .05', luc=2),
    C('1 T .10 .30; 2 P -.02 .46; 3 T .06 .30; 4 P -.12 .10; 5 T .30 -.05 0 25; 6 T .30 -.05 0 25; 7 T 0 0; 8 P 0 0', '0 xuoi =; 1 vung_sau vung_truoc; 2 vung_truoc vung_sau; 3 keo_sau dam_truoc; 4 dam_truoc keo_sau; 5 chi_cheo chong_hong; 6 chi_xuong chong_hong; 7 chi_cheo nguc; 8 nguc =',
      '1 nguc 0 0 -16 dau 0 0 10; 2 nguc 0 0 16 dau 0 0 -10; 3 nguc 6 0 -20 dau 0 0 14; 4 nguc 6 0 20 dau 0 0 -14; 5 hong 0 -8 0 nguc -4 16 8 dau 0 0 18; 6 hong 0 6 0 nguc 10 0 0 dau 12 0 10; 7 hong 0 -8 0 nguc -4 14 8 dau 0 0 18; 8 hong 0 0 0 nguc 4 0 0 dau 0 0 0'),
    C(quay='0 3.4 -1', chan='4.5 T .24 0; 6 T .24 .30 .42; 7 T .05 0; 8 P 0 0', tay='0 ngang =; 1 om_bong =; 3 om_bong =; 4 xuoi =; 4.5 dam_xuong =; 6 ngang chu_v; 7 nguc =; 8 xuoi =', than='4.5 nguc 18 0 0 dau 10 0 0; 6 nguc -8 -8 0 dau -4 0 10; 7 nguc 8 0 0 dau 0 0 0; 8 nguc 0 0 0', luc=2),
], nhun=.045, cuoi=.4)
_dieu('hip_hop', 'Hip hop', (80, 95, 112), [
    C('0 T .10 0 0 12; 0 P -.10 0 0 -12; 1 T .30 0 0 22; 3 T .10 0 0 12; 5 P -.30 0 0 -22; 7 P -.10 0 0 -12', '0 nguc =; 1 canh_ga dam_xuong; 2 nguc =; 3 dam_xuong canh_ga; 4 nguc =; 5 dam_xuong canh_ga; 6 nguc =; 7 canh_ga dam_xuong; 8 nguc =',
      '0 hong 8 0 0 nguc 8 0 0; .5 nguc -2 0 0 dau -6 0 0; 1 nguc 16 10 14 dau 12 0 0; 1.5 nguc 2 4 8 dau -4 0 0; 2 nguc 16 0 0 dau 12 0 0; 2.5 nguc 0 0 0 dau -6 0 0; 3 nguc 16 -10 -14 dau 12 0 0; 3.5 nguc 2 -4 -8 dau -4 0 0; 4 nguc 16 0 0 dau 12 0 0; 4.5 nguc 0 0 0 dau -6 0 0; 5 nguc 16 -10 -14 dau 12 0 0; 5.5 nguc 2 -4 -8 dau -4 0 0; 6 nguc 16 0 0 dau 12 0 0; 6.5 nguc 0 0 0 dau -6 0 0; 7 nguc 16 10 14 dau 12 0 0; 7.5 nguc 2 0 0 dau -4 0 0; 8 nguc 8 0 0 hong 8 0 0'),
    C('0 T .10 0 0 12; 0 P -.10 0 0 -12; 1 T .20 .34 .16 10; 1.5 T .12 .12; 2 P -.16 -.06 0 -20; 3 P -.20 .34 .16 -10; 3.5 P -.12 .12; 4 T .16 -.06 0 20; 5 T .34 0 0 25; 5.5 P .10 0; 6 T .44 0 0 25; 7 P -.10 0 0 -12; 7.6 T .10 0 0 12',
      '0 nguc =; 1 keo_sau dam_truoc; 2 nguc =; 3 dam_truoc keo_sau; 4 nguc =; 5 dua_ngang canh_ga; 6 cheo_len canh_ga; 7 dam_xuong =; 8 nguc =',
      '0 hong 8 0 0 nguc 8 0 0; 1 nguc 4 0 -18 dau 6 0 12; 2 nguc 14 0 0 dau 12 0 0; 3 nguc 4 0 18 dau 6 0 -12; 4 nguc 14 0 0 dau 12 0 0; 5 nguc 6 14 10 dau 6 0 12; 6 nguc 2 18 14 dau 0 0 18; 7 nguc 20 0 0 dau 16 0 0; 8 nguc 8 0 0 dau 0 0 0'),
    C('0 T .10 0 0 12; 0 P -.10 0 0 -12; 1 T .28 0 0 28; 1 P -.28 0 0 -28; 2 T .06 0; 2 P -.06 0; 3 T .28 0 0 28; 3 P -.28 0 0 -28; 4 T .06 0; 4 P -.06 0; 5 T .32 0 0 28; 7.5 T .10 0 0 12', nhay='.6 1 .05; 1.6 2 .05; 2.6 3 .05; 3.6 4 .05',
      tay='0 nguc =; 1 dam_xuong =; 2 canh_ga =; 3 dam_xuong =; 4 canh_ga =; 5 chi_cheo chong_hong; 6 dua_cheo chong_hong; 7 chi_xuong keo_sau; 8 nguc =',
      than='0 hong 8 0 0 nguc 8 0 0; 1 nguc 18 0 0 dau 12 0 0; 2 nguc 4 0 0 dau -4 0 0; 3 nguc 18 0 0 dau 12 0 0; 4 nguc 4 0 0 dau -4 0 0; 5 nguc 0 16 12 dau 0 4 16; 6 nguc 8 -6 -18 dau 6 0 -10; 7 nguc 14 10 12 dau 10 0 10; 8 nguc 8 0 0 dau 0 0 0', luc=2),
    C('0 T .10 0 0 12; 0 P -.10 0 0 -12; 1 T .10 .18 0 12; 2 P -.10 .30 0 -12; 3 T .10 .18 0 12; 4 P -.10 0 0 -12; 4.6 T .10 0 0 12', '0 nguc =; 1 vai nguc; 2 vai =; 3 nguc vai; 4 nguc =; 5 vung_sau vung_truoc; 5.5 vung_truoc vung_sau; 6 vung_sau vung_truoc; 7 canh_ga =; 8 nguc =',
      '0 hong 8 0 0 nguc 8 0 0; 1 nguc 6 12 0 dau 0 8 0; 2 nguc 6 -12 0 dau 0 -8 0; 3 nguc 6 12 0 dau 0 8 0; 4 nguc 6 -12 0 dau 0 -8 0; 5 nguc 16 0 -14 dau 10 0 10; 5.5 nguc 16 0 14 dau 10 0 -10; 6 nguc 18 0 -14 dau 12 0 10; 7 nguc -4 0 0 dau -6 0 0; 8 nguc 10 0 0 dau 6 0 0'),
], doi=.5, nhun=.085, lac=.015, cuoi=.25)
_dieu('mua_mem', 'Múa mềm', (60, 76, 96), [
    C('2 T .34 .02 0 15; 4 P .02 0; 6 P -.36 .02 0 -15; 8 T 0 0; 8 P 0 0', '0 sen_thap:mem =; 2 dua_ngang vong_tren; 4 om_bong =; 6 vong_tren dua_ngang; 8 sen_thap:mem =', '2 nguc -4 16 12 dau -4 8 18 hong 0 4 6; 4 nguc 10 0 0 dau 12 0 0 hong 0 0 0; 6 nguc -4 -16 -12 dau -4 -8 -18 hong 0 -4 -6; 8 nguc 0 0 0 dau 0 0 0 hong 0 0 0'),
    C('2 T .08 .34; 4 P -.02 0; 6 T .06 -.30 0 25; 8 T 0 0', '0 sen_thap:mem =; 1 canh_xuong =; 2 canh_len =; 3 canh_xuong =; 4 canh_len =; 5 om_bong =; 6 vong_tren =; 7 vong_tren =; 8 sen_thap:mem =', '1 nguc 6 0 0 dau 8 0 0; 2 nguc -8 0 0 dau -10 0 0; 3 nguc 5 0 0 dau 6 0 0; 4 nguc -8 0 0 dau -10 0 0; 5 nguc 12 0 0 dau 14 0 0; 6.5 nguc -12 0 0 dau -16 0 0; 8 nguc 0 0 0 dau 0 0 0', got='5.4 P 0; 6.5 P 12; 7.6 P 0'),
    C(quay='0 6 1', chan='8 T 0 0', tay='0 sen_thap:mem =; 1 dua_ngang =; 3 vong_tren =; 5 vong_tren =; 6 dua_ngang =; 8 sen_thap:mem =', than='1.5 nguc 0 8 0 dau 0 6 10; 4.5 nguc -6 -6 0 dau -6 -4 0; 6.5 nguc 4 0 0 dau 0 0 0; 8 nguc 0 0 0', luc=2),
    C('1.5 T .26 .10 0 20; 4 P -.02 .02; 5.5 P -.26 .10 0 -20; 8 T 0 0; 8 P 0 0', '0 sen_thap:mem =; 1.5 song_len song_xuong; 2.5 song_xuong song_len; 3.5 song_len song_xuong; 4.5 om_bong =; 5.5 song_xuong song_len; 6.5 song_len song_xuong; 7.3 song_xuong song_len; 8 sen_thap:mem =',
      '1.5 nguc 0 12 8 dau 0 8 14; 2.5 nguc 0 -8 4 dau 0 -4 8; 3.5 nguc 0 10 8 dau 0 6 12; 4.5 nguc 8 0 0 dau 10 0 0; 5.5 nguc 0 -12 -8 dau 0 -8 -14; 6.5 nguc 0 8 -4 dau 0 4 -8; 7.3 nguc 0 -8 -4 dau 0 -4 -6; 8 nguc 0 0 0 dau 0 0 0'),
], doi=9, nhun=.02, nhip_nhun=2, lac=.012, cuoi=.45)
_dieu('dan_gian', 'Múa dân gian', (72, 92, 112), [
    C('1 T .20 .10; 2 P .08 .16 0 -10; 3 T .32 .06; 4 P .20 .10 .06; 5 P 0 .04; 6 T .10 .12 0 10; 7 P -.12 0; 8 T 0 0; 8 P 0 0', '0 cuon =; 2 sen_cao sen_ngang; 4 cuon sen_thap; 6 sen_ngang sen_cao; 8 cuon =', '0 co 0 0 0; 1 nguc 0 6 8 dau 0 4 8; 2 nguc 0 10 14 dau 4 10 16; 4 nguc 5 0 0 dau 6 -6 0; 6 nguc 0 -10 -14 dau 4 -10 -16; 8 nguc 0 0 0 dau 0 0 0'),
    C('1 T .06 .16; 2 P -.02 .30; 3 T .06 .42; 4 P -.02 .46 0; 5 T .04 .30; 6 P -.02 .16; 7 T .02 0; 8 P 0 0', '0 cuon =; 1 sen_thap cuon; 2 cuon sen_thap; 3 sen_ngang cuon; 4 sen_cao =; 5 sen_cao =; 6 cuon sen_ngang; 7 sen_thap =; 8 cuon =', '1 nguc 3 6 6 dau 4 6 10; 2 nguc 3 -6 -6 dau 4 -6 -10; 3 nguc 0 6 6 dau 0 6 10; 4 nguc -7 0 0 dau -8 0 0; 5 nguc -5 0 0 dau -4 0 0; 6 nguc 4 -6 -8 dau 5 -6 -10; 7 nguc 9 0 0 dau 10 0 0; 8 nguc 0 0 0 dau 0 0 0'),
    C(quay='0 5 1', chan='6 T .20 .08 0 15; 8 T 0 0', tay='0 sen_thap =; 1 sen_ngang =; 3 sen_cao sen_ngang; 5 sen_ngang sen_cao; 6 sen_cao sen_thap; 7 cuon =; 8 sen_thap =', than='2 nguc 0 8 0 dau 0 8 8; 5 nguc 0 -4 0 dau 0 0 0; 6 nguc 0 12 10 dau 0 8 14; 8 nguc 2 0 0 dau 0 0 0', luc=2),
    C('1 T .26 0; 2 P .06 -.12 0; 3 P -.10 0; 3.5 T 0 0; 4 P 0 0; 5 P -.26 0; 6 T -.06 -.12 0; 7 T .10 0; 7.5 P 0 0; 8 T 0 0', '0 sen_thap =; 1 sen_ngang chong_hong:mo; 2 sen_cao chong_hong:mo; 3 cuon chong_hong:mo; 4 sen_thap =; 5 chong_hong:mo sen_ngang; 6 chong_hong:mo sen_cao; 7 chong_hong:mo cuon; 8 sen_thap =',
      '1 nguc 0 -8 8 dau 0 6 12; 2 nguc 0 -12 12 dau 0 10 14; 4 nguc 3 0 0 dau 0 0 0; 5 nguc 0 8 -8 dau 0 -6 -12; 6 nguc 0 12 -12 dau 0 -10 -14; 8 nguc 2 0 0 dau 0 0 0'),
], doi=1.8, nhun=.035, lac=.018, cuoi=.6)
_dieu('khieu_vu_doi', 'Khiêu vũ đôi', (92, 112, 132), [
    C('1 T .30 0; 2 P .22 0; 3 T .56 0; 4 P .50 0 .05; 5 P 0 0; 6 T .08 0; 7 P -.28 0; 8 T 0 0; 8 P 0 0', '0 nam =', '1 nguc 0 5 0 dau 0 4 12; 3 nguc 0 8 0 dau 0 6 16; 4 nguc 0 0 0 dau 0 0 0; 5 nguc 0 -5 0 dau 0 -4 -12; 7 nguc 0 -8 0 dau 0 -6 -16; 8 nguc 0 0 0 dau 0 0 0', nam='0 1 1'),
    C('1 T .02 .30; 2 P 0 .24; 2.5 T .16 .28; 3 P -.02 .30; 5 P 0 -.04; 6 T 0 .04; 6.5 P -.16 0; 7 T 0 0; 8 P 0 0', '0 nam =', '1 nguc 0 4 6 dau 0 0 8; 3 nguc 0 -4 -6 dau 0 0 -8; 5 nguc 0 -4 -6 dau 0 0 -8; 7 nguc 0 4 6 dau 0 0 8; 8 nguc 0 0 0 dau 0 0 0', nam='0 1 1'),
    C(quay='1 4 1', chan='.8 P -.05 0; 6 T .16 0; 7 T 0 0', tay='0 nam =; 1 om_bong =; 2 dua_ngang =; 4 vong_tren chong_hong; 5.2 ngang =; 6.5 om_bong =; 8 nam =', than='6 nguc 0 8 0 dau 0 6 8; 7 nguc 0 0 0 dau 0 0 0', nam='0 1 1; .7 0 0; 6.8 0 0; 7.8 1 1', luc=2),
    C('1 T .34 -.04 0 25; 2 T 0 0; 3 P -.34 -.04 0 -25; 4 P 0 0; 5 T .14 .10 .14; 6 T 0 0; 7 P -.14 .10 .14; 8 P 0 0', '0 nam =; 1 ngang nam; 3 nam ngang; 5 nam =', '1 nguc 0 8 26 dau 0 4 16; 2 nguc 0 0 0 dau 0 0 0; 3 nguc 0 -8 -26 dau 0 -4 -16; 4 nguc 0 0 0 dau 0 0 0; 5 nguc 0 -6 0 dau 0 -4 0; 7 nguc 0 6 0 dau 0 4 0; 8 nguc 0 0 0 dau 0 0 0', nam='0 1 1; 1 0 1; 1.4 0 1; 2 1 1; 3 1 0; 3.4 1 0; 4 1 1'),
], doi=.95, nhun=.035, lac=.022, doi_ban=True)
_dieu('van_xo_doi', 'Vũ điệu xoay ba phách', (78, 96, 150), [
    C('1 T .06 .32; 2 P -.26 .30; 3 T -.10 .30; 4 P 0 -.02; 5 T .24 0; 6 P 0 0; 7 T .06 .32; 8 P -.26 .30; 9 T -.10 .30; 10 P 0 -.02; 11 T .24 0; 11.6 T 0 0; 12 P 0 0', '0 nam =', '1 nguc 0 -6 4 dau 0 -6 14; 4 nguc 0 6 -4 dau 0 6 14; 7 nguc 0 -6 4 dau 0 -6 14; 10 nguc 0 6 -4 dau 0 6 14; 12 nguc 0 0 0 dau 0 0 0', nam='0 1 1', dai=12),
    C('1 T .32 0; 2 P .24 -.05; 3 T .32 .02; 4 P -.04 0; 5 T .04 -.05; 6 P -.04 .02; 7 T .32 0; 8 P .24 -.05; 9 T .32 .02; 10 P -.04 0; 11 T 0 0; 12 P 0 0', '0 nam =', '1 nguc 0 9 0 dau 0 6 10; 4 nguc 0 -9 0 dau 0 -6 -10; 7 nguc 0 9 0 dau 0 6 10; 10 nguc 0 -9 0 dau 0 -6 -10; 12 nguc 0 0 0 dau 0 0 0', nam='0 1 1', dai=12),
    C(quay='1 6 1', chan='.8 P -.04 0; 9 T .24 .02 0 20; 11 T 0 0', tay='0 nam =; 1.2 om_bong =; 3 dua_ngang vong_tren; 5 vong_tren =; 7.5 dua_ngang =; 9 vong_tren dua_ngang; 10.5 om_bong =; 12 nam =', than='9 nguc 0 12 8 dau 0 8 12; 11 nguc 0 0 0 dau 0 0 0', nam='0 1 1; .8 0 0; 10.6 0 0; 11.8 1 1', dai=12, luc=2),
], phach=3, doi=2.2, nhun=.03, nhip_nhun=3, lac=.0, cuoi=.6, doi_ban=True)
_dieu('co_dong', 'Nhảy cổ động', (112, 132, 150), [
    C('1 T .26 0 0 15; 2 T 0 0; 3 P -.26 0 0 -15; 4 P 0 0; 5 T .20 0; 5 P -.20 0; 7 T 0 0; 7 P 0 0', nhay='4.5 5 .10; 6.5 7 .10', tay='0 chong_hong =; 1 chu_v =; 2 nguc =; 3 cheo_xuong =; 4 vo_tay =; 5 chu_v =; 6 ngang:nam =; 7 dam_len chong_hong; 8 chong_hong =',
      than='1 nguc -4 8 0 dau -6 0 0; 2 nguc 4 0 0 dau 0 0 0; 3 nguc 0 -8 0 dau 0 0 0; 4 nguc 5 0 0 dau 4 0 0; 5 nguc -8 0 0 dau -8 0 0; 6 nguc 0 0 0 dau 0 0 0; 7 nguc -4 0 -10 dau 0 0 6; 8 nguc 0 0 0 dau 0 0 0'),
    C('1 T .02 .22 .46; 2 T 0 0; 3 P -.02 .22 .46; 4 P 0 0; 5 T .06 .50 .62; 6 T 0 0; 7 P -.06 .50 .62; 8 P 0 0', '0 nguc =; 1 ngang:nam =; 2 nguc =; 3 ngang:nam =; 4 nguc =; 5 chu_v =; 6 nguc =; 7 chu_v =; 8 nguc =', '1 nguc 0 0 -8; 2 nguc 3 0 0; 3 nguc 0 0 8; 4 nguc 3 0 0; 5 nguc -8 0 0 dau -4 0 0; 6 nguc 4 0 0 dau 0 0 0; 7 nguc -8 0 0 dau -4 0 0; 8 nguc 4 0 0 dau 0 0 0', luc=2),
    C('1 T .20 0; 1 P -.20 0; 2 T 0 0; 2 P 0 0; 3 T .20 0; 3 P -.20 0; 4 T 0 0; 4 P 0 0; 5 P -.28 -.06 0 -20; 7 P 0 0', nhay='.55 1 .08; 1.55 2 .08; 2.55 3 .08; 3.55 4 .08; 6.4 7 .14', tay='0 vo_tay =; 1 chu_v =; 2 vo_tay =; 3 cheo_xuong =; 4 vo_tay =; 5 dam_len chong_hong; 6 dam_truoc chong_hong; 7 chu_v =; 8 chong_hong =',
      than='1 nguc -4 0 0; 2 nguc 5 0 0; 3 nguc -4 0 0; 4 nguc 5 0 0; 5 nguc 0 8 14 dau 0 0 8; 6 nguc 6 0 -14 dau 0 0 6; 7 nguc -8 0 0 dau -8 0 0; 8 nguc 2 0 0 dau 0 0 0', luc=2),
    C('1 T .28 0; 2 P .28 0; 3 T .56 0; 4 P .54 .02 .10; 5 P .28 0; 6 T .28 0; 7 P 0 0; 8 T 0 0', '0 chong_hong =; 1 ngang:nam chong_hong; 2 vo_tay =; 3 cheo_len:nam chong_hong; 4 vo_cao =; 5 chong_hong ngang:nam; 6 vo_tay =; 7 chong_hong cheo_len:nam; 8 vo_tay =', '1 nguc 0 6 8; 2 nguc 5 0 0; 3 nguc 0 10 8 dau 0 0 10; 4 nguc -5 0 0 dau -6 0 0; 5 nguc 0 -6 -8 dau 0 0 0; 6 nguc 5 0 0; 7 nguc 0 -10 -8 dau 0 0 -10; 8 nguc 4 0 0 dau 0 0 0'),
], doi=.42, nhun=.045, lac=.0, cuoi=.95)
_dieu('lac_lu', 'Lắc lư', (68, 92, 120), [
    C(tay='0 nguc:mem =; 2 om_bong nguc:mem; 4 nguc:mem om_bong; 6 om_bong nguc:mem; 8 nguc:mem =', than='0 hong 0 0 0 nguc 0 0 0; 1 hong 0 -7 0 nguc 0 12 6 dau 0 8 0; 3 hong 0 7 0 nguc 0 -12 -6 dau 0 -8 0; 5 hong 0 -7 0 nguc 0 12 6 dau 0 8 0; 7 hong 0 7 0 nguc 0 -12 -6 dau 0 -8 0; 8 hong 0 0 0 nguc 0 0 0 dau 0 0 0', got='.5 P 0; 1 P 18; 1.8 P 0; 2.4 T 0; 3 T 18; 3.8 T 0; 4.4 P 0; 5 P 18; 5.8 P 0; 6.4 T 0; 7 T 18; 7.7 T 0'),
    C('1 T .22 0; 2 P .16 0; 3 P -.02 0; 4 T 0 0; 5 P -.22 0; 6 T -.16 0; 7 T .02 0; 8 P 0 0', '0 nguc:mem =; 1 vung_truoc vung_sau; 3 vung_sau vung_truoc; 5 vung_sau vung_truoc; 7 vung_truoc vung_sau; 8 nguc:mem =', '1 nguc 0 9 -8 dau 0 8 8; 3 nguc 0 -9 8 dau 0 -8 -8; 5 nguc 0 -9 8 dau 0 -8 -8; 7 nguc 0 9 -8 dau 0 8 8; 8 nguc 0 0 0 dau 0 0 0'),
    C(tay='0 xuoi =; 1 chu_v =; 2 cheo_len vong_tren; 4 vong_tren cheo_len; 6 cheo_len vong_tren; 7.4 chu_v =; 8 nguc:mem =', than='0 hong 0 0 0; 2 hong 0 -8 0 nguc 0 16 0 dau 0 8 6; 4 hong 0 8 0 nguc 0 -16 0 dau 0 -8 -6; 6 hong 0 -8 0 nguc 0 16 0 dau 0 8 6; 8 hong 0 0 0 nguc 0 0 0 dau 0 0 0', luc=2),
], doi=9, nhun=.035, lac=.05, cuoi=.6)
_dieu('robot', 'Nhảy robot', (84, 104, 124), [
    C(tay='0 may_90 =; 1 may_ngang may_90; 2 may_len may_90; 3 may_len may_ngang; 4 may_len may_xuong; 5 may_xuong may_len; 6 may_ngang =; 7 may_90 =', than='1 dau 0 0 30; 2 dau 0 0 0; 3 dau 0 0 -30; 4 dau 0 0 0 nguc 0 0 16; 5 nguc 0 0 -16; 6 nguc 0 0 0; 7 nguc 12 0 0 dau 0 0 0; 7.6 nguc 0 0 0'),
    C('1 T .20 0; 2 P .14 0; 3 T .34 0; 4 P .28 0; 5 P .08 0; 6 T .14 0; 7 P 0 0; 8 T 0 0', '0 may_90 =; 1 may_len may_xuong; 2 may_xuong may_len; 3 may_len may_xuong; 4 may_ngang =; 5 may_xuong may_len; 6 may_len may_xuong; 7 may_xuong may_len; 8 may_90 =', '1 nguc 0 9 0 dau 0 0 24; 2 nguc 0 -9 0; 3 nguc 0 9 0; 4 nguc 0 0 0 dau 0 0 0; 5 nguc 0 -9 0 dau 0 0 -24; 6 nguc 0 9 0; 7 nguc 0 -9 0; 8 nguc 0 0 0 dau 0 0 0'),
    C(tay='0 may_90 =; 1 truoc:phang =; 2 ngang:phang =; 3 may_len =; 4 tren:phang =; 5 may_xuong =; 6 may_ngang may_xuong; 7 may_xuong may_ngang; 8 may_90 =', than='1 nguc 14 0 0 dau -10 0 0; 2 nguc 0 0 0 dau 0 0 0; 3 nguc 0 0 22; 4 nguc 0 0 -22; 5 nguc 24 0 0 dau 10 0 0; 6 nguc 24 0 16; 7 nguc 24 0 -16; 7.6 nguc 0 0 0 dau 0 0 0', luc=2),
    C('1 T 0 .20; 2 P 0 .34; 3 T 0 .34; 5 P 0 .20; 6 T 0 0; 7 P 0 0', '0 may_90 =; 1 vung_truoc:phang vung_sau:phang; 2 vung_sau:phang vung_truoc:phang; 3 may_90 =; 4 may_ngang may_len; 5 vung_truoc:phang vung_sau:phang; 6 vung_sau:phang vung_truoc:phang; 7 may_90 =', '3 dau 0 0 0; 3.5 dau 0 0 35; 4 dau 0 0 35; 4.6 dau 0 0 -35; 5 dau 0 0 0; 7.3 dau 0 18 0; 8 dau 0 0 0'),
], doi=.32, nhun=.0, lac=.0, cuoi=.1, cung=True)
_dieu('the_duc', 'Thể dục nhịp điệu', (108, 126, 142), [
    C('1 T .02 .16 .40; 2 T 0 0; 3 P -.02 .16 .40; 4 P 0 0; 5 T .02 .16 .40; 6 T 0 0; 7 P -.02 .16 .40; 8 P 0 0', '0 nguc =; 1 dam_len nguc; 2 nguc =; 3 nguc dam_len; 4 nguc =; 5 dam_truoc keo_sau; 6 nguc =; 7 keo_sau dam_truoc; 8 nguc =', '1 nguc 2 0 -6; 2 nguc 0 0 0; 3 nguc 2 0 6; 4 nguc 0 0 0; 5 nguc 2 0 -12; 6 nguc 0 0 0; 7 nguc 2 0 12; 8 nguc 0 0 0'),
    C('1 T .22 0; 1 P -.22 0; 2 T 0 0; 2 P 0 0; 3 T .22 0; 3 P -.22 0; 4 T 0 0; 4 P 0 0; 5 T .22 0; 5 P -.22 0; 6 T 0 0; 6 P 0 0; 7 T .22 0; 7 P -.22 0; 8 T 0 0; 8 P 0 0', nhay='.55 1 .07; 1.55 2 .07; 2.55 3 .07; 3.55 4 .07; 4.55 5 .07; 5.55 6 .07; 6.55 7 .07; 7.55 8 .07', tay='0 cheo_xuong =; 1 cheo_len =; 2 cheo_xuong =; 3 cheo_len =; 4 cheo_xuong =; 5 cheo_len =; 6 cheo_xuong =; 7 cheo_len =; 8 cheo_xuong =', luc=2),
    C('1 T .30 0 0 15; 2 T .30 0 0 15; 4 T 0 0; 5 P -.30 0 0 -15; 8 P 0 0', '0 chong_hong =; 1 chong_hong tren; 2 chong_hong tren; 3 chong_hong ngang; 4 chong_hong =; 5 tren chong_hong; 6 tren chong_hong; 7 ngang chong_hong; 8 chong_hong =', '1 nguc 0 16 0 dau 0 6 0; 2 nguc 0 22 0 dau 0 8 0; 3 nguc 0 4 0 dau 0 0 0; 5 nguc 0 -16 0 dau 0 -6 0; 6 nguc 0 -22 0 dau 0 -8 0; 7 nguc 0 -4 0 dau 0 0 0; 8 nguc 0 0 0'),
    C('1 T .28 0; 2 P .28 0; 3 T .56 0; 4 P .54 0 .08; 5 P .26 0; 6 T .26 0; 7 P 0 0; 8 T 0 0', '0 nguc =; 1 canh_ga =; 2 ngang:nam =; 3 canh_ga =; 4 vo_tay =; 5 canh_ga =; 6 ngang:nam =; 7 canh_ga =; 8 nguc =', '4 nguc 4 0 0; 5 nguc 0 0 0'),
], doi=.55, nhun=.035, lac=.0, cuoi=.8)
_dieu('thieu_nhi', 'Nhảy thiếu nhi', (92, 112, 130), [
    C('5 T .16 0; 6 T 0 0; 7 P -.16 0; 8 P 0 0', '0 chong_hong =; 1 vo_tay =; 2 xuoi =; 3 vo_tay =; 4 xuoi =; 5 mat_troi chong_hong; 6 chong_hong =; 7 chong_hong mat_troi; 8 chong_hong =', '1 nguc 8 0 0 dau 6 0 0; 2 nguc 0 0 0 dau 0 0 0; 3 nguc 8 0 0 dau 6 0 0; 4 nguc 0 0 0 dau 0 0 0; 5 nguc 0 12 0 dau 0 10 0; 6 nguc 0 0 0 dau 0 0 0; 7 nguc 0 -12 0 dau 0 -10 0; 8 nguc 0 0 0 dau 0 0 0'),
    C(tay='0 tho =; 4 tho =; 5 vo_tay =; 6 chu_v =; 7 vo_tay =; 8 tho =', nhay='.6 1 .06; 1.6 2 .06; 2.6 3 .06; 5.5 6 .09', than='1 dau 0 12 0; 2 dau 0 -12 0; 3 dau 0 12 0; 4 dau 0 0 0; 5 nguc 6 0 0; 6 nguc -6 0 0 dau -6 0 0; 7 nguc 6 0 0 dau 4 0 0; 8 nguc 0 0 0 dau 0 0 0'),
    C(quay='0 5 1', chan='6 T .12 .24 0; 7 T 0 0', tay='0 chong_hong =; 1 canh_len =; 2 canh_xuong =; 3 canh_len =; 4 canh_xuong =; 5 canh_len =; 6 vay chong_hong; 6.5 mat_troi chong_hong; 7 vay chong_hong; 8 chong_hong =', than='6 nguc 4 8 0 dau 0 10 0; 7 nguc 0 0 0 dau 0 0 0', luc=2),
    C('1 T .20 .18 0 10; 2 T 0 0; 3 P -.20 .18 0 -10; 4 P 0 0; 5 T .02 .14 .26; 6 T 0 0; 7 P -.02 .14 .26; 8 P 0 0', '0 vai =; 1 ngua_tay vai; 2 vai =; 3 vai ngua_tay; 4 vai =; 5 vung_truoc vung_sau; 6 vung_sau vung_truoc; 7 vung_sau vung_truoc; 8 vai =', '1 nguc 5 0 10 dau 0 8 8; 2 nguc 0 0 0 dau 0 0 0; 3 nguc 5 0 -10 dau 0 -8 -8; 4 nguc 0 0 0 dau 0 0 0; 5 dau 0 8 0; 7 dau 0 -8 0; 8 dau 0 0 0'),
], doi=.6, nhun=.055, lac=.02, cuoi=1.)
_dieu('an_mung', 'Ăn mừng', (104, 124, 144), [
    C(nhay='.5 1 .13; 1.5 2 .13; 2.5 3 .13; 3.5 4 .13', chan='5 T .26 0; 6 T 0 0; 7 P -.26 0; 8 P 0 0', tay='0 nguc =; 1 dam_len nguc; 2 nguc dam_len; 3 dam_len nguc; 4 nguc dam_len; 5 chu_v =; 6 nguc =; 7 chu_v =; 8 nguc =', than='1 nguc -4 0 -8 dau -8 0 0; 2 nguc -4 0 8 dau -8 0 0; 3 nguc -4 0 -8 dau -8 0 0; 4 nguc -4 0 8 dau -8 0 0; 5 nguc -4 12 0 dau -4 6 0; 6 nguc 6 0 0 dau 0 0 0; 7 nguc -4 -12 0 dau -4 -6 0; 8 nguc 6 0 0 dau 0 0 0', luc=2),
    C('1 T .24 0; 1 P -.24 0; 4 T 0 0; 4 P 0 0; 7 T .16 0; 7 P -.16 0; 8 T 0 0; 8 P 0 0', nhay='.6 1 .06; 3.5 4 .08; 6.3 7 .2; 7.6 8 .04', tay='0 nguc =; 1 dam_xuong =; 2 keo_sau =; 3 dam_xuong =; 4 nguc =; 5 vo_cao =; 6 nguc =; 7 chu_v =; 8 nguc =', than='1 nguc 18 0 0 dau 0 0 0; 2 nguc -6 0 0 dau -8 0 0; 3 nguc 18 0 0 dau 0 0 0; 4 nguc 0 0 0 dau 0 0 0; 5 nguc -4 0 0 dau -6 0 0; 6 nguc 14 0 0 dau 0 0 0; 7 nguc -10 0 0 dau -10 0 0; 8 nguc 8 0 0 dau 0 0 0', luc=2),
    C('1 T .18 .02 .20; 2 T 0 0; 3 P -.18 .02 .20; 4 P 0 0; 5 T .18 .02 .20; 6 T 0 0; 7 P -.18 .02 .20; 8 P 0 0', '0 nguc =; 1 chi_cheo chong_hong; 2 nguc =; 3 chong_hong chi_cheo; 4 nguc =; 5 vo_tay =; 6 cheo_len =; 7 vo_tay =; 8 nguc =', '1 nguc 0 -10 0 dau 0 0 12; 2 nguc 4 0 0 dau 0 0 0; 3 nguc 0 10 0 dau 0 0 -12; 4 nguc 4 0 0 dau 0 0 0; 5 nguc 5 0 0; 6 nguc -5 0 0 dau -5 0 0; 7 nguc 5 0 0; 8 nguc 3 0 0 dau 0 0 0'),
], doi=.45, nhun=.06, lac=.0, cuoi=1.)
# bốn chân: chân T, P là hai chân sau, TT, TP là hai chân trước
_dieu('bon_chan', 'Nhún nhảy bốn chân', (84, 110, 138), [
    C(than='1 hong 0 6 8 nguc 0 -4 -10 dau 0 12 10; 2 hong 0 -6 -8 nguc 0 4 10 dau 0 -12 -10; 3 hong 0 6 8 nguc 0 -4 -10 dau 0 12 10; 4 hong 0 -6 -8 nguc 0 4 10 dau 0 -12 -10; 5 hong 0 6 8 nguc 0 -4 -10 dau 0 12 10; 6 hong 0 -6 -8 nguc 0 4 10 dau 0 -12 -10; 7 hong 0 0 0 nguc 0 0 0 dau -14 0 0; 8 hong 0 0 0 dau 0 0 0'),
    C('1 TT .06 .14 .30; 2 TT 0 0; 3 TP -.06 .14 .30; 4 TP 0 0; 5 T .10 .04 .16; 6 T 0 0; 7 P -.10 .04 .16; 8 P 0 0', than='1 dau 0 10 12 hong 0 0 -4; 2 dau 6 0 0 hong 0 0 0; 3 dau 0 -10 -12 hong 0 0 4; 4 dau 6 0 0 hong 0 0 0; 5 hong 0 -7 6 dau 0 -8 -8; 6 hong 0 0 0 dau 4 0 0; 7 hong 0 7 -6 dau 0 8 8; 8 hong 0 0 0 dau 0 0 0'),
    C('1 TT 0 .10 .34; 1 TP 0 .10 .34; 2 TT 0 0; 2 TP 0 0; 3 TT 0 .10 .34; 3 TP 0 .10 .34; 4 TT 0 0; 4 TP 0 0; 5 TT .14 0; 6 TP .10 0; 7 TT 0 0; 8 TP 0 0', than='1 hong -20 0 0 dau 14 0 0; 2 hong 4 0 0 dau 4 0 0; 3 hong -20 0 0 dau 14 0 0; 4 hong 4 0 0 dau 8 0 0; 5 hong 0 0 0 nguc 0 0 14 dau 0 0 14; 6 nguc 0 0 6 dau 0 12 0; 7 nguc 0 0 0 dau 0 -12 0; 8 dau 0 0 0', luc=2),
    C('1 TT .20 0; 1.5 T .20 0; 2 TP .20 0; 2.5 P .20 0; 5 TP 0 0; 5.5 P 0 0; 6 TT 0 0; 6.5 T 0 0', nhay='3 3.5 .10; 7 7.5 .10', than='1 dau 0 0 18; 3 hong 6 0 0 dau 8 0 0; 3.4 hong -4 0 0 dau -10 0 0; 4 hong 0 0 0 dau 0 0 0; 5 dau 0 0 -18; 7 hong 6 0 0 dau 8 0 0; 7.4 hong -4 0 0 dau -10 0 0; 8 hong 0 0 0 dau 0 0 0', luc=2),
], doi=.8, nhun=.06, lac=.02, cuoi=.9, than=('bon_chan',))


def _tach(s): return [q.split() for q in s.split(';') if q.strip()]
def _so(ds): return [float(x) for x in ds]
def _o(b): return round(float(b)*O_NHIP)/O_NHIP      # lúc nhấc chân, đặt chân, bật, đáp đều rơi đúng một mốc ghi ra


def _guong_cau(c, lui=False):
    """Đổi trái phải cả câu. lui: đổi luôn trước sau của bước chân, dành cho người theo trong nhảy đôi."""
    d = {'T': 'P', 'P': 'T', 'TT': 'TP', 'TP': 'TT'}; dau = -1 if lui else 1; ra = dict(c)
    ra['chan'] = '; '.join(' '.join([b, d[f], repr(-float(x)), repr(dau*float(y)), *q[:1], *(repr(-float(z)) for z in q[1:])]) for b, f, x, y, *q in _tach(c['chan']))
    ra['tay'] = '; '.join(f"{b} {t if p == '=' else p} {'=' if p == '=' else t}" for b, t, p in _tach(c['tay']))
    def t3(q): return [q[0], *sum(([k, a, repr(-float(y)), repr(-float(z))] for k, a, y, z in zip(q[1::4], q[2::4], q[3::4], q[4::4])), [])]
    ra['than'] = '; '.join(' '.join(t3(q)) for q in _tach(c['than'])); ra['got'] = '; '.join(f'{b} {d[f]} {v}' for b, f, v in _tach(c['got'])); ra['nam'] = '; '.join(f'{b} {p} {t}' for b, t, p in _tach(c['nam']))
    if c['quay']: b, n, h = c['quay'].split(); ra['quay'] = f'{b} {n} {-int(h)}'
    return ra


def _xep(ma, so_cau, hat, manh=None):
    """Thứ tự câu cho một bài dài: câu gốc, câu gương, đổi câu; hai câu liền nhau không trùng. manh: câu thứ mấy rơi vào cao trào thì lấy câu mạnh."""
    ds = DIEU[ma]['cau']; r = np.random.default_rng([sum(map(ord, ma)), int(hat)]); n = len(ds); dung = np.zeros((n, 2)); ra = []; to = [i for i in range(n) if ds[i]['luc'] > 1]; nho = [i for i in range(n) if ds[i]['luc'] <= 1] or list(range(n))
    for i in range(so_cau):
        m = manh[i] if manh is not None and i < len(manh) else None; ung = to if m and to else nho if m is False else range(n); truoc = ra[-1] if ra else None; hai = {a for a, _ in ra[-2:]}
        def diem(q): return dung[q].copy()*2+dung[q[0]].sum()+(100 if q == truoc else 0)+(8 if truoc and q[0] == truoc[0] else 0)+(3 if q[0] in hai else 0)+(q[1]*.6)+r.random()*.5
        if i == 0 and m is None and hat == 0: q = (0, 0)      # mở bài bằng câu đầu, dễ nhận ra điệu
        else: q = min(((a, g) for a in ung for g in (0, 1)), key=diem)
        dung[q] += 1; ra.append(q)
    return ra


def _gop(cau, vong):
    """Nối các câu thành đường liền cho cả bài: bàn chân, tay, thân. Chân cuối câu lệch chỗ thì tự bước về cho câu sau."""
    chan, tay, than, got, nhay, nam, b0, vong_quay = {}, [], {}, {}, [], [], 0., 0.; dang = {}
    for c in cau:
        dai = c.get('dai', 8); buoc = [(_o(b0+float(b)), f, float(x), float(y), float(q[0]) if q else 0., float(q[1]) if len(q) > 1 else 0.) for b, f, x, y, *q in _tach(c['chan'])]; them = 0.
        if c['quay']:      # xoay một vòng bằng nhiều bước nhỏ đổi chân, bước cuối khép chân
            b, n, h = _so(c['quay'].split()); them = 360*h; dau = 'TP' if h > 0 else 'PT'; m = int(max(5, min(9, round(2*n))))
            for i in range(m): buoc.append((_o(b0+b+n*(i+1)/m), dau[(i+1) % 2], None, None, 0., min(360, 360*(i+1)/(m-1))*h))
        for b, f, x, y, z, g in sorted(buoc, key=lambda q: q[0]): chan.setdefault(f, []).append((b, x, y, z, g+vong_quay if not (them and x is not None and b > b0+_so(c['quay'].split())[0]) else g+vong_quay+them))
        vong_quay += them
        for b, *q in _tach(c['tay']) or [['0', 'xuoi', '=']]: tay.append((b0+float(b), q[0], q[0] if q[1] == '=' else q[1]))
        co = {}
        for q in _tach(c['than']):
            for k, *g in zip(q[1::4], q[2::4], q[3::4], q[4::4]): co.setdefault(k, []).append((b0+float(q[0]), _so(g)))
        for k in {*than, *co}:
            ds = co.get(k, []); than.setdefault(k, [])
            if not ds or ds[0][0] > b0+.01: than[k].append((b0, [0., 0., 0.]))
            than[k] += ds
        for b, f, v in _tach(c['got']): got.setdefault(f, []).append((b0+float(b), float(v)))
        nhay += [(_o(b0+_so(q)[0]), _o(b0+_so(q)[1]), float(q[2])) for q in _tach(c['nhay'])]; nam += [(b0+float(b), float(t), float(p)) for b, t, p in _tach(c['nam']) or [['0', 0, 0]]]; b0 += dai
    return dict(chan=chan, tay=tay, than=than, got=got, nhay=nhay, nam=nam, dai=b0, xoay=vong_quay)


def _duong(moc, B, dai, vong, doi):
    """Đường mượt qua các mốc [(nhịp, vectơ)]; doi: chỉ đổi dáng trong chừng ấy nhịp trước mốc, trước đó giữ yên."""
    d = {}
    for b, v in moc: d[round(b, 4)] = np.atleast_1d(np.asarray(v, float))
    if vong: d.setdefault(0., d.get(round(dai, 4), d[max(d)])); d.pop(round(dai, 4), None); ks = sorted(d); X = [k+dai*j for j in (-1, 0, 1) for k in ks]; Y = [d[k] for _ in range(3) for k in ks]
    else: X = sorted(d); Y = [d[k] for k in X]; X = [min(X[0], 0)-1, *X, max(X[-1], dai)+1]; Y = [Y[0], *Y, Y[-1]]
    x, y = [X[0]], [Y[0]]
    for a, v in zip(X[1:], Y[1:]):
        if a-x[-1] > doi*1.2: x.append(a-doi); y.append(y[-1])
        x.append(a); y.append(v)
    return PchipInterpolator(x, np.array(y), axis=0)(B)


def _lien_quat(ds):
    """Đổi dấu quaternion để hai mốc liền nhau đi đường ngắn."""
    ra = [ds[0].copy()]
    for v in ds[1:]: v = v.copy(); v[:4] *= -1 if v[:4]@ra[-1][:4] < 0 else 1; ra.append(v)
    return ra


# ───────────────────────── tính dáng ─────────────────────────
def _chan_dat(moc, goc, L, B, dai, vong, nhay, xoay, tam):
    """Đường đi của cổ chân lúc bàn chân phẳng: vị trí, hướng, và lúc nào đang trụ. Bước nào cũng nhấc lên rồi đặt xuống, nên không bao giờ lết."""
    r = goc-tam
    def cho(x, y, z, g):
        if x is None: c, s = math.cos(g*DO), math.sin(g*DO); return np.array([tam[0]+c*r[0]-s*r[1], tam[1]+s*r[0]+c*r[1], goc[2], g])
        return np.array([goc[0]+x*L, goc[1]-y*L, goc[2]+z*L, g])
    ds = [(b, cho(x, y, z, g), z > 0) for b, x, y, z, g in sorted(moc, key=lambda q: q[0])]; dau = (0., cho(0, 0, 0, 0), False)
    if ds and ds[0][0] < .01: dau = ds.pop(0)
    cuoi = ds[-1][1] if ds else dau[1]; dich = dau[1]+[0, 0, 0, xoay]
    if vong and np.abs(cuoi-dich).max() > 1e-6: ds.append((dai, dich, False))
    n = len(B); P = np.tile(dau[1], (n, 1)); tru = np.ones(n, bool) if not dau[2] else np.zeros(n, bool); truoc, bt, tren = dau[1], 0., dau[2]; doan = []
    for b, v, bay in ds:
        nh = next(((a, e) for a, e, _ in nhay if abs(e-b) < .02), None); lau = b-nh[0] if nh else min(b-bt, max(.375, _o(min(.8, .45+.5*np.linalg.norm(v[:2]-truoc[:2])/L+abs(v[3]-truoc[3])/300))))
        d = (B-(b-lau))/max(lau, 1e-6); k = d > 0; u = _muot(d[k])[:, None]; Q = truoc+(v-truoc)*u; e = np.clip(d[k], 0, 1)
        if not nh and not bay and not tren and np.abs(v-truoc).max() > 1e-6: Q[:, 2] += (.055+.10*min(1, np.linalg.norm(v[:2]-truoc[:2])/L))*L*np.sin(math.pi*e)**2
        P[k] = Q; dung = np.abs(v-truoc).max() < 1e-6 and not bay and not tren
        tru[k & (d < 1)] &= dung; tru[d >= 1] = not bay
        if not tren and b-lau > bt+1e-6 or dung: doan.append((bt, b if dung else b-lau))
        truoc, bt, tren = v, b, bay
    if not tren and dai > bt+1e-6: doan.append((bt, dai))
    for a, e, h in nhay:
        u = (B-a)/(e-a); k = (u > 0) & (u < 1); P[k, 2] += 4*u[k]*(1-u[k])*h*L; tru[k] = False; doan = [q for x, y in doan for q in ((x, min(y, a)), (max(x, e), y)) if q[1]-q[0] > 1e-6]
    ra = []
    for a, e in sorted(doan):
        if ra and a-ra[-1][1] < 1e-6: ra[-1][1] = e
        else: ra.append([a, e])
    return P, tru, [(a, e) for a, e in ra]


def _chan_ik(a, b, dich, truc, chieu):
    """Hai đoạn a, b (tư thế gốc), điểm cuối tới `dich` tính từ khớp trên: ma trận khớp trên và góc gập khớp giữa quanh trục X. truc: hướng trục gập mong muốn."""
    A, B_, C_ = a[1]*b[1]+a[2]*b[2], a[2]*b[1]-a[1]*b[2], a[0]*b[0]; R = math.hypot(A, B_); ph = math.atan2(B_, A); tt = a@a+b@b+2*C_
    r = np.linalg.norm(dich, axis=1); r = np.clip(r, math.sqrt(max(1e-9, tt-2*R))*1.05+1e-6, math.sqrt(tt+2*R)*.9995); th = ph+chieu*np.arccos(np.clip((r*r-tt)/(2*R), -1, 1))
    v = a+_nhan(_truc(0, th), b); e1 = _dv(v); X = np.array([1., 0, 0]); e2 = _dv(X-e1*(e1@X)[:, None]); g1 = _dv(dich); g2 = _dv(truc-g1*(g1*truc).sum(1, keepdims=True))
    E = np.stack([e1, e2, np.cross(e1, e2)], -1); G = np.stack([g1, g2, np.cross(g1, g2)], -1); return G@_chuyen(E), th


def _min_mem(ds, k):
    """Giá trị nhỏ nhất nhưng bo tròn chỗ đổi, để hông không giật; luôn không lớn hơn giá trị nhỏ nhất thật."""
    ds = np.stack(ds); m = ds.min(0); return m-k*np.log(np.exp(-(ds-m)/k).sum(0))


def _tinh(g, sd, B, d, vong, cao_nam=None):
    """Dáng của cả dãy nhịp B: ma trận xoay riêng của từng khớp, vị trí hông (mét), quãng trụ của từng chân."""
    K, L, dai, n = sd['K'], sd['L'], g['dai'], len(B); bon = sd['loai'] == 'bon_chan'; I = np.tile(np.eye(3), (n, 1, 1)); W = {}; R = {}; doi = d['doi']; duong = lambda m, tre=0., doi_=doi: _duong(m, B-tre, dai, vong, doi_)
    vao = 1. if vong else _muot(np.minimum(B, dai-B)/.8)      # bài không lặp: vào và ra khỏi nhịp nhún cho êm
    # bàn chân
    chan = [(f'{ten}_{b}', b if ten == 'hang' else 'T'+b, bo) for bo in sd['chan'] for ten in bo[:1] for b in 'TP']; tam = np.mean([K[f'{bo[2]}_{b}'] for _, _, bo in chan[::2] for b in 'TP'], axis=0); F, TRU, CHAM = {}, {}, []
    for ten, ma, bo in chan:
        moc = g['chan'].get(ma, [])
        if sd.get('vay') and not bon: moc = [(b, x, y if z <= 0 or y is None else y*.5, min(z*.45, VAY_CAO) if z > 0 else z, q) for b, x, y, z, q in moc]
        p, t, ds = _chan_dat(moc, K[f'{bo[2]}_{ten[-1]}'], g.get('buoc') or L, B, dai, vong, g['nhay'], g['xoay'], tam); F[ten], TRU[ten] = p, t; CHAM += [(f'{bo[2]}_{ten[-1]}', a, e) for a, e in ds]
    # trọng tâm đi theo chân trụ
    buoc = B[1]-B[0] if n > 1 else 1.; mem = lambda x, s: gaussian_filter1d(x, s/buoc, axis=0, mode='nearest') if n > 3 else x
    def mem_vong(x, s, them=0.):
        if not vong or n < 8: return mem(x, s)
        m = n-1; y = np.concatenate([x[:m]-them, x[:m], x[:m]+them, x[:1]+2*them]); return gaussian_filter1d(y, s/buoc, axis=0)[m:2*m+1]
    w = {k: mem_vong(np.where(TRU[k], 1., .30), .22) for k in F}; tong = sum(w.values()); goc_h = K['hong']; yaw = mem_vong(sum(F[k][:, 3] for k in F)/len(F), .28, g['xoay'])
    lech = sum((F[k][:, :2]-K[f'{bo[2]}_{k[-1]}'][:2])*w[k][:, None] for k, _, bo in chan)/tong[:, None]; deu = sum(F[k][:, :2] for k in F)/len(F)-tam[:2]; nang = sum(F[k][:, :2]*w[k][:, None] for k in F)/tong[:, None]-tam[:2]
    c, s = np.cos(yaw*DO), np.sin(yaw*DO); X = np.zeros((n, 3)); r0 = goc_h[:2]-tam[:2]; X[:, :2] = tam[:2]+mem_vong(deu+(nang-deu)*(.75 if not bon else .5), .20)+np.stack([c*r0[0]-s*r0[1], s*r0[0]+c*r0[1]], 1)
    # nhún, đưa hông
    ph = 2*math.pi*B/d['nhip_nhun']; nh = (.5+.5*np.cos(ph)); sau = nh**1.4 if d['nhip_nhun'] < 3 else .5-.5*np.cos(ph-2.0); X[:, 2] = goc_h[2]-L*(.022+vao*d['nhun']*sau); lac = g.get('dau', 1)*vao*np.sin(math.pi*B+.35); X[:, 0] += c*lac*d['lac']*L; X[:, 1] += s*lac*d['lac']*L
    for a, e, h in g['nhay']:
        u = (B-a)/(e-a); k = (u > 0) & (u < 1); X[k, 2] += 4*u[k]*(1-u[k])*h*L*1.02
        for tamb, r_, sau_ in ((a-.10, .30, .55), (e+.12, .30, .7)):      # khuỵu gối trước khi bật và sau khi đáp
            for j in ((-1, 0, 1) if vong else (0,)): X[:, 2] -= L*min(.13, h*sau_+.02)*np.exp(-((B-tamb-j*dai)/(r_*.55))**2)
    # thân
    T = {k: duong(m, .05 if k == 'dau' else 0) for k, m in g['than'].items()}; kh = lambda k: T.get(k, np.zeros((n, 3))).copy(); song = 0 if d.get('cung') else 1
    H = kh('hong'); H[:, 1] += -lac*d['lac']*180*song; ng = kh('nguc'); ng[:, 1] += lac*d['lac']*150*song; ng[:, 0] += vao*song*d['nhun']*(60 if not bon else 25)*np.cos(2*math.pi*B/d['nhip_nhun']-.5); da = kh('dau'); da[:, 0] += vao*song*d['nhun']*(70 if not bon else 105)*np.cos(2*math.pi*B/d['nhip_nhun']-.9); da[:, 1] += -lac*d['lac']*90*song
    ng[:, 0] += .9*song*np.sin(2*math.pi*B/max(4, round(dai/round(dai/4)))+.7)      # hơi thở
    R['hong'] = _truc(2, yaw*DO)@ma_tran(H); R['lung'] = ma_tran(ng*.42); R['nguc'] = ma_tran(ng*.58); R['co'] = ma_tran(da*.38+kh('co')); R['dau'] = ma_tran(da*.62); CO = {}
    CO['hong'] = X; W['hong'] = R['hong']
    # hông không được cao quá tầm với của bàn chân đang đặt: kiễng gót trước, rồi mới hạ hông
    G = {}
    for ten, ma, bo in chan:
        m = g['got'].get(ma); G[ten] = np.clip(duong(m, 0, 9)[:, 0], 0, 60) if m else np.zeros(n); bay = (F[ten][:, 2]-K[f'{bo[2]}_{ten[-1]}'][2])/L; G[ten] = G[ten]+np.clip(bay, 0, .25)*110      # chân rời đất thì mũi chân chúi xuống
    def ban_chan(ten, bo):
        b = ten[-1]; mui, cc = K[f'{bo[3]}_{b}'], K[f'{bo[2]}_{b}']; quay = _truc(2, F[ten][:, 3]*DO); nga = _truc(0, G[ten]*DO); return F[ten][:, :3]+_nhan(quay, mui-cc+_nhan(nga, cc-mui)), quay@nga      # kiễng gót: xoay quanh khớp mũi chân, mũi chân đứng yên
    def noi(k, p): CO[k] = CO[p]+_nhan(W[p], K[k]-K[p]); W[k] = W[p]@R[k] if k in R else W[p]
    def than():
        CO['hong'] = X
        for k, p in (('lung', 'hong'), ('nguc', 'lung'), ('co', 'nguc'), ('dau', 'co')): noi(k, p)
    DICH = {ten: ban_chan(ten, bo) for ten, _, bo in chan}
    for _ in range(2 if bon else 1):
        than(); tran = [X[:, 2]+.35*L]
        for ten, ma, bo in chan:
            p = 'hong' if bo[0] == 'hang' else 'nguc'; g0 = CO[p]+_nhan(W[p], K[ten]-K[p]); b = ten[-1]; tam_voi = (np.linalg.norm(K[f'{bo[1]}_{b}']-K[ten])+np.linalg.norm(K[f'{bo[2]}_{b}']-K[f'{bo[1]}_{b}']))*.988; v = DICH[ten][0]; ngang = np.minimum(np.hypot(*(v-g0)[:, :2].T), tam_voi*.97)
            tran.append(v[:, 2]+np.sqrt(tam_voi**2-ngang**2)-(g0[:, 2]-X[:, 2]))
        X[:, 2] = _min_mem([X[:, 2], *tran[1:]], .008*L)
    than()
    for ten, ma, bo in chan:
        b = ten[-1]; p = 'hong' if bo[0] == 'hang' else 'nguc'; g0 = CO[p]+_nhan(W[p], K[ten]-K[p]); v, xo = DICH[ten]; a_, b_ = K[f'{bo[1]}_{b}']-K[ten], K[f'{bo[2]}_{b}']-K[f'{bo[1]}_{b}']; chieu = 1 if bo[0] == 'hang' else -1
        yc = F[ten][:, 3]*.65+yaw*.35; truc = np.stack([np.cos(yc*DO), np.sin(yc*DO), 0*yc], 1); Wi = _chuyen(W[p]); Rh, th = _chan_ik(a_, b_, _nhan(Wi, v-g0), _nhan(Wi, truc), chieu)
        R[ten] = Rh; R[f'{bo[1]}_{b}'] = _truc(0, th); CO[ten] = g0; W[ten] = W[p]@Rh; noi(f'{bo[1]}_{b}', ten); k = f'{bo[2]}_{b}'; CO[k] = CO[f'{bo[1]}_{b}']+_nhan(W[f'{bo[1]}_{b}'], b_)
        R[k] = _chuyen(W[f'{bo[1]}_{b}'])@xo; W[k] = xo; dat = np.clip(1-(F[ten][:, 2]-K[k][2])/(.12*L), 0, 1); R[f'{bo[3]}_{b}'] = _truc(0, -G[ten]*DO*dat); noi(f'{bo[3]}_{b}', k)
    if not bon: _tay(g, sd, B, d, duong, n, R, W, CO, yaw, X, cao_nam)
    for i in range(1, 5):      # đuôi vẫy theo nhịp, đoạn sau trễ hơn đoạn trước
        q = B*math.pi-.55*i; R[f'duoi_{i}'] = ma_tran(np.stack([-4+5*np.cos(2*q), 0*B, (9+4*i)*np.sin(q)], 1))
    for b, s_ in (('T', 1), ('P', -1)): q = 2*math.pi*B/d['nhip_nhun']-1.3; R[f'tai_{b}'] = ma_tran(np.stack([9*np.cos(q)*vao, s_*6*np.cos(q)*vao, 0*B], 1)*min(1, d['nhun']/.05))
    return R, X, CO, W, CHAM, TRU


def _tay(g, sd, B, d, duong, n, R, W, CO, yaw, X, cao_nam):
    K = sd['K']; dg = {b: _lien_quat([_dang_tay(t if t != 'nam' else 'om_bong', sd) for t in ds]) for b, ds in (('T', [q[1] for q in g['tay']]), ('P', [q[2] for q in g['tay']]))}; nh = [q[0] for q in g['tay']]; tre = 0. if d.get('cung') else 1.
    for b in 'TP':
        ds = list(zip(nh, dg[b])); vai = duong(ds)[:, :4]; q = duong(ds, .04*tre); ct = duong(ds, .09*tre); M = GUONG if b == 'P' else np.eye(3); s = -1 if b == 'P' else 1
        RV = _tu_quat(vai); kh, xo = q[:, 4].copy(), q[:, 5]
        kh += tre*3*np.cos(2*math.pi*B/d['nhip_nhun']-.8)*(d['nhun'] > 0); RK = _truc(2, -np.clip(kh, 2, 150)*DO)
        nam = duong([(t, (a, c)) for t, a, c in g['nam']], 0, 9)[:, 0 if b == 'T' else 1]
        if (nam > 1e-6).any():      # nắm tay bạn nhảy: bàn tay ở giữa hai người, tính theo sàn chứ không theo ngực
            D = g.get('cach', .9*sd['L']); cy, sy = np.cos(yaw*DO), np.sin(yaw*DO); r = np.stack([np.full(n, s*g['rong_nam']), np.full(n, -D/2+K['hong'][1])], 1); dich = np.stack([X[:, 0]+cy*r[:, 0]-sy*r[:, 1], X[:, 1]+sy*r[:, 0]+cy*r[:, 1], np.full(n, cao_nam)], 1)
            v = CO['nguc']+_nhan(W['nguc'], K['vai_'+b]-K['nguc']); dv = _nhan(_chuyen(W['nguc']), dich-v)*[s, 1, 1]; a, c = (float(np.linalg.norm(K[p]-K[o])) for p, o in (('khuyu_T', 'vai_T'), ('co_tay_T', 'khuyu_T')))
            u, f = _hai_doan(dv, a, c, np.array([.6, .25, -1.])); co = np.clip((u*f).sum(1), -1, .9962); e2 = _dv(u*(u*f).sum(1, keepdims=True)-f); RN = np.stack([u, e2, np.cross(u, e2)], -1); RV = _pha(RV, RN, nam); RK = _pha(RK, _truc(2, -np.arccos(co)), nam); xo = xo*(1-nam)
        R['vai_'+b] = M@RV@M; R['khuyu_'+b] = M@(RK@_truc(0, xo*.55*DO))@M; R['co_tay_'+b] = M@(_truc(0, xo*.45*DO)@_truc(1, ct[:, 6]*DO))@M; W['vai_'+b] = W['nguc']@R['vai_'+b]
        for i, t in enumerate(NGON):
            g_ = ct[:, 7+i]*DO
            for j, k_ in ((1, 1.), (2, .9)): R[f'{t}_{b}_{j}'] = M@(_truc(1, g_*k_) if i else _truc(2, -g_*.5*k_)@_truc(1, g_*.5*k_))@M


# ───────────────────────── cửa vào: làm bài nhảy ─────────────────────────
def _nut_mat(ma, cau, dai, bpm, hat):
    """Nét mặt đi theo điệu: cười, há miệng reo ở câu mạnh, chớp mắt lúc xoay người và rải rác."""
    d = DIEU[ma]; r = np.random.default_rng([int(hat), 11]); cuoi, ham, mat, may, b = [], [(0., 0.)], [(0., 0.)], [], 0.
    for c in cau:
        n = c.get('dai', 8); to = c['luc'] > 1; cuoi += [(b+.5, d['cuoi']*(1. if to else .8)), (b+n*.6, d['cuoi'])]; may += [(b+.5, .25 if to else .05)]
        if to and d['cuoi'] > .5: t = b+n*.75; ham += [(t-.4, 0.), (t, .55), (t+.5, .45), (t+1., 0.)]
        t = b+r.uniform(.5, 2)
        while t < b+n-.4: h = .09*bpm/60; mat += [(t-h, 0.), (t, 1.), (t+h*1.4, 0.)]; t += r.uniform(3, 5.5)*bpm/110
        b += n
    dong = lambda ds: [(round(float(a), 4), round(float(v), 3)) for a, v in sorted(ds) if 0 <= a <= dai]
    return {'cuoi': dong([(0., d['cuoi']*.8), *cuoi, (dai, d['cuoi']*.8)]), 'ham': dong([*ham, (dai, 0.)]), 'nham_mat': dong([*mat, (dai, 0.)]), 'may': dong([(0., .05), *may, (dai, .05)])}


def nhay(ma, so_do=None, so_cau=8, bpm=None, lap=True, guong=False, hat=0, vai=None, cach=None, ban=None, manh=None, cau=None, co_mat=True):
    """Một bài nhảy theo hợp đồng động tác.
    ma: khóa trong DIEU. so_do: kết quả so_do_tu(khop), hoặc luôn dict khop. so_cau: mấy câu 8 nhịp. hat: đổi số thì đổi cách xếp câu. guong: đổi trái phải.
    vai: 'dan' | 'theo' cho điệu nhảy đôi; cach: khoảng cách hai người (mét); ban: số đo người kia, để hai bàn tay gặp nhau. manh: [True | False | None] từng câu có rơi vào cao trào không.
    cau: tự chỉ định thứ tự [(số câu, 0 | 1 gương)]."""
    if ma not in DIEU: raise ValueError(f'không có điệu nhảy {ma!r}, chọn một trong: {", ".join(DIEU)}')
    sd = so_do if isinstance(so_do, dict) and 'K' in so_do else so_do_tu(so_do)
    if sd['loai'] == 'bon_chan' and ma != 'bon_chan': goc_ma, ma = ma, 'bon_chan'      # thú bốn chân có vũ đạo riêng, giữ tốc độ của điệu được gọi
    elif sd['loai'] == 'hai_chan' and ma == 'bon_chan': goc_ma, ma = ma, 'nhay_vui'
    else: goc_ma = ma
    d = DIEU[ma]; bpm = float(bpm or DIEU[goc_ma]['bpm'][1]); so_cau = int(so_cau); thu_tu = list(cau) if cau else _xep(ma, max(1, min(400, so_cau)), hat, manh)
    if lap and not cau and len(thu_tu) > 2 and thu_tu[0] == thu_tu[-1] and (manh is None): thu_tu[-1] = (thu_tu[-1][0], 1-thu_tu[-1][1])
    ds = [_guong_cau(d['cau'][a]) if g != bool(guong) else d['cau'][a] for a, g in ((a, bool(g)) for a, g in thu_tu)]
    if d.get('doi_ban') and vai == 'theo': ds = [_guong_cau(c, True) for c in ds]
    if d.get('doi_ban') and not vai: ds = [{**c, 'nam': ''} for c in ds]      # nhảy một mình thì tay ôm khung như đang có bạn nhảy
    g = _gop(ds, lap); nguc = lambda s: .62*s['K']['vai_T'][2]+.38*s['K']['hong'][2]; bn = ban if isinstance(ban, dict) and 'K' in ban else so_do_tu(ban) if ban else sd; g['cach'] = cach or .74*(sd['tay']+bn['tay'])
    if d.get('doi_ban'): g['buoc'] = .5*(sd['L']+bn['L']); g['dau'] = -1 if vai == 'theo' else 1; g['rong_nam'] = .5*sum(max(abs(q['K']['vai_T'][0]), .16*q['L']) for q in (sd, bn))      # hai người bước dài bằng nhau thì tay mới không rời nhau
    khung = 24*60/bpm; dk = {**d, 'doi': max(d['doi'], (4.5 if d.get('cung') else 7)/khung), 'nhun': d['nhun']*min(1., (118/max(bpm, 40))**.8) if bpm > 118 else d['nhun']}
    N = int(round(g['dai']*O_NHIP)); B = np.arange(N+1)/O_NHIP; R, X, CO, W, CHAM, TRU = _tinh(g, sd, B, dk, lap, .5*(nguc(sd)+nguc(bn)))
    khop = [k for k in R if sd['co'] is None and (k in sd['K']) or sd['co'] is not None and k in sd['co']]; goc = {k: np.round(goc_xyz(R[k]), 3) for k in khop}; hd = np.round((X-sd['K']['hong'])/sd['L'], 5)
    moc = [(float(b), {k: tuple(goc[k][i].tolist()) for k in khop}, tuple(hd[i].tolist())) for i, b in enumerate(B)]
    return dict(ten=d['ten'], ma=ma, bpm=bpm, lap=bool(lap), dai=float(g['dai']), moc=moc, cham=[(k, round(float(a), 4), round(float(b), 4)) for k, a, b in sorted(CHAM, key=lambda q: q[1])], nut=_nut_mat(ma, ds, g['dai'], bpm, hat) if co_mat else {}, phach=d['phach'],
                cau=[tuple(map(int, q)) for q in thu_tu], cach=round(float(g['cach']), 4) if d.get('doi_ban') else None, L=sd['L'], hong=tuple(sd['K']['hong'].tolist()), _tinh=dict(g=g, sd=sd, d=dk, cao=.5*(nguc(sd)+nguc(bn)), q=None))


def goi_gon(dt):
    """Bản chỉ gồm dữ liệu của hợp đồng, ghi được ra JSON."""
    return {k: v for k, v in dt.items() if not k.startswith('_')}


def lay(dt, nhip):
    """Dáng ở nhịp bất kỳ, nối bằng quaternion giữa hai mốc: {'xoay': {khớp: 3x3}, 'goc': {khớp: độ}, 'hong': mét, 'nut': {...}}. Bài lặp thì nhịp vượt quá sẽ quay vòng."""
    dai = dt['dai']; b = float(nhip) % dai if dt['lap'] else min(dai, max(0., float(nhip))); q = dt.get('_tinh', {}).get('q')
    if q is None:
        ks = list(dt['moc'][0][1]); q = dict(ks=ks, b=np.array([m[0] for m in dt['moc']]), Q={k: _quat(ma_tran([m[1][k] for m in dt['moc']])) for k in ks}, h=np.array([m[2] for m in dt['moc']])); dt.setdefault('_tinh', {})['q'] = q
    i = min(len(q['b'])-2, max(0, int(np.searchsorted(q['b'], b, 'right'))-1)); u = (b-q['b'][i])/(q['b'][i+1]-q['b'][i]); X = {}
    for k in q['ks']: a, c = q['Q'][k][i], q['Q'][k][i+1]; X[k] = _tu_quat(a+(c*(1 if a@c >= 0 else -1)-a)*u)
    h = (q['h'][i]*(1-u)+q['h'][i+1]*u)*dt['L']+dt['hong']; return {'xoay': X, 'hong': h, 'nut': {k: float(np.interp(b, *zip(*v))) for k, v in dt['nut'].items()}}


def vi_tri_khop(so_do, dang):
    """Chỗ của mọi khớp trong không gian theo dáng lay() trả về, để soi và để thử."""
    K = so_do['K']; P, W = {'hong': np.array(dang['hong'])}, {'hong': dang['xoay'].get('hong', np.eye(3))}
    for k in sorted(K, key=_sau):
        if k in CHA: c = CHA[k]; P[k] = P[c]+W[c]@(K[k]-K[c]); W[k] = W[c]@dang['xoay'].get(k, np.eye(3))
    return P, W


# ───────────────────────── đổi sang kênh tư thế của xuong.py, dong_tac.DongTac ─────────────────────────
def so_do_xuong(X):
    """Số đo từ bộ xương xuong.Xuong (đọc X.D, X.C, X.chi, X.vai_tro). Tay được duỗi ngang thành chữ T vì bài nhảy tính từ dáng đó."""
    v, D, C = X.vai_tro, X.D, X.C; bon = X.kieu == 'bon_chan'; ds = [v['hong'], *v['lung'], v['nguc']]; co = v['co']; kh = {'hong': D[ds[0]], 'lung': D[ds[len(ds)//2]], 'nguc': D[ds[-1]], 'co': D[co[0]] if co else D[v['dau']], 'dau': D[v['dau']]}
    for c in X.chi.values():
        b = c.ten[-1]; sau = c.loai == 'chan' and c.goc == v['hong']
        if sau or c.loai == 'chan' or bon: ten = ('hang', 'goi', 'co_chan', 'mui_chan') if sau else ('vai', 'khuyu', 'co_tay', 'ban_tay'); m = getattr(c, 'mui_diem', None); kh |= {f'{t}_{b}': q for t, q in zip(ten, (D[c.tren], D[c.duoi], D[c.ban], np.array(m, float) if m is not None else C[c.ban]))}
        else: h = np.array([c.ben, 0., 0.]); a = D[c.tren]; kh |= {f'vai_{b}': a, f'khuyu_{b}': a+h*c.d1, f'co_tay_{b}': a+h*c.dai, f'ban_tay_{b}': a+h*(c.dai+.15*c.ban_dai)}
    sd = so_do_tu(kh, 'bon_chan' if bon else 'hai_chan'); sd['co'] = None; return sd


class KenhNhay:
    """Bài nhảy dưới dạng một DongTac: có duong, mocs, lay(kênh, nhịp) như dong_tac.DongTac, nên đặt thẳng vào dong_tac.Lop. Bàn chân đã tính sẵn chỗ đặt, truot = False.
        X = nv.X; dt = nhay_theo_nhac('hip_hop', 'nhac.mp3', so_do_xuong(X)); lop = Lop(kenh(dt), t0, t1, bpm=dt['bpm'], pha=lambda t: nhip_tai(dt, t-t0))"""
    kieu, truot, can, mem, mocs, nhom = 'muot', False, False, 0., {}, 'nhay'; mat = ()
    def __init__(s, ten, bpm, lap, nhip, b, K): s.ten, s.ta, s.bpm, s.lap, s.nhip, s.b, s.duong, s.kieu_moc = ten, ten, float(bpm), lap, float(nhip), b, K, []
    def lay(s, k, x, thay=None):
        x = np.asarray(x, float); x = np.mod(x, s.nhip) if s.lap else np.clip(x, 0, s.nhip); V = s.duong[k]; return np.stack([np.interp(x, s.b, V[:, i]) for i in range(V.shape[1])], 1)


def kenh(dt):
    """Kết quả nhay() -> KenhNhay. Các kênh ghi đúng nghĩa ở đầu xuong.py."""
    q = dt['_tinh']; sd, K = q['sd'], q['sd']['K']; L = sd['L']; bon = sd['loai'] == 'bon_chan'; b = np.array([m[0] for m in dt['moc']]); n = len(b); R, X, CO, W, _, _ = _tinh(q['g'], sd, b, q['d'], dt['lap'], q['cao']); G = lambda M: goc_xyz(M)
    T = {'hong': (X-K['hong'])/L*[1, -1, 1], 'hong_x': G(R['hong']), 'lung': G(R['lung']@R['nguc']), 'dau': G(R['co']@R['dau']), 'giu_dau': np.zeros((n, 1))}
    for bo in sd['chan']:
        for ben, s in (('T', 1), ('P', -1)):
            sau = bo[0] == 'hang'; c, mu = K[f'{bo[2]}_{ben}'], K[f'{bo[3]}_{ben}']; xo = W[f'{bo[2]}_{ben}']; g = G(xo); quay = _truc(2, g[:, 2]*DO); m = mu-c; P = CO[f'{bo[2]}_{ben}']-_nhan(quay, m)+_nhan(xo, m); d = (P-c)/L
            T[('chan_' if sau else 'truoc_')+ben] = np.stack([s*d[:, 0], -d[:, 1], d[:, 2]], 1); T[('ban_' if sau else 'ban_truoc_')+ben] = np.stack([g[:, 0], s*g[:, 2]], 1)
    if bon: T['duoi'] = np.stack([0*b, np.sin(b*math.pi)], 1); T['tai'] = np.stack([.12+.12*np.cos(2*math.pi*b-1.3)]*2, 1)
    else:
        for ben, s in (('T', 1), ('P', -1)):
            N = W['nguc']; Ni = _chuyen(N); H = np.array([s, -1., 1.]); v = W['vai_'+ben]; o = K['khuyu_'+ben]-K['vai_'+ben]; e = K['co_tay_'+ben]-K['khuyu_'+ben]; Wk = v@R['khuyu_'+ben]; a = _nhan(v, o); w = a+_nhan(Wk, e); T['tay_'+ben] = _nhan(Ni, w)*H/(np.linalg.norm(o)+np.linalg.norm(e))/.995
            u = _dv(w); vg = lambda q: _dv(q-u*(q*u).sum(1, keepdims=True)); chinh = vg(_nhan(N, np.array([s*.42, .62, -.62]))); that = vg(a); T['khuyu_'+ben] = np.unwrap(-s*np.arctan2((np.cross(chinh, that)*u).sum(1), (chinh*that).sum(1)))[:, None]/DO; T['khuyu_'+ben] -= 360*np.round(np.median(T['khuyu_'+ben])/360)
            Wb = Wk@R['co_tay_'+ben]; T['long_'+ben] = _nhan(Ni, _nhan(Wb, np.array([0, 0, -1.])))*H; T['gap_'+ben] = np.stack([s*G(R['co_tay_'+ben])[:, 1], 0*b], 1)
            g = np.stack([np.degrees(np.arccos(np.clip((np.trace(R[f'{t}_{ben}_1'], axis1=1, axis2=2)-1)/2, -1, 1))) for t in NGON], 1)/80; xoe = np.clip(1-g[:, 1:].max(1)*4, 0, 1)*.35; T['ngon_'+ben] = np.stack([g[:, 0]*1.3, g[:, 1], g[:, 2], (g[:, 2]+g[:, 3])/2, g[:, 3], xoe], 1)
    return KenhNhay(dt['ten'], dt['bpm'], dt['lap'], dt['dai'], b, T)


# ───────────────────────── nghe nhạc: nhịp, phách đầu, cao trào ─────────────────────────
HZ_NGHE = 22050


def _doc_nhac(tep):
    """Tệp nhạc hoặc (mảng, hz) -> (mono 22050 Hz)."""
    from fractions import Fraction
    from scipy.signal import resample_poly
    if isinstance(tep, (str, os.PathLike)):
        try:
            import am_thanh; a, hz = am_thanh.doc_wav(tep)
        except (ImportError, ValueError):
            import phim
            r = subprocess.run([phim.tim_ffmpeg(), '-v', 'error', '-i', os.path.abspath(tep), '-vn', '-ac', '1', '-ar', str(HZ_NGHE), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL, **phim._an()); a, hz = np.frombuffer(r.stdout[:len(r.stdout)//4*4], '<f4'), HZ_NGHE
            if r.returncode or not len(a): raise ValueError(f'không đọc được tệp nhạc {os.path.basename(str(tep))}')
    else: a, hz = tep
    a = np.nan_to_num(np.asarray(a, float)); a = a.mean(1) if a.ndim > 1 else a
    if hz != HZ_NGHE: f = Fraction(HZ_NGHE, int(hz)); a = resample_poly(a, f.numerator, f.denominator)
    return a


def _pho(x, n=1024, b=256):
    x = np.pad(x, (n//2, n)); k = np.lib.stride_tricks.sliding_window_view(x, n)[::b]; return np.concatenate([np.abs(np.fft.rfft(k[i:i+2048]*np.hanning(n), axis=1)) for i in range(0, len(k), 2048)]).astype('f4')


def bat_nhip(tep, bpm_tu=60, bpm_toi=190):
    """Bắt nhịp của một bài nhạc.
    Trả về: bpm; nhip [giây của từng nhịp]; nhip_dau (giây của phách 1 đầu tiên) và i_dau (nó là nhịp thứ mấy); phach (3 hoặc 4); cao_trao [(từ giây, tới giây)]; nang [độ mạnh 0..1 của từng nhịp]; tin (0..1, dưới .25 là không chắc có nhịp); dai (giây)."""
    x = _doc_nhac(tep); dai = len(x)/HZ_NGHE; trong = dict(bpm=0., nhip=[], nhip_dau=0., i_dau=0, phach=4, cao_trao=[], nang=[], tin=0., dai=dai)
    if dai < 2 or np.abs(x).max() < 1e-4: return trong
    x = x/np.abs(x).max(); b = 256; fk = HZ_NGHE/b; S = _pho(x); f = np.fft.rfftfreq(1024, 1/HZ_NGHE); bien = np.geomspace(40, 10000, 25); bang = np.stack([S[:, (f >= l) & (f < max(h, l+22))].sum(1) for l, h in zip(bien[:-1], bien[1:])], 1); lg = np.log1p(1000*bang/S.sum(1).max())
    tang = np.maximum(0, lg[2:]-lg[:-2]); tang = np.pad(tang, ((1, 1), (0, 0))); on = tang.mean(1); on = on-uniform_filter1d(on, int(fk*1.5)); on = np.maximum(on, 0); on = gaussian_filter1d(on, 1.); on /= on.std()+1e-9; tram = tang[:, :6].mean(1); n = len(on)
    # nhịp chung: tự tương quan có cộng bội số, ưu tiên quãng 80 tới 160
    m = min(n, int(fk*180)); q = np.fft.rfft(on[:m]-on[:m].mean(), 2*m); ac = np.fft.irfft(np.abs(q)**2)[:m]; ac /= ac[0]+1e-9; ac *= m/np.maximum(m-np.arange(m), m*.25)
    ung = np.arange(bpm_tu, bpm_toi+.01, .25); lag = 60*fk/ung; lay_ = lambda l: np.interp(l, np.arange(m), ac, right=0); gop = lay_(lag)+.7*lay_(2*lag)+.45*lay_(4*lag)+.25*lay_(3*lag); uu = np.exp(-.5*(np.log2(ung/116)/.68)**2); diem = gop*uu; bp = float(ung[int(diem.argmax())])
    # chỉnh kỹ bằng lược thưa trên cả bài
    def luoc(T, ph): t = np.arange(ph, n-1, T); return np.interp(t, np.arange(n), on).mean()
    def do_kheo(bs): return max((max(luoc(60*fk/v, p) for p in np.linspace(0, 60*fk/v, 24, endpoint=False)), v) for v in bs)
    ngan = min(1.5, 40/max(dai, 10)); bp = do_kheo(np.linspace(bp-ngan, bp+ngan, 41))[1] if dai < 400 else bp
    # quy hoạch động: nhịp thật có thể nhanh chậm nhẹ
    T = 60*fk/bp; d = on.copy(); ve = np.full(n, -1); lo, hi = int(round(T*.72)), int(round(T*1.32)); r = np.arange(lo, hi+1); phat = -60*np.log(r/T)**2
    for i in range(lo, n):
        j = i-r; ok = j >= 0; v = d[j[ok]]+phat[ok]; k = int(v.argmax())
        if v[k] > 0: d[i] += v[k]; ve[i] = i-r[k]
    i = int(n-T+d[int(n-T):].argmax()) if n > T else int(d.argmax()); nh = []
    while i >= 0: nh.append(i); i = int(ve[i])
    nh = np.array(nh[::-1], float)
    # tinh chỉnh tới dưới một khung, rồi nắn về đường thẳng nếu bài giữ nhịp đều
    tinh = []
    for i in nh.astype(int):
        a, c, e = on[max(0, i-1)], on[i], on[min(n-1, i+1)]; q = a-2*c+e; tinh.append(i+(np.clip(.5*(a-e)/q, -.5, .5) if q < -1e-9 else 0))
    nh = np.array(tinh); co = np.interp(nh, np.arange(n), on) > .4; deu = False
    if co.sum() > 6:
        k = np.arange(len(nh)); w = co.astype(float)
        for _ in range(6): A = np.polyfit(k, nh, 1, w=w+1e-3); e = np.abs(nh-np.polyval(A, k)); w = co*np.exp(-(e/(fk*.035))**2)
        if (e[co] < fk*.045).mean() > .72: nh = np.polyval(A, k); deu = True; bp = 60*fk/A[0]
    if len(nh) < 3: return trong
    T = np.diff(nh).mean(); them = np.arange(nh[0]-T, -.12*T, -T)[::-1] if nh[0] > T*.88 else []; nh = np.concatenate([them, nh]); sau = np.arange(nh[-1]+T, n-1, T); nh = np.concatenate([nh, sau]); nh = nh[(nh >= -.12*T) & (nh < min(n-2, len(x)/b-1))]
    # phách mạnh: tiếng trầm và chỗ đổi hòa âm rơi vào đâu trong ô ba hoặc bốn
    lay2 = lambda y, t: maximum_filter1d(y, 5)[np.clip(np.round(t).astype(int), 0, n-1)]; nc = np.round(69+12*np.log2(np.maximum(f, 1)/440)).astype(int) % 12; dung = (f > 80) & (f < 2000); hs = np.stack([S[:, dung & (nc == i)].sum(1) for i in range(12)], 1)
    ch = np.stack([hs[int(max(0, a)):max(int(max(0, a))+1, int(c))].mean(0) for a, c in zip(nh, [*nh[1:], nh[-1]+T])]); ch = ch/(np.linalg.norm(ch, axis=1, keepdims=True)+1e-9); ch0 = ch.copy(); doi_hoa = np.concatenate([[0.], 1-(ch0[1:]*ch0[:-1]).sum(1)]); z = lambda v: (v-v.mean())/(v.std()+1e-6); bas = np.stack([bang[int(max(0, a)):int(max(0, a))+max(2, int(T*.5)), :7].mean(0).sum() for a in nh])
    dau = z(lay2(tram, nh))*.7+z(doi_hoa)*1.0+z(bas)*.7+z(lay2(on, nh))*.4; N = len(nh); kq = []
    for P in (3, 4):
        tb = np.array([dau[p::P].mean() for p in range(P)]); lech = tb-tb.mean(); p = int(tb.argmax()); tq = lambda k: float(np.mean(z(dau)[k:]*z(dau)[:-k])) if N > k+4 else 0.; kq.append((tq(P)+.5*tq(2*P)+.25*lech[p]*math.sqrt(P/4), P, p))
    P, p = max(kq)[1:]
    # độ mạnh và cao trào: theo từng câu hai ô
    e = np.sqrt(np.array([np.mean(x[int(max(0, a)*b):int(max(0, a)*b)+max(64, int(T*b))]**2) if int(max(0, a)*b) < len(x) else 0 for a in nh])); day = np.array([on[int(max(0, a)):int(max(0, a)+T)+1].mean() for a in nh]); sang = np.array([bang[int(max(0, a)):int(max(0, a)+T)+1, 14:].mean() for a in nh])
    chuan = lambda v: v/(np.percentile(v, 95)+1e-9); nang = np.clip(.55*chuan(e)+.2*chuan(day)+.25*chuan(np.sqrt(sang)), 0, 1.2); nang = np.clip(nang/(nang.max()+1e-9), 0, 1); o = 2*P if P == 4 else 4*P; cau = [(i, min(N, i+o)) for i in range(p, N, o)]; ct = []
    if len(cau) > 2:
        c = np.array([nang[a:e_].mean() for a, e_ in cau]); nguong = np.median(c)+.35*(c.max()-np.median(c)); cao = (c >= nguong) & (c > np.median(c)*1.06)
        for (a, e_), t in zip(cau, cao):
            if t and e_-a >= o//2:
                u, v = nh[a]/fk, min(dai, (nh[e_-1]+T)/fk)
                if ct and u-ct[-1][1] < .05: ct[-1] = (ct[-1][0], v)
                else: ct.append((u, v))
    trung = np.interp(nh, np.arange(n), maximum_filter1d(on, 5)).mean(); nen = maximum_filter1d(on, 5).mean(); tin = float(np.clip((trung/(nen+1e-9)-1)/1.4, 0, 1)*np.clip(max(lay_(np.array([T, 2*T, 4*T])))*2.2, .1, 1))
    return dict(bpm=round(bp, 3), nhip=[round(float(t/fk), 4) for t in np.maximum(nh, 0)], nhip_dau=round(float(max(0, nh[p])/fk), 4), i_dau=p, phach=P, cao_trao=[(round(float(a), 3), round(float(v), 3)) for a, v in ct], nang=[round(float(v), 3) for v in nang], tin=round(tin, 3), dai=round(dai, 3), deu=deu)


def nhip_tai(dt, giay):
    """Giây trong bài nhạc -> nhịp của bài nhảy (nhận cả mảng). Trước nhịp đầu thì trả 0, tức là đứng đúng dáng mở đầu."""
    g = dt.get('nhip_giay')
    if g: t = np.asarray(giay, float); g = np.asarray(g); b = np.interp(t, g, np.arange(len(g))); b = np.where(t > g[-1], len(g)-1+(t-g[-1])/max(g[-1]-g[-2], 1e-3), b); return b if b.ndim else float(b)
    return np.maximum(0, (np.asarray(giay, float)-dt.get('bat_dau', 0.))*dt['bpm']/60)


def nhay_theo_nhac(ma, nhac, so_do=None, **k):
    """Bài nhảy vừa khít một bài nhạc. nhac: tệp, hoặc kết quả bat_nhip(). Câu nhảy bắt đầu đúng phách một; chỗ cao trào dùng câu mạnh.
    Nhạc nhanh quá hay chậm quá so với điệu thì nhảy nửa nhịp hoặc gấp đôi nhịp. Thêm vào kết quả: bat_dau (giây), nhip_giay [giây của từng nhịp nhảy]."""
    nh = nhac if isinstance(nhac, dict) else bat_nhip(nhac)
    if ma not in DIEU: raise ValueError(f'không có điệu nhảy {ma!r}, chọn một trong: {", ".join(DIEU)}')
    d = DIEU[ma]; lo, giua, hi = d['bpm']; g = list(nh['nhip'][nh['i_dau']:]); bp = nh['bpm']
    if len(g) < 4 or nh['tin'] < .08: bp = float(giua); g = [i*60/bp for i in range(int(max(4, nh['dai'])*bp/60)+1)]      # nhạc không có nhịp rõ: nhảy theo tốc độ của điệu
    he = min((1, 2, .5), key=lambda h: abs(math.log2(bp*h/giua))+(.35 if h != 1 else 0))
    if he == .5: g = g[::2]
    elif he == 2: g = [v for a, c in zip(g, g[1:]) for v in (a, (a+c)/2)]+g[-1:]
    lc = d['cau'][0].get('dai', 8); so_cau = max(1, math.ceil((len(g)-1)/lc)); T = (g[-1]-g[0])/max(1, len(g)-1); day = g+[g[-1]+T*(i+1) for i in range(so_cau*lc+1-len(g))]; trong = lambda t: any(a-.05 <= t < b-.05 for a, b in nh['cao_trao'])
    manh = [trong(.5*(day[i*lc]+day[min(len(day)-1, (i+1)*lc)])) for i in range(so_cau)] if nh['cao_trao'] else None
    k = {'lap': False, 'manh': manh, **k}; dt = nhay(ma, so_do, so_cau=so_cau, bpm=bp*he, **k); dt['bat_dau'] = float(g[0]); dt['nhip_giay'] = [round(float(v), 4) for v in day]; dt['tin_nhip'] = nh['tin']; return dt


# ───────────────────────── nhiều người ─────────────────────────
KIEU_DOI_HINH = ('hang_ngang', 'hai_hang', 'chu_v', 'vong_tron', 'so_le', 'cap_doi')


def doi_hinh(n, kieu='chu_v', cach=1.7):
    """Chỗ đứng [(x, y, hướng độ)] của n người, người dẫn đứng đầu danh sách. Khán giả ở phía -Y. cach: mét giữa hai người."""
    n = int(n)
    if kieu not in KIEU_DOI_HINH: raise ValueError(f'đội hình phải là một trong: {", ".join(KIEU_DOI_HINH)}')
    ra_giua = lambda i: ((i+1)//2)*(1 if i % 2 else -1)
    if kieu == 'hang_ngang': return [((ra_giua(i)+(.5 if n % 2 == 0 else 0))*cach*(-1 if n % 2 == 0 else 1), 0., 0.) for i in range(n)]
    if kieu == 'chu_v': return [(ra_giua(i)*cach*.95, abs(ra_giua(i))*cach*.6, 0.) for i in range(n)]
    if kieu == 'hai_hang': t = (n+1)//2; return [((i-(t-1)/2)*cach, 0., 0.) for i in range(t)]+[((i-(n-t-1)/2)*cach, cach*1.15, 0.) for i in range(n-t)]
    if kieu == 'so_le':
        ra, h = [], 0
        while len(ra) < n: m = min(n-len(ra), h+1 if h < 3 else 3+h % 2); ra += [((i-(m-1)/2)*cach*1.1, h*cach, 0.) for i in range(m)]; h += 1
        return ra
    if kieu == 'vong_tron': r = max(cach*.9, cach*n/(2*math.pi)); return [(r*math.sin(a), -r*math.cos(a), math.degrees(a)) for a in (2*math.pi*i/n for i in range(n))]      # đứng vòng tròn, mặt nhìn ra ngoài
    c = (n+1)//2; return [q for i in range(c) for q in ((ra_giua(i)*cach*1.5, 0., 0.), (ra_giua(i)*cach*1.5, 0., 180.))][:n]


def nhom(ma, n=5, kieu=None, lech=0., so_do=None, nhac=None, cach=1.7, guong_xen=False, **k):
    """Cả đội cùng nhảy. lech: người sau vào trễ hơn người trước mấy nhịp (0 là đồng bộ; 0.5, 1, 2 thành làn sóng). guong_xen: người đứng bên trái và bên phải đối xứng nhau.
    so_do: một số đo dùng chung, hoặc danh sách cho từng người. Trả về [{'dt', 'vi_tri': (x, y, 0), 'huong': độ, 'lech': nhịp}]; nhịp của người thứ i = nhip_tai(dt, giây) - lech (dưới 0 thì lấy 0)."""
    d = DIEU.get(ma); doi = bool(d and d.get('doi_ban')); kieu = kieu or ('cap_doi' if doi else 'chu_v'); cho = doi_hinh(n, kieu, cach); sd = [q if isinstance(q, dict) and 'K' in q else so_do_tu(q) for q in (so_do if isinstance(so_do, (list, tuple)) else [so_do]*n)]
    if len(sd) != n: raise ValueError(f'có {n} người nhưng {len(sd)} số đo')
    if nhac is not None and not isinstance(nhac, dict): nhac = bat_nhip(nhac)
    lam = lambda s, **q: nhay_theo_nhac(ma, nhac, s, **q) if nhac else nhay(ma, s, **q); ra, nho = [], {}
    for i, (x, y, h) in enumerate(cho):
        q = dict(k); cap = kieu == 'cap_doi' and doi; khoa = (id(so_do) if not isinstance(so_do, (list, tuple)) else i, i % 2 if cap else guong_xen and x > .01)
        if cap: j = i ^ 1; q |= dict(vai='dan' if i % 2 == 0 else 'theo', ban=sd[j] if j < n else sd[i])
        elif guong_xen and x > .01: q['guong'] = not q.get('guong', False)
        dt = nho[khoa] if khoa in nho else nho.setdefault(khoa, lam(sd[i], **q)); tre = lech*(i//2 if cap else i)
        if cap: c = q.get('cach') or dt['cach']; y = y+(c/2 if i % 2 == 0 else -c/2)      # đứng đối mặt, tâm giữa hai người ở chỗ của cặp
        ra.append(dict(dt=dt, vi_tri=(round(float(x), 4), round(float(y), 4), 0.), huong=float(h), lech=float(tre)))
    return ra


def main(d):
    import json
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    if len(d) == 2 and d[0] == 'nhip': print(json.dumps(bat_nhip(d[1]), ensure_ascii=False)); return 0
    if len(d) == 2 and d[0] in DIEU: open(d[1], 'w', encoding='utf-8').write(json.dumps(goi_gon(nhay(d[0])), ensure_ascii=False)); return 0
    print('Dùng: python nhay_mua.py nhip <tệp nhạc>   hoặc   python nhay_mua.py <điệu> <ra.json>\nĐiệu: '+', '.join(f'{k} ({v["ten"]})' for k, v in DIEU.items()), file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
