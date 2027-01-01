"""Động tác dạng dữ liệu: đặt tư thế theo nhịp cho người, bốn chân, chim, cá, côn trùng. Chỉ cần numpy.

KHÔNG có danh sách đóng: động tác nào cũng tự đặt được bằng lam(). Thư viện (lay) chỉ là mẫu viết bằng đúng cách này.

  import dong_tac as dt
  so_do = dt.do_tu_da(nv['khop'], nv['da'], nv['cung'])  # số đo từ kết quả dung(), biết cả đầu to, bụng to; bỏ trống thì dùng thân mẫu
  a = dt.lay('đi vui', so_do=so_do)                    # lấy trong thư viện; dt.TEN là các tên có sẵn
  b = dt.lam('quạt nồi cơm', bpm=100, lap=True, dai=2, so_do=so_do, nhip=[
      (0, dict(dang='ngồi xổm', tay_P='trước thấp, cầm, lòng vào', tay_T='gối', dau='cúi 15')),
      (1, dict(tay_P='trước thấp, vào 0.35, cầm', than='xoay trái 8', kieu='bật'))])
  print(dt.bao_loi(b, so_do))                          # soi lỗi, từng câu có nhịp và khớp
  dt.xem(b, 'b.png', so_do)                            # dải khung liền nhau bằng người que

lam(ten, nhip, bpm=100, lap=False, dai=số nhịp, than='người', ...): than là LOÀI: người, bốn chân, chim, cá, côn trùng (khác với than
trong một nhịp là lưng ngực); có so_do thì khỏi ghi. tho=False: không thở; sua=False: không tự sửa.
Vừa làm vừa đi tới thì lap=True, di=(ngang, trước) bề dài chân mỗi vòng. Thân tự tiến đều. Ví dụ quét nhà, hai bước một vòng:
  dt.lam('quét nhà', lap=True, dai=4, di=(0, .7), nhip=[
      (0, dict(than='cúi 22, quay trái 12', tay='trước thấp, vào 0.1, nắm', chan_T='bước trước', chan_P='bước sau', dau='cúi 10')),
      (2, dict(than='cúi 22, quay phải 12', tay='trước thấp, vào 0.1, nắm', chan_P='bước trước', chan_T='bước sau'))])

MỘT NHỊP = (số nhịp, dict(...)). Chỉ ghi thứ thay đổi ở nhịp đó; phần không ghi tự nối êm giữa hai nhịp có ghi.
Trái (_T), phải (_P) là của nhân vật. Tên gõ có dấu hay không dấu đều được. Gõ sai tên thì báo và gợi ý.

  dang   cả người một lúc: đứng, tấn, ngồi ghế, ngồi bệt, ngồi xổm, quỳ, quỳ một chân, bò, nằm ngửa, nằm sấp, co người.
         Ghi thêm phần khác để đè lên: dict(dang='đứng', tay_P='giơ cao').
         Bốn chân: đứng, ngồi, nằm, núp, chồm. Chim: đứng, bay. Trồng chuối: từ dang='ngồi xổm', tay='đất, trước 0.22' sang
         xoay=(180,0,0), cho=(0, 0.4), tay='đất, sau 0.18', chan='duỗi' (tay vẫn ở đúng chỗ cũ).
  cho    (ngang, trước) chỗ đứng, bề dài chân. Nhảy, bước sang chỗ mới thì đổi cho; bàn chân tự nhấc sang.
  huong  độ quay mặt cả người (+ là sang trái); bàn chân tự bước theo.
  hong   (trái, trước, cao) lệch so với đứng, bề dài chân. Hoặc chữ: 'thấp 0.3, trước 0.1'. Bay lên: 'cao 0.5'. Đang quỳ, bò thì tính từ độ cao quỳ.
  xoay   hông quay (cúi, nghiêng trái, quay trái) độ. Lộn trước 360: xoay=(360,0,0). Chữ: 'ngửa 20, quay phải 30'.
  than   lưng ngực (cúi, nghiêng trái, quay trái) độ, tính từ hông.   dau  cổ và đầu, tính từ ngực.
  tay_T, tay_P, tay (cả hai, tự soi gương): nhiều từ cách nhau dấu phẩy
         dáng: buông, giơ cao, dang ngang, dang chéo lên, dang chéo xuống, ra trước, trước thấp, trước cao, ra sau,
               thủ, co ngực, chống đẩy, bế, bó gối
         đặt vào chỗ trên người: miệng, mắt, trán, má, tai, đỉnh đầu, sau đầu, gáy, cằm, ngực, nách, bụng, hông, lưng, đùi, gối, khoanh, khuỷu kia; hoặc đất
         chỉnh: '70%' (từ buông tới dáng), 'lên 0.1' 'xuống' 'ra' 'vào' 'trước' 'sau' + số (bề dài tay)
         bàn tay: nắm, xoè, chỉ, cầm, thả lỏng, ngón cái, hai ngón, ok, chữ v, tim ngón tay, gọi điện, nửa tim, một ngón, ba ngón, bốn ngón, năm ngón, nắm đấm
         ngón tay lên/xuống/trước/sau/vào/ra: bàn tay chĩa về đâu. Chỗ giơ tay cạnh mặt: khoe. Ví dụ tay_P='khoe, ok' ; 'khoe, lên 0.2, chữ v'.   lòng: lòng lên/xuống/trước/sau/vào/ra
         khuỷu: khuỷu ngang/lên/xuống/sau.   Hoặc số: (ra ngoài, trước, cao) tính từ vai, bề dài tay, duỗi thẳng = 1.
  chan_T, chan_P, chan: đứng, rộng, khép, bước trước, bước sau, chéo trước, chéo sau, nhón, gót, bò gối  (bàn chân ở trên đất, dưới chỗ đứng)
         co gối, co cao, đá trước, đá cao, đá ngang, đá sau, duỗi, duỗi trước, ngồi, chạy sau  (tính từ khớp háng)
         chỉnh: 'ra 0.1' 'trước 0.3' 'lên 0.1'..., 'gót 30' (nhấc gót), 'mũi 20' (nhấc mũi), 'xoay 15' (mũi chân ra ngoài),
         'gối ra', 'gối trước'.  Hoặc số: (ra ngoài, trước, cao) bề dài chân trên mặt đất.
         Khi có di: viết bằng CHỮ thì tính từ chỗ thân đang tới; viết bằng SỐ thì là chỗ cố định trên đất kể từ đầu vòng.
         Bốn chân: tay_ là chân trước, chan_ là chân sau, viết như chan_.
  canh, canh_T, canh_P (nâng, gập, xoắn) độ    duoi (lên, sang trái, cuộn)    tai độ cụp    vay độ khép
  khop   {tên khớp: (x, y, z)} cộng thêm góc cho khớp bất kỳ.    mat {nút mặt: giá trị}: may cuoi ham tron nham_mat ...
  ap     1: thân tự nằm sát đất (nằm, lăn, lộn).    sk 'thả' ghi sự kiện để thả vật, phát tiếng.    truot True: cho lướt chân.
  kieu   cách ĐI TỚI nhịp này: êm (mặc định), đều, bật (vọt nhanh rồi hãm), dồn (chậm rồi lao), giữ (đứng yên rồi mới sang),
         lên / rơi (bay lên, rơi xuống đúng trọng lực); cộng thêm 'đà' (lấy đà ngược trước), 'nảy' (quá đà rồi về).
         Ví dụ kieu='đà bật nảy', hoặc riêng từng phần kieu={'tay_P': 'bật nảy'}.

Có sẵn: đường cong của tay, hông thân đi trước tay chân một chút, cổ tay và đuôi trễ theo, thở nhẹ khi đứng yên (tho=False để tắt).
Cử chỉ gọi thẳng bằng lay hoặc nv.lam: ok, ngón cái lên, ngón cái xuống, chữ V, trái tim hai tay, tim ngón tay, chỉ trỏ, đếm 1 ... đếm 5, đếm 1 tới 5, nắm đấm, vẫy ngón,
suỵt, gọi điện, chắp tay, khoanh tay. Bàn tay ba, bốn ngón thì đếm 4, đếm 5 dùng cả hai tay. Bàn tay thiếu ngón cần dùng, hay con bốn chân, thì báo rõ không làm được.
Tay phải làm; muốn tay trái: nv.lam(..., guong=True) hoặc guong_xong(...).

Phép ghép trên danh sách nhịp: guong(nhip), lap_lai(nhip, dai, n), dich(nhip, t), nhanh(nhip, k), chong(nen, lop), noi_nhip([(nhip, dai), ...], cach).
Trên động tác đã xong: noi(a, b, cach=0.5) nối êm, tron(a, b, 0.3) trộn, guong_xong(a). Kiểm, sửa: kiem, tu_sua (lam tự gọi).
Đi, chạy theo ý: di_bo(kieu='vui', buoc=0.8, nhun=.05, cui=5, vung=.5, ...) xem DI để biết các núm; bốn chân: di_bon_chan('phi').

Mẹo cho đẹp: 1) đặt dáng chính trước, 2-4 dáng cho mỗi hành động; 2) trước động tác mạnh có nhịp lấy đà ngược hướng;
3) sau động tác mạnh có nhịp theo đà rồi mới nghỉ; 4) hông và thân luôn góp sức, đừng chỉ đưa tay; 5) giữ dáng đẹp ít nhất nửa nhịp.

Kết quả lam/lay: dict(ten, bpm, lap, dai, moc, cham, nut, di, su_kien). Góc khớp: Rz·Ry·Rx theo trục nhân vật (+X trái, -Y trước,
+Z lên), so với khớp cha. Hông dời theo bề dài chân. Động tác lặp có di: hông tại chỗ, chỗ gọi dời nhân vật di mỗi vòng.
Đang tựa, đẩy, bám vật khác thì thêm tua=True cho lam() để khỏi bị báo mất thăng bằng.
xem(d, 'a.png', so_do, so_khung=16, goc=35, tu=0, den=None): goc 0 nhìn thẳng mặt, 90 nhìn bên trái; cam là bên trái, xanh là bên phải; chữ CT, CP, TT, TP là
chân trái, chân phải, tay trái, tay phải đang chạm đất. Người que không cầm đồ vật.
Dòng lệnh:  python dong_tac.py ten | huong_dan | xem "đi vui" ra.png [bon_chan] | kiem
"""
import difflib, math, re, sys, unicodedata
import numpy as np

FPS = 24
Z3 = np.zeros(3)


def chuan(s):
    """Bỏ dấu, chữ thường, gạch dưới thành khoảng trắng."""
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    return ' '.join(''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('_', ' ').split())


def _co_dau():
    """Tên không dấu -> tên có dấu, lấy từ chính phần hướng dẫn."""
    if not _DAU:
        _DAU.update({'cam duoi': 'cằm', 'thu': 'thủ', 'nup': 'núp', 'chom': 'chồm', 'nam': 'nắm'})
        for q in re.split(r"[,.:;()\n\"'/|]+|  +", __doc__):
            _DAU.setdefault(chuan(q), q.strip()) if q.strip() else None
    return _DAU


_DAU = {}


def _tim(ten, bang, gi):
    k = chuan(ten)
    if k in bang:
        return bang[k]
    gan = difflib.get_close_matches(k, list(bang), 3, .62) if bang is not LOAI else []
    _d = _co_dau(); gan, bang = [_d.get(g, g) for g in gan], list(dict.fromkeys(_d.get(g, g) for g in bang))
    raise ValueError(f'Không có {gi} "{ten}".' + (f' Ý bạn là: {", ".join(gan)}?' if gan else f' Có: {", ".join(bang)}.'))


# ───────────────────────── số học trên dãy khung (F, 3) và (F, 3, 3) ─────────────────────────
def _dv(v, mac=(0, 0, 1.)):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.where(n > 1e-9, v / np.maximum(n, 1e-9), np.asarray(mac, float))


def _quay(g):
    """(..., 3) độ -> ma trận Rz·Ry·Rx."""
    g = np.radians(np.asarray(g, float))
    (cx, cy, cz), (sx, sy, sz) = np.moveaxis(np.cos(g), -1, 0), np.moveaxis(np.sin(g), -1, 0)
    return np.stack([np.stack([cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], -1),
                     np.stack([sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], -1),
                     np.stack([-sy, cy * sx, cy * cx], -1)], -2)


def _goc(R):
    """Ma trận -> độ (x, y, z), chọn nghiệm liền mạch theo khung."""
    y = np.arcsin(np.clip(-R[..., 2, 0], -1, 1))
    khoa = np.abs(R[..., 2, 0]) > .99999
    x = np.where(khoa, 0, np.arctan2(R[..., 2, 1], R[..., 2, 2]))
    z = np.where(khoa, np.arctan2(-R[..., 0, 1], R[..., 1, 1]), np.arctan2(R[..., 1, 0], R[..., 0, 0]))
    a = np.degrees(np.stack([x, y, z], -1))
    if a.ndim == 2:
        b = np.stack([a[:, 0] + 180, 180 - a[:, 1], a[:, 2] + 180], -1)      # nghiệm thứ hai của cùng một phép quay
        t = np.zeros(3)
        for i in range(len(a)):
            ca = [q + 360 * np.round((t - q) / 360) for q in (a[i], b[i])]
            t = a[i] = min(ca, key=lambda q: np.abs(q - t).sum())
    return a


def _ap(R, v):
    return np.einsum('...ij,...j->...i', R, v)


def _tv(R):
    return np.swapaxes(R, -1, -2)


def _truc(u, h):
    """Hệ trục từ hướng xương u và trục bản lề h."""
    u = _dv(u); h = _dv(h - (h * u).sum(-1, keepdims=True) * u, (1, 0, 0))
    return np.stack([u, h, np.cross(u, h)], -1)


def _quanh(k, a):
    """Quay a (radian) quanh trục đơn vị k."""
    k = np.asarray(k, float); a = np.asarray(a, float)[..., None, None]
    o = np.zeros(k.shape[:-1])
    K = np.stack([np.stack([o, -k[..., 2], k[..., 1]], -1), np.stack([k[..., 2], o, -k[..., 0]], -1), np.stack([-k[..., 1], k[..., 0], o], -1)], -2)
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def _vecto(R):
    """Ma trận -> vectơ quay (radian)."""
    c = np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1); a = np.arccos(c)
    v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)
    k = _dv(v, (1, 0, 0))
    gan = a > math.pi - 1e-3
    if np.any(gan):                                                           # gần 180 độ: lấy trục từ R + I
        S = R + np.eye(3); i = np.argmax(np.linalg.norm(S, axis=-2), -1)
        k2 = _dv(np.take_along_axis(S, i[..., None, None], -1)[..., 0])
        k = np.where(gan[..., None], k2, k)
    return k * a[..., None]


def _mu(v):
    a = np.linalg.norm(v, axis=-1)
    return _quanh(_dv(v, (1, 0, 0)), a)


def _slerp(A, B, u):
    return A @ _mu(_vecto(_tv(A) @ B) * np.asarray(u)[..., None])


def _loc(x, s, vong):
    """Làm mượt Gauss theo khung, s là độ rộng (khung)."""
    x = np.asarray(x, float)
    if s <= 0 or len(x) < 3:
        return x
    r = int(math.ceil(3 * s)); w = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); w /= w.sum()
    n = len(x)
    i = np.arange(n)[:, None] + np.arange(-r, r + 1)
    i = i % (n - 1) if vong else np.clip(i, 0, n - 1)
    return np.tensordot(x[i], w, axes=(1, 0)) if x.ndim == 1 else np.einsum('nk...,k->n...', x[i], w)


def _noi_rong(x, r, vong):
    """Lớn nhất trong cửa sổ r khung hai bên."""
    n = len(x); i = np.arange(n)[:, None] + np.arange(-r, r + 1)
    return x[i % (n - 1) if vong else np.clip(i, 0, n - 1)].max(1)


# ───────────────────────── số đo thân ─────────────────────────
_NGON = ('cai', 'tro', 'giua', 'nhan', 'ut')
CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co'}
for _s in 'TP':
    CHA.update({f'vai_{_s}': 'nguc', f'khuyu_{_s}': f'vai_{_s}', f'co_tay_{_s}': f'khuyu_{_s}', f'ban_tay_{_s}': f'co_tay_{_s}',
                f'hang_{_s}': 'hong', f'goi_{_s}': f'hang_{_s}', f'co_chan_{_s}': f'goi_{_s}', f'mui_chan_{_s}': f'co_chan_{_s}',
                f'tai_{_s}': 'dau', f'canh_{_s}_1': 'nguc', f'canh_{_s}_2': f'canh_{_s}_1', f'vay_{_s}': 'nguc'})
    for _n in _NGON:
        CHA.update({f'ngon_{_n}_{_s}_1': f'ban_tay_{_s}', f'ngon_{_n}_{_s}_2': f'ngon_{_n}_{_s}_1'})
CHA.update({'duoi_1': 'hong', 'duoi_2': 'duoi_1', 'duoi_3': 'duoi_2', 'duoi_4': 'duoi_3'})


def _doi(d):
    r = {}
    for k, (x, y, z) in d.items():
        if k.endswith('*'):
            r[k[:-1] + '_T'], r[k[:-1] + '_P'] = (x, y, z), (-x, y, z)
        elif '*' in k:
            r[k.replace('*', '_T')], r[k.replace('*', '_P')] = (x, y, z), (-x, y, z)
        else:
            r[k] = (x, y, z)
    return r


THAN_MAU = {
    'nguoi': _doi({'hong': (0, 0, .70), 'lung': (0, 0, .80), 'nguc': (0, 0, .94), 'co': (0, 0, 1.13), 'dau': (0, 0, 1.19),
                   'vai*': (.16, 0, 1.07), 'khuyu*': (.37, 0, 1.07), 'co_tay*': (.57, 0, 1.07), 'ban_tay*': (.61, 0, 1.07),
                   'ngon_cai*_1': (.62, -.035, 1.06), 'ngon_cai*_2': (.645, -.06, 1.055), 'ngon_tro*_1': (.68, -.028, 1.07), 'ngon_tro*_2': (.71, -.028, 1.07),
                   'ngon_giua*_1': (.685, 0, 1.07), 'ngon_giua*_2': (.72, 0, 1.07), 'ngon_nhan*_1': (.68, .014, 1.07), 'ngon_nhan*_2': (.712, .014, 1.07), 'ngon_ut*_1': (.675, .028, 1.07), 'ngon_ut*_2': (.70, .028, 1.07),
                   'hang*': (.09, 0, .67), 'goi*': (.09, -.005, .37), 'co_chan*': (.09, 0, .07), 'mui_chan*': (.09, -.11, .025)}),
    'bon_chan': _doi({'hong': (0, .28, .58), 'lung': (0, .12, .60), 'nguc': (0, -.16, .60), 'co': (0, -.32, .68), 'dau': (0, -.44, .84),
                      'vai*': (.10, -.27, .52), 'khuyu*': (.10, -.23, .31), 'co_tay*': (.10, -.27, .08), 'ban_tay*': (.10, -.32, .03),
                      'hang*': (.10, .30, .52), 'goi*': (.10, .22, .32), 'co_chan*': (.10, .34, .13), 'mui_chan*': (.10, .28, .03),
                      'duoi_1': (0, .42, .60), 'duoi_2': (0, .50, .63), 'duoi_3': (0, .58, .67), 'duoi_4': (0, .65, .72), 'tai*': (.08, -.42, 1.02)}),
    'chim': _doi({'hong': (0, .03, .30), 'lung': (0, 0, .36), 'nguc': (0, -.06, .44), 'co': (0, -.10, .54), 'dau': (0, -.13, .62),
                  'canh*_1': (.11, -.04, .47), 'canh*_2': (.36, -.02, .47), 'hang*': (.06, .02, .26), 'goi*': (.06, -.02, .16),
                  'co_chan*': (.06, .02, .035), 'mui_chan*': (.06, -.05, .015), 'duoi_1': (0, .16, .30), 'duoi_2': (0, .28, .30)}),
    'ca': _doi({'hong': (0, .08, .5), 'lung': (0, -.02, .5), 'nguc': (0, -.14, .5), 'co': (0, -.22, .5), 'dau': (0, -.26, .5), 'vay*': (.10, -.14, .46),
                'duoi_1': (0, .20, .5), 'duoi_2': (0, .30, .5), 'duoi_3': (0, .38, .5), 'duoi_4': (0, .46, .5)}),
    'con_trung': _doi({'hong': (0, .08, .4), 'lung': (0, .02, .42), 'nguc': (0, -.06, .43), 'co': (0, -.14, .43), 'dau': (0, -.18, .43),
                       'canh*_1': (.05, -.04, .52), 'canh*_2': (.24, 0, .52), 'duoi_1': (0, .16, .38), 'duoi_2': (0, .26, .34)})}
LOAI = {'nguoi': 'nguoi', 'hai chan': 'nguoi', 'bon chan': 'bon_chan', 'chim': 'chim', 'ca': 'ca', 'con trung': 'con_trung'}


class SoDo:
    """Số đo nhân vật: khop (vị trí gốc), cha, chan, tay (bề dài), cao, bau (khối bầu dục thân, đầu)."""


def _doan_loai(k):
    if 'hang_T' in k and 'vai_T' in k:
        d = np.subtract(k['nguc'], k['hong'])
        return 'bon_chan' if abs(d[1]) > abs(d[2]) else 'nguoi'
    if 'hang_T' in k:
        return 'chim' if 'canh_T_1' in k else 'nguoi'
    return 'con_trung' if 'canh_T_1' in k else 'ca'


def do_than(khop=None, loai=None, cha=None, diem=None):
    """khop={tên: (x, y, z)} như dung() trả về. diem={khớp: N đỉnh ăn theo khớp đó} (xem do_tu_da) thì đo khối thân, đầu đúng hơn."""
    if isinstance(khop, SoDo):
        return khop
    loai = _tim(loai, LOAI, 'loại thân') if loai else (_doan_loai(khop) if khop else 'nguoi')
    s = SoDo(); s.loai = loai
    s.khop = {k: np.array(tuple(v), float) for k, v in (khop or THAN_MAU[loai]).items()}
    K = s.khop; K.setdefault('hong', np.zeros(3))
    cc = {**CHA, **(cha or {})}; s.cha = {}
    for k in K:
        c = cc.get(k, 'hong')
        while c not in K:                                                    # khớp cha thiếu thì nối lên trên
            c = cc.get(c, 'hong')
        if k != 'hong':
            s.cha[k] = c
    s.thu_tu = ['hong']; con = [k for k in K if k != 'hong']
    while con:
        lan = [k for k in con if s.cha[k] in s.thu_tu]
        if not lan:
            raise ValueError('Cây khớp bị vòng: ' + ', '.join(con))
        s.thu_tu += lan; con = [k for k in con if k not in lan]
    dai = lambda *t: float(sum(np.linalg.norm(K[a] - K[b]) for a, b in zip(t, t[1:]))) if all(x in K for x in t) else 0.
    s.co_chan = all(k in K for k in ('hang_T', 'goi_T', 'co_chan_T')); s.co_tay = all(k in K for k in ('vai_T', 'khuyu_T', 'co_tay_T'))
    cao_nhat = max(v[2] for v in K.values())
    s.chan = dai('hang_T', 'goi_T', 'co_chan_T') or max(.1, float(K['hong'][2]))
    s.tay = dai('vai_T', 'khuyu_T', 'co_tay_T') or s.chan
    s.don_vi = s.chan                                                         # thước đo lúc viết nhịp: chân bẹt, chân gập sẵn thì ngắn hơn bề dài xương
    if loai != 'nguoi' and s.co_chan:
        d = K['hang_T'] - K['co_chan_T']; s.don_vi = float(min(s.chan, np.linalg.norm(d), 1.25 * abs(d[2]) + .1 * s.chan))
    s.ban_tay = max(dai('co_tay_T', 'ban_tay_T') * 2.4, .18 * s.tay)
    s.r_tay, s.r_chan = .11 * s.tay, .10 * s.chan
    # khối thân: tâm theo trục gốc tính từ khớp, ba bán kính
    w = abs(K['vai_T'][0]) if s.co_tay else (abs(K['canh_T_1'][0]) if 'canh_T_1' in K else .1 * s.chan + .05)
    hx = abs(K['hang_T'][0]) if s.co_chan else w * .8
    s.bau = {}
    if all(k in K for k in ('lung', 'nguc', 'dau')):
        co = K.get('co', K['dau']); r = .82 * w
        dung = loai in ('nguoi', 'chim')
        for a, b, rx in (('hong', 'lung', hx * 1.35), ('lung', 'nguc', r * .92), ('nguc', 'co', r)):
            d = K[b] - K[a]; h = float(np.linalg.norm(d)) * .5
            s.bau[a] = (d * .5, np.array([rx, rx * .72, h * 1.25] if dung else [rx, h * 1.3, rx * 1.05]))
        rd = max(.95 * w, .1 * cao_nhat) if loai == 'nguoi' else max(1.1 * w, .05)
        s.bau['dau'] = (np.array([0, -.1 * rd, .9 * rd] if dung else [0, -.35 * rd, .3 * rd]), np.array([rd * .92, rd * .95, rd]))
    for k, p in (diem or {}).items():
        p = np.asarray(p, float)
        if k in s.bau and len(p) > 20:
            a, b = np.percentile(p, 3, 0), np.percentile(p, 97, 0)
            s.bau[k] = ((a + b) / 2 - K[k], np.maximum((b - a) / 2, 1e-3))
        elif k in ('khuyu_T', 'goi_T') and len(p) > 20:
            t = K[k]; r = float(np.median(np.linalg.norm((p - t)[:, [1, 2] if k == 'khuyu_T' and loai == 'nguoi' else [0, 1]], axis=1)))
            setattr(s, 'r_tay' if k == 'khuyu_T' else 'r_chan', r)
    s.r_chan = min(s.r_chan, .24 * s.chan)
    s.cao = max(cao_nhat, max((float(K[k][2] + c[2] + r[2]) for k, (c, r) in s.bau.items()), default=0))
    return s


def do_tu_da(khop, da, cung=(), cha=None, loai=None):
    """Số đo từ kết quả dung() của nhân vật: đo khối thân, đầu, tay chân bằng đỉnh lưới."""
    diem = {}

    def dinh(luoi):
        me = getattr(luoi, 'data', luoi); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        if hasattr(luoi, 'matrix_world'):
            M = np.array(luoi.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
        return v
    for luoi, ts in da:
        v = dinh(luoi); ten = [k for k in ts if k in khop]
        if not ten or not len(v):
            continue
        W = np.stack([np.asarray(ts[k], float) for k in ten]); nhat = W.argmax(0)                    # mỗi đỉnh tính cho khớp kéo nó mạnh nhất
        for i, k in enumerate(ten):
            diem.setdefault(k, []).append(v[(nhat == i) & (W[i] > .25)])
    du = {k for k, v in diem.items() if k != 'dau' and sum(map(len, v)) > 60}
    for luoi, k in cung:                                                      # mặt gắn cứng vào đầu cũng tính; đàn, ba lô đeo trên thân có da rồi thì bỏ qua
        if k in ('dau', 'nguc', 'lung', 'hong') and k not in du and hasattr(getattr(luoi, 'data', None), 'vertices') and len(luoi.data.vertices) > 200:
            diem.setdefault(k, []).append(dinh(luoi))
    sd = do_than(khop, loai, cha, {k: np.concatenate(v) for k, v in diem.items()}); sd.dau_ngon = {}
    for s in 'TP':
        for a in _NGON:
            j1, j2 = f'ngon_{a}_{s}_1', f'ngon_{a}_{s}_2'; p = np.concatenate(diem.get(j2, [np.zeros((0, 3))]))
            if j1 in sd.khop and j2 in sd.khop and len(p) > 4:
                d = _dv(sd.khop[j2] - sd.khop[j1]); sd.dau_ngon[f'{a}_{s}'] = sd.khop[j2] + d * max(float(((p - sd.khop[j2]) @ d).max()), 1e-3)
    return sd


# ───────────────────────── bảng tên ─────────────────────────
# dáng ngón: 13 số = hướng ngón cái (dọc theo ngón, sang phía ngón cái, xuống lòng), gập đốt cái; rồi (gốc, ngọn) độ cho trỏ, giữa, áp út, út; xoè độ
_CAI = {'nghi': (.72, .62, .30, 12), 'mo': (.45, .89, 0, 0), 'sat': (.93, .35, .10, 0), 'len': (-.05, 1, 0, -6), 'de': (.55, .22, .80, 55), 'gap': (.62, .10, .78, 40), 'doi': (.60, .45, .66, 14), 'tim': (-.52, .06, .85, 4)}


def _ng(cai, tro=(0, 0), giua=(0, 0), nhan=(0, 0), ut=(0, 0), xoe=0):
    return (*_CAI[cai], *tro, *giua, *nhan, *ut, xoe)


_Q = (84, 98)                                                                 # một ngón nắm kín
NGON = {'tha long': _ng('nghi', (18, 20), (24, 26), (27, 29), (30, 32)), 'nam': _ng('de', _Q, _Q, _Q, _Q), 'nam dam': _ng('de', _Q, _Q, _Q, _Q), 'xoe': _ng('mo', xoe=13), 'thang': _ng('sat', (3, 4), (3, 4), (3, 4), (3, 4)),
        'chi': _ng('de', (0, 2), _Q, _Q, _Q), 'cam': _ng('doi', (48, 50), (50, 52), (51, 53), (52, 54)), 'ngon cai': _ng('len', _Q, _Q, _Q, _Q), 'hai ngon': _ng('gap', (0, 2), (0, 2), _Q, _Q, 15), 'chu v': _ng('gap', (0, 2), (0, 2), _Q, _Q, 15),
        'ok': _ng('doi', (42, 62), (14, 12), (7, 8), (0, 4), 11), 'tim ngon tay': _ng('doi', (26, 62), (92, 100), (92, 100), (92, 100)), 'goi dien': _ng('mo', _Q, _Q, _Q, (0, 2), 24), 'nua tim': _ng('tim', (48, 74), (50, 75), (52, 76), (54, 77)),
        'mot ngon': _ng('de', (0, 2), _Q, _Q, _Q), 'ba ngon': _ng('gap', (0, 2), (0, 2), (0, 2), _Q, 11), 'bon ngon': _ng('gap', (0, 2), (0, 2), (0, 2), (0, 2), 9), 'nam ngon': _ng('mo', xoe=13)}
# dáng nào cần ngón nào; không ghi thì bàn tay nào cũng làm được
NGON_CAN = {'ok': 'cai tro giua', 'tim ngon tay': 'cai tro', 'nua tim': 'cai tro giua', 'goi dien': 'cai ut', 'ngon cai': 'cai', 'mot ngon': 'tro giua', 'chu v': 'tro giua ut', 'hai ngon': 'tro giua ut', 'ba ngon': 'tro giua ut', 'bon ngon': 'tro giua ut cai', 'nam ngon': 'cai tro giua nhan ut'}
_CU_CHI_NGON = {'ok', 'tim ngon tay', 'nua tim', 'goi dien', 'ngon cai', 'chu v', 'hai ngon', 'mot ngon', 'ba ngon', 'bon ngon', 'nam ngon', 'nam dam'}
CHAM_NGON = {'ok': 'dau', 'tim ngon tay': 'cheo'}                              # ngón cái và ngón trỏ phải chạm nhau: giải theo đúng bề dài ngón của từng nhân vật
LONG = {'len': (0, 0, 1), 'xuong': (0, 0, -1), 'truoc': (0, 1, 0), 'sau': (0, -1, 0), 'vao': (-1, 0, 0), 'ra': (1, 0, 0)}
KHUYU = {'ngang': (1, .0, .1), 'ra': (1, .0, .1), 'len': (.3, 0, 1), 'xuong': (.1, 0, -1), 'sau': (.1, -1, 0), 'vao': (-1, 0, -.3)}
# dáng tay: vị trí cổ tay từ vai (ra ngoài, trước, cao) theo bề dài tay, và phần kèm
TAY = {'buong': ((.17, .06, -.96), 'thả lỏng'), 'buong long': ((.24, .14, -.90), 'thả lỏng'), 'gio cao': ((.22, .12, .95), 'xoè'),
       'dang ngang': ((.985, .02, .02), 'xoè, lòng xuống'), 'dang cheo len': ((.70, .10, .68), 'xoè'), 'dang cheo xuong': ((.62, .10, -.74), 'xoè'),
       'ra truoc': ((-.02, .97, .02), 'thẳng'), 'truoc thap': ((.0, .72, -.52), 'thả lỏng'), 'truoc cao': ((.10, .74, .62), 'xoè'),
       'ra sau': ((.22, -.62, -.70), 'thả lỏng'), 'thu': ((-.12, .52, .10), 'nắm, khuỷu xuống'), 'co nguc': ((-.02, .34, -.22), 'nắm, khuỷu xuống'),
       'be': ((-.25, .50, -.30), 'thả lỏng, lòng lên'), 'bo goi': ((-.18, .80, -.45), 'thả lỏng, lòng vào'),
       'khoe': ((.34, .58, .10), 'xoè, lòng trước, ngón tay lên'), 'chong day': ((.05, .80, .05), 'xoè, lòng trước')}
# chỗ trên người: (khối, hướng từ tâm khối theo bán kính (ngoài, trước, cao), bù cổ tay (ngoài, trước, cao) theo bề dài bàn tay, kèm)
CHO = {'mieng': ('dau', (.12, 1.0, -.42), (.30, .35, -.62), 'cầm, lòng vào'), 'tran': ('dau', (.35, .93, .35), (.62, .25, -.35), 'thẳng, lòng vào'),
       'ma': ('dau', (.72, .72, -.30), (.25, .20, -.80), 'thẳng, lòng vào'), 'mat': ('dau', (.38, .95, .05), (.35, .30, -.75), 'thẳng, lòng sau'),
       'tai': ('dau', (1.0, .1, .05), (.45, .10, -.70), 'thẳng, lòng vào'), 'dinh dau': ('dau', (.30, .05, 1.0), (.75, .0, .30), 'thẳng, lòng xuống, khuỷu ngang'),
       'gay': ('dau', (.35, -.95, -.35), (.65, -.20, -.15), 'thẳng, lòng vào, khuỷu ngang'), 'sau dau': ('dau', (.35, -.95, -.05), (.70, -.15, .0), 'thẳng, lòng vào, khuỷu ngang'),
       'cam duoi': ('dau', (.10, .95, -.75), (.15, .25, -.80), 'thả lỏng, lòng vào'), 'nguc': ('nguc', (.10, 1.0, .20), (.70, .32, -.25), 'thẳng, lòng sau'),
       'bung': ('lung', (.15, 1.0, .0), (.75, .30, -.05), 'thẳng, lòng sau'), 'hong': ('hong', (1.0, .15, .65), (.28, -.30, .30), 'thả lỏng, lòng vào, khuỷu ngang'),
       'lung': ('lung', (.45, -1.0, -.30), (.50, -.30, .0), 'thẳng, lòng trước, khuỷu sau'), 'nach': ('nguc', (.95, .55, .15), (.10, .35, -.10), 'thả lỏng, lòng vào'),
       'khuyu kia': ('lung', (-.55, 1.0, .50), (.60, .30, -.05), 'thả lỏng, lòng sau'), 'khoanh': ('lung', (-.45, 1.0, .70), (.55, .55, .05), 'thả lỏng, lòng sau')}
CHO_CHAN = {'dui': ('hang', .62, 'thẳng, lòng xuống'), 'goi': ('goi', 0., 'thả lỏng, lòng xuống')}
# dáng chân trên đất: (ra ngoài, trước, cao), nhấc gót (+) hay nhấc mũi (-) độ, xoay mũi chân ra ngoài
CHAN = {'dung': ((0, 0, 0), 0, 6), 'rong': ((.22, 0, 0), 0, 14), 'khep': ((-.06, 0, 0), 0, 2), 'buoc truoc': ((0, .38, 0), 0, 4), 'buoc sau': ((0, -.40, 0), 38, 8),
        'nhon': ((0, 0, 0), 42, 5), 'got': ((0, .30, 0), -28, 8), 'cheo truoc': ((-.30, .14, 0), 0, 0), 'cheo sau': ((-.30, -.18, 0), 30, 0)}
# dáng chân tính từ khớp háng: cổ chân (ra ngoài, trước, cao) theo bề dài chân, gập duỗi bàn chân
CHAN_HANG = {'co goi': ((0, .30, -.52), 15), 'co cao': ((0, .40, -.28), 20), 'da truoc': ((0, .84, -.50), 25), 'da cao': ((.02, .74, .52), 25),
             'da ngang': ((.90, .12, -.30), 10), 'da sau': ((0, -.70, -.66), 35), 'duoi': ((.0, .0, -.99), 45), 'duoi truoc': ((.05, .98, -.05), 0),
             'chay sau': ((0, -.42, -.42), 45), 'ngoi': ((.02, .52, -.50), 0), 'bo': ((.05, -.45, -.52), 75)}
_THA = dict(tay_T='buông', tay_P='buông', chan_T='đứng', chan_P='đứng', hong=(0, 0, -.015), xoay=(0, 0, 0), than=(0, 0, 0), dau=(0, 0, 0), ap=0)
DANG = {'dung': _THA,
        'tan': dict(_THA, chan='rộng, ra 0.12', hong=(0, 0, -.24), than=(6, 0, 0), tay='thủ'),
        'ngoi ghe': dict(_THA, hong=(0, -.42, -.46), chan='đứng, trước 0.08', than=(4, 0, 0), tay='đùi'),
        'ngoi bet': dict(_THA, hong=(0, -.35, -.80), ap=1, xoay=(-10, 0, 0), than=(16, 0, 0), chan='đứng, trước 0.42, ra 0.08', tay='gối'),
        'ngoi xom': dict(_THA, hong=(0, -.12, -.66), xoay=(12, 0, 0), than=(18, 0, 0), dau=(-18, 0, 0), chan='rộng, gót 22, gối ra', tay='gối'),
        'quy': dict(_THA, hong=(0, 0, 0), chan='bò gối', tay='đùi', xoay=(0, 0, 0)),
        'quy mot chan': dict(_THA, hong=(0, -.05, 0), chan_P='bò gối, sau 0.05', chan_T='đứng, trước 0.42', tay_T='gối', tay_P='buông', than=(6, 0, 0)),
        'bo': dict(_THA, hong=(0, -.30, 0), xoay=(72, 0, 0), than=(10, 0, 0), dau=(-72, 0, 0), chan='bò gối, sau 0.30', tay=dict(dat=(.04, .42, 0), duoi_vai=True)),
        'nam ngua': dict(_THA, hong=(0, 0, -.85), xoay=(-90, 0, 0), ap=1, chan='duỗi, ra 0.06', tay='buông, ra 0.15', dau=(0, 0, 0)),
        'nam sap': dict(_THA, hong=(0, 0, -.85), xoay=(90, 0, 0), ap=1, chan='duỗi, ra 0.06', tay='trước thấp, lên 0.9, ra 0.3, sau 0.5', dau=(-25, 0, 35)),
        'co nguoi': dict(_THA, xoay=(20, 0, 0), than=(62, 0, 0), dau=(45, 0, 0), chan='co cao, lên 0.05', tay='bó gối')}
_THA4 = dict(tay_T='đứng', tay_P='đứng', chan_T='đứng', chan_P='đứng', hong=(0, 0, -.02), xoay=(0, 0, 0), than=(0, 0, 0), dau=(0, 0, 0), ap=0)
DANG4 = {'dung': _THA4,
         'ngoi': dict(_THA4, hong=(0, .16, -.53), xoay=(-34, 0, 0), than=(-6, 0, 0), dau=(30, 0, 0), chan='đứng, trước 0.24, ra 0.12', tay='đứng, sau 0.06'),
         'nam': dict(_THA4, hong=(0, 0, -.72), ap=1, xoay=(1, 0, 0), chan='đứng, trước 0.30, ra 0.16', tay='đứng, trước 0.42', dau=(4, 0, 0)),
         'nup': dict(_THA4, hong=(0, -.10, -.20), xoay=(11, 0, 0), tay='đứng, trước 0.22', dau=(-14, 0, 0)),
         'chom': dict(_THA4, hong=(0, -.1, .10), xoay=(-48, 0, 0), tay='co gối, trước 0.2', dau=(28, 0, 0))}
_THA0 = dict(hong=(0, 0, 0), xoay=(0, 0, 0), than=(0, 0, 0), dau=(0, 0, 0), ap=0)
DANG2C = {'dung': dict(_THA0, chan='đứng', canh=(-78, -10, 0)), 'dau': dict(_THA0, chan='đứng', canh=(-78, -10, 0)),
          'bay': dict(_THA0, xoay=(52, 0, 0), dau=(-45, 0, 0), chan='duỗi, sau 0.5', hong=(0, 0, 1.6), canh=(0, 0, 0))}

for _b in (DANG, DANG4, DANG2C):                                              # 'tay', 'chan', 'canh' trong dáng thay cho cả hai bên
    for _k in list(_b):
        _d = dict(_b[_k])
        for _p in ('tay', 'chan', 'canh'):
            if _p in _d:
                _d[_p + '_T'] = _d[_p + '_P'] = _d.pop(_p)
        _b[_k] = _d


def _dang(ten, loai):
    b = {'nguoi': DANG, 'bon_chan': DANG4, 'chim': DANG2C}.get(loai, {'dung': _THA0})
    return b if ten is None else _tim(ten, b, 'dáng')


# ───────────────────────── đọc chữ ─────────────────────────
_SO = r'(-?\d*\.?\d+)'


def _tu(s):
    s = unicodedata.normalize('NFC', str(s).lower()).replace('cằm', 'cam duoi')      # bỏ dấu thì cằm lẫn với cầm
    return [chuan(t) for t in s.replace(';', ',').split(',') if t.strip()]


def _doc_goc(v, gi):
    """'cúi 20, quay trái 30' -> (x, y, z) độ."""
    if v is None:
        return None
    if not isinstance(v, str):
        return np.array(v, float)
    r = np.zeros(3); bang = {'cui': (0, 1), 'ngua': (0, -1), 'uon': (0, -1), 'gu': (0, 1), 'nghieng trai': (1, 1), 'nghieng phai': (1, -1),
                            'quay trai': (2, 1), 'quay phai': (2, -1), 'xoay trai': (2, 1), 'xoay phai': (2, -1), 'thang': (0, 0)}
    for t in _tu(v):
        m = re.fullmatch(r'(.*?)\s*' + _SO, t); ten, so = (m[1], float(m[2])) if m else (t, 15.)
        nhe = {'nhe': .5, 'sau': 2.6}
        for k, f in nhe.items():
            if ten.endswith(' ' + k):
                ten, so = ten[:-len(k) - 1], so * f
        i, d = _tim(ten, bang, f'cách xoay {gi}'); r[i] += d * so
    return r


def _doc_hong(v):
    if not isinstance(v, str):
        v = np.array(v, float)
        return v if len(v) == 3 else np.array([v[0], v[1], 0.])
    r = np.zeros(3); bang = {'trai': (0, 1), 'phai': (0, -1), 'truoc': (1, 1), 'sau': (1, -1), 'cao': (2, 1), 'len': (2, 1), 'thap': (2, -1), 'xuong': (2, -1), 'nhun': (2, -1)}
    for t in _tu(v):
        m = re.fullmatch(r'(.*?)\s*' + _SO, t); ten, so = (m[1], float(m[2])) if m else (t, .1)
        i, d = _tim(ten, bang, 'cách dời hông'); r[i] += d * so
    return r


_LECH = {'ra': (0, 1), 'vao': (0, -1), 'truoc': (1, 1), 'sau': (1, -1), 'len': (2, 1), 'xuong': (2, -1), 'cao': (2, 1), 'thap': (2, -1)}


def _doc_tay(v):
    """-> dict(khung, v, long, khuyu, ngon). khung: 'vai', 'dat' hoặc tên chỗ trên người."""
    r = dict(khung='vai', v=np.array(TAY['buong'][0], float), long=None, khuyu=None, ngon='tha long', huong=None, diem=None, lech=np.zeros(3), chu=isinstance(v, str))
    if isinstance(v, dict):
        v = dict(v)
        if 'dat' in v:
            r.update(khung='dat', v=np.array(v.pop('dat'), float), long=LONG['xuong'], ngon='thang')
        if 'o' in v:
            r.update(_doc_tay(v.pop('o')))
        for k, b in (('long', LONG), ('khuyu', KHUYU), ('ngon', NGON), ('huong', LONG)):
            if k in v:
                x = v.pop(k)
                if k == 'ngon' and isinstance(x, str):
                    _tim(x, NGON, 'dáng ngón tay'); x = chuan(x)
                elif k == 'ngon' and len(x) not in (5, 13):
                    raise ValueError('ngon viết bằng số cần 5 số: gập (cái, trỏ, giữa, út) độ và xoè độ.')
                r[k] = _tim(x, b, k) if isinstance(x, str) and k != 'ngon' else x if isinstance(x, str) else tuple(x)
        if 'giua' in v:
            r.update(khung='giua', v=np.array(v.pop('giua'), float))
        if 'duoi_vai' in v:
            r['duoi_vai'] = bool(v.pop('duoi_vai'))
        if 'diem' in v:
            r['diem'] = _tim(v.pop('diem'), {'tro': 'tro', 'cai': 'cai', 'long': 'long'}, 'điểm chạm của bàn tay')
        if 'lech' in v:
            r['lech'] = r['lech'] + np.array(v.pop('lech'), float)
        if v:
            raise ValueError(f'Tay không hiểu: {", ".join(v)}. Dùng o, dat, giua, long, huong, khuyu, ngon, diem, lech.')
        return r
    if not isinstance(v, str):
        v = np.array(v, float)
        if v.shape != (3,):
            raise ValueError('Tay viết bằng số cần đúng ba số (ra ngoài, trước, cao).')
        r['v'] = v
        return r

    def phu(t):
        if t in NGON:
            r['ngon'] = t; return True
        if t.startswith('ngon tay ') and t[9:] in LONG:
            r['huong'] = LONG[t[9:]]; return True
        for dau, b, k in (('long ', LONG, 'long'), ('khuyu ', KHUYU, 'khuyu')):
            if t.startswith(dau) and t[len(dau):] in b:
                r[k] = b[t[len(dau):]]; return True
        if t == 'chong hong':
            t = 'hong'
        if t in ('dat', 'xuong dat', 'chong dat'):
            r.update(khung='dat', v=np.array((.0, .25, 0.)), long=LONG['xuong'], ngon='thang'); return True
        if t in TAY:
            r.update(khung='vai', v=np.array(TAY[t][0], float))
            [phu(q) for q in _tu(TAY[t][1])]; return True
        if t in CHO or t in CHO_CHAN:
            r.update(khung=t, v=np.zeros(3))
            [phu(q) for q in _tu((CHO.get(t) or CHO_CHAN.get(t))[-1])]; return True
        return False
    tu = _tu(v); chinh = [t for t in tu if t in TAY or t in CHO or t in CHO_CHAN]
    for t in sorted(tu, key=lambda t: t not in chinh and t not in ('dat', 'chong hong', 'chong dat', 'xuong dat')):       # dáng trước, chỉnh sau
        m = re.fullmatch(r'(\w+)\s+' + _SO, t); n = re.fullmatch(_SO + r'\s*%', t)
        if n:
            r['v'] = np.array(TAY['buong'][0]) * (1 - float(n[1]) / 100) + r['v'] * float(n[1]) / 100
        elif m and m[1] in _LECH:
            i, d = _LECH[m[1]]; r['lech'][i] += d * float(m[2])
        elif not phu(t):
            _tim(t, {**TAY, **CHO, **CHO_CHAN, **NGON, 'dat': 0, 'chong hong': 0, **{'long ' + k: 0 for k in LONG}, **{'khuyu ' + k: 0 for k in KHUYU}, **{'ngon tay ' + k: 0 for k in LONG}}, 'dáng tay')
    return r


def _doc_chan(v):
    """-> dict(khung 'dat'|'hang', v, got, xoay, goi)."""
    r = dict(khung='dat', v=np.zeros(3), got=0., xoay=6., goi=None, quy=False, chu=isinstance(v, str))
    if not isinstance(v, str):
        if isinstance(v, dict):
            v = dict(v); r.update(_doc_chan(v.pop('o', 'đứng'))); r['chu'] = 'dat' not in v
            for k in ('hang', 'dat'):
                if k in v:
                    r.update(khung=k, v=np.array(v.pop(k), float))
            for k in ('got', 'xoay'):
                if k in v:
                    r[k] = float(v.pop(k))
            if v:
                raise ValueError(f'Chân không hiểu: {", ".join(v)}. Dùng o, dat, hang, got, xoay.')
            return r
        v = np.array(v, float)
        if v.shape != (3,):
            raise ValueError('Chân viết bằng số cần đúng ba số (ra ngoài, trước, cao).')
        r['v'] = v
        return r
    tu = _tu(v)
    for t in sorted(tu, key=lambda t: t not in CHAN and t not in CHAN_HANG and t != 'bo goi'):
        m = re.fullmatch(r'(\w+)\s+' + _SO, t)
        if t == 'bo goi':
            r.update(khung='dat', quy=True, got=78., xoay=0.)
        elif t in CHAN:
            r.update(khung='dat', v=r['v'] * 0 + CHAN[t][0], got=float(CHAN[t][1]), xoay=float(CHAN[t][2]))
        elif t in CHAN_HANG:
            r.update(khung='hang', v=np.array(CHAN_HANG[t][0], float), got=float(CHAN_HANG[t][1]), xoay=2.)
        elif t.startswith('goi ') and t[4:] in ('ra', 'truoc', 'vao', 'trong'):
            r['goi'] = {'ra': (1., .55, 0), 'truoc': (0, 1, 0)}.get(t[4:], (-.5, .9, 0))
        elif m and m[1] in _LECH:
            i, d = _LECH[m[1]]; r['v'] = r['v'].copy(); r['v'][i] += d * float(m[2])
        elif m and m[1] == 'got':
            r['got'] = float(m[2])
        elif m and m[1] == 'mui':
            r['got'] = -float(m[2])
        elif m and m[1] == 'xoay':
            r['xoay'] = float(m[2])
        else:
            _tim(t, {**CHAN, **CHAN_HANG, 'bo goi': 0, 'goi ra': 0, 'goi truoc': 0}, 'dáng chân')
    return r


NUT_MAT = ('may', 'cuoi', 'ham', 'tron', 'nham_mat', 'nhin_x', 'nhin_z', 'buon')
KIEU = ('em', 'deu', 'bat', 'don', 'giu', 'len', 'roi', 'da', 'nay')
_CO = {'dang', 'cho', 'huong', 'hong', 'xoay', 'than', 'dau', 'tay_T', 'tay_P', 'tay', 'chan_T', 'chan_P', 'chan', 'canh', 'canh_T', 'canh_P',
       'duoi', 'tai', 'vay', 'khop', 'mat', 'ap', 'kieu', 'sk', 'truot'}


def _bung(kd, loai):
    """Mở một nhịp: dang, tay, chan, canh thành từng phần; phần ghi rõ đè lên dáng."""
    la = [k for k in kd if k not in _CO]
    if la:
        gan = difflib.get_close_matches(la[0], _CO, 2, .4)
        raise ValueError(f'Không có phần "{la[0]}" trong một nhịp.' + (f' Ý bạn là: {", ".join(gan)}?' if gan else ''))
    r = {}
    for d in ([_dang(kd['dang'], loai)] if kd.get('dang') else []) + [kd]:
        for k, v in d.items():
            if k in ('tay', 'chan', 'canh'):
                r[k + '_T'] = r[k + '_P'] = v
        r.update({k: v for k, v in d.items() if k not in ('tay', 'chan', 'canh', 'dang')})
    return r


# ───────────────────────── nối các nhịp ─────────────────────────
def _uon(kieu, u):
    if kieu == 'bat':
        return 1 - (1 - u ** 1.3) ** 3
    if kieu == 'don':
        return (1 - (1 - u) ** 1.3) ** 3
    if kieu == 'giu':
        v = np.clip((u - .62) / .38, 0, 1); return v * v * (3 - 2 * v)
    if kieu == 'len':
        return 1 - (1 - u) ** 2
    if kieu == 'roi':
        return u * u
    return u


def _noi_muot(ks, t, giay, vong=None):
    """ks: [(nhịp, hàm(chỉ số khung) -> (n, D), kiểu)] đã xếp. Trơn, dừng ở điểm ngoặt, không vọt quá; giữ nguyên khi hai nhịp bằng nhau.
    giay: số nhịp của một giây (để độ dài nảy tính theo giây). vong(a, b) -> phần cong thêm giữa đoạn."""
    kk = []
    for i, (tk, f, k) in enumerate(ks):                                       # lấy đà, quá đà thành nhịp phụ
        p = ks[i - 1] if i else None; g = tk - p[0] if p else 0
        sau = ks[i + 1][0] - tk if i + 1 < len(ks) else 9.
        if p and 'da' in k and g > 1e-6:
            kk.append((tk - g * .5 if g < 1 * giay else tk - .45 * giay, lambda n, a=p[1], b=f: a(n) - .16 * (b(n) - a(n)), 'em'))
        c = next((x for x in k.split() if x not in ('da', 'nay')), 'bat' if 'nay' in k and 'da' in k else 'em')
        h = min(.13 * giay, sau / 3.2)
        if p and 'nay' in k and h > .04 * giay:
            kk.append((tk, lambda n, a=p[1], b=f: b(n) + .10 * (b(n) - a(n)), c))
            kk.append((tk + h, lambda n, a=p[1], b=f: b(n) - .03 * (b(n) - a(n)), 'em')); kk.append((tk + 2 * h, f, 'em'))
        else:
            kk.append((tk, f, c))
    T = np.array([k[0] for k in kk]); n = len(kk); seg = np.clip(np.searchsorted(T, t + 1e-9, 'right') - 1, -1, n - 1)
    D = kk[0][1](np.arange(1)).shape[1]; ra = np.empty((len(t), D))

    def doc(i, ix):
        return kk[i][1](ix)

    def doc_dốc(i, ix):                                                       # độ dốc tại nhịp i
        if i <= 0 or i >= n - 1:
            return 0.
        a, b = kk[i][2], kk[i + 1][2]; h0, h1 = T[i] - T[i - 1], T[i + 1] - T[i]
        if h0 < 1e-6 or h1 < 1e-6 or a in ('bat', 'don', 'giu', 'len', 'roi') or b in ('bat', 'don', 'giu', 'len', 'roi'):
            return 0.
        d0, d1 = (doc(i, ix) - doc(i - 1, ix)) / h0, (doc(i + 1, ix) - doc(i, ix)) / h1
        w0, w1 = 2 * h1 + h0, h1 + 2 * h0
        with np.errstate(divide='ignore', invalid='ignore'):
            return np.where(d0 * d1 > 1e-14, (w0 + w1) / (w0 / d0 + w1 / d1), 0.)
    for i in np.unique(seg):
        ix = np.flatnonzero(seg == i)
        if i < 0 or i == n - 1:
            ra[ix] = doc(max(i, 0), ix); continue
        h = T[i + 1] - T[i]; u = np.clip((t[ix] - T[i]) / h, 0, 1)[:, None]; k = kk[i + 1][2]; a, b = doc(i, ix), doc(i + 1, ix)
        if k == 'em':
            m0, m1 = doc_dốc(i, ix) * h, doc_dốc(i + 1, ix) * h
            ra[ix] = (1 + 2 * u) * (1 - u) ** 2 * a + u * (1 - u) ** 2 * m0 + u * u * (3 - 2 * u) * b + u * u * (u - 1) * m1; w = u * u * (3 - 2 * u)
        else:
            w = _uon(k, u); ra[ix] = a + (b - a) * w
        if vong is not None:
            ra[ix] += 16 * (w * (1 - w)) ** 2 * vong(a, b)
    return ra


def _hang_so(v):
    v = np.atleast_1d(np.asarray(v, float))
    return lambda ix: np.broadcast_to(v, (len(ix), len(v)))


class _K:
    """Động tác đã trải ra từng khung: t nhịp, R góc cục bộ (F,3,3), H hông dời (mét), nen đường đi đều của vòng lặp (mét)."""


def _fk(K, sd):
    Rg, X = {}, {}
    F = len(K.t); I = np.broadcast_to(np.eye(3), (F, 3, 3))
    for j in sd.thu_tu:
        R = K.R.get(j)
        if j == 'hong':
            Rg[j] = I if R is None else R; X[j] = sd.khop[j] + K.H
        else:
            c = sd.cha[j]; X[j] = X[c] + _ap(Rg[c], sd.khop[j] - sd.khop[c]); Rg[j] = Rg[c] if R is None else Rg[c] @ R
    return Rg, X


def _goc_chi(sd, chi):
    """Tên ba khớp, khớp ngọn, xương gốc, trục bản lề gốc của một tay hoặc chân."""
    a, s = chi.split('_'); tay = a == 'tay'
    ten = [f'{k}_{s}' for k in (('vai', 'khuyu', 'co_tay', 'ban_tay') if tay else ('hang', 'goi', 'co_chan', 'mui_chan'))]
    A, B, C = (sd.khop[k] for k in ten[:3]); d = C - A; b = B - A - ((B - A) @ d) / (d @ d) * d
    if tay and sd.loai == 'nguoi':
        p = np.array([0, 1., 0]) if np.linalg.norm(b) < .06 * np.linalg.norm(d) or b[1] > 0 else b
    else:
        p = b if np.linalg.norm(b) > .04 * np.linalg.norm(d) else np.array([0, 1. if tay else -1., 0])
    return ten, (1 if s == 'T' else -1), B - A, C - B, _dv(np.cross(d, p), (1, 0, 0))


def _gap_het(u, v):
    """Góc trong nhỏ nhất ở khuỷu, gối (radian); chân ếch lúc đứng đã gập sẵn thì cho gập hơn."""
    g = math.acos(np.clip(-(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v)), -1, 1)); return min(math.radians(22), .75 * g)


def _hai_xuong(sd, chi, goc, dich, cuc):
    """IK hai xương: gốc, đích cổ tay/cổ chân, hướng khuỷu/gối. Trả quay toàn cục hai xương và phần với không tới (mét)."""
    _, _, u, v, h0 = _goc_chi(sd, chi)
    L1, L2 = np.linalg.norm(u), np.linalg.norm(v); d = dich - goc; r = np.linalg.norm(d, axis=-1); xa = (L1 + L2) * .9985
    e = _dv(d, (0, 0, -1)); m = np.clip(r, math.sqrt(L1 * L1 + L2 * L2 - 2 * L1 * L2 * math.cos(_gap_het(u, v))), xa)
    p = _dv(cuc - (cuc * e).sum(-1, keepdims=True) * e, (0, -1, 0)); h = np.cross(e, p)
    ca = np.clip((L1 * L1 + m * m - L2 * L2) / (2 * L1 * m), -1, 1)[..., None]; sa = np.sqrt(1 - ca * ca)
    d1 = e * ca + p * sa; g = d1 * L1; d2 = _dv(e * m[..., None] - g)
    return _truc(d1, h) @ _truc(u, h0).T, _truc(d2, h) @ _truc(v, h0).T, np.maximum(r - xa, 0)


def _dat_cuc_bo(K, sd, Rg, ten, moi):
    """Ghi quay toàn cục mới của chuỗi khớp thành quay cục bộ, giữ hướng khớp ngọn."""
    for j, R in zip(ten, moi):
        c = sd.cha[j]; K.R[j] = _tv(Rg[c]) @ R; Rg[j] = R


def _sua_chi(K, sd, Rg, X, chi, dich, cuc=None, giu=True):
    """Đưa cổ tay/cổ chân tới đích mới, giữ hướng gập và hướng bàn."""
    ten, s, *_ = _goc_chi(sd, chi)
    if cuc is None:
        cuc = X[ten[1]] - (X[ten[0]] + X[ten[2]]) / 2; e = _dv(X[ten[2]] - X[ten[0]])
        tn = _ap(Rg[ten[0]], np.cross(_goc_chi(sd, chi)[4], _dv(_goc_chi(sd, chi)[2])))        # hướng gập theo xương trên, dùng khi tay chân gần thẳng
        cuc = cuc - (cuc * e).sum(-1, keepdims=True) * e
        cuc = cuc + tn * .02 * (sd.tay if chi[0] == 't' else sd.chan)
    R1, R2, thieu = _hai_xuong(sd, chi, X[ten[0]], dich, cuc); R3 = Rg.get(ten[2])
    _dat_cuc_bo(K, sd, Rg, ten[:3] if giu else ten[:2], (R1, R2, R3))
    tr = _tran(sd, ten[2])
    if giu and tr:                                                            # bàn tay, bàn chân không gập quá tầm
        v = _vecto(K.R[ten[2]]); g = np.linalg.norm(v, axis=1); K.R[ten[2]] = _mu(v * np.minimum(1, np.radians(tr) / np.maximum(g, 1e-6))[:, None]); Rg[ten[2]] = Rg[ten[1]] @ K.R[ten[2]]
    return thieu


def _ban_chan(sd, chi):
    """Mũi và gót tính từ cổ chân lúc đứng; z là mặt đất."""
    ten, *_ = _goc_chi(sd, chi); c = sd.khop[ten[2]]; m = sd.khop.get(ten[3], c + np.array([0, -.18 * sd.chan, 0])) - c
    y = min(m[1] * 1.25, -.05 * sd.chan)
    return np.array([m[0], y, -c[2]]), np.array([0, -.38 * y if sd.loai in ('nguoi', 'chim') else .1 * y, -c[2]])


def _nhom_chi(sd):
    chan = (['chan_T', 'chan_P'] if sd.co_chan else []) + (['tay_T', 'tay_P'] if sd.co_tay and sd.loai == 'bon_chan' else [])
    return chan, (['tay_T', 'tay_P'] if sd.co_tay and sd.loai != 'bon_chan' else [])


def _day_bau(sd, Rg, X):
    """Điểm thấp nhất của thân, đầu ở mỗi khung."""
    if not sd.bau:
        return X['hong'][:, 2] * 0 + 9
    return np.min([(X[j] + _ap(Rg[j], c))[:, 2] - np.linalg.norm(Rg[j][:, 2, :] * r, axis=1) for j, (c, r) in sd.bau.items()], 0)


# ───────────────────────── từ các nhịp ra góc khớp ─────────────────────────
def _giai(nhip, bpm, lap, dai, di, sd, tho, chong):
    loai = sd.loai; giay = bpm / 60.; L, A = sd.don_vi, sd.tay
    F = max(2, int(round(dai / giay * FPS)) + 1); t = np.linspace(0, dai, F); K = _K(); K.t, K.R, K.lap, K.dai, K.bpm = t, {}, lap, dai, bpm
    di = np.array(list(di) + [0, 0, 0], float)[:2]
    ds = []
    for so, (tk, kd) in enumerate(_gop(nhip)):
        if lap and abs(tk - dai) < 1e-6 and so:                               # nhịp cuối trùng nhịp đầu
            kd = {k: v for k, v in kd.items() if k in ('sk',)}
        ds.append([float(tk), _bung(kd, loai)])
    if not ds:
        raise ValueError('Chưa có nhịp nào.')
    if ds[0][0] <= 1e-9 or lap:                                               # phần chưa ghi thì lấy dáng đứng; vòng lặp có ghi ở nhịp sau thì theo nhịp sau
        co = {k for _, kd in ds[1:] for k, v in kd.items() if v is not None} if lap else set()
        ds[0][1] = {**{k: v for k, v in _bung(dict(dang='đứng'), loai).items() if k not in co}, **ds[0][1]}
    if ds[0][0] > 1e-9 and not lap:
        ds.insert(0, [0., _bung(dict(dang='đứng'), loai)])
    if ds[-1][0] > dai + 1e-6:
        raise ValueError(f'Có nhịp {ds[-1][0]:g} nằm ngoài độ dài {dai:g} nhịp.')
    for tk, kd in ds:
        for j in kd.get('khop') or {}:
            if j not in sd.khop and j not in CHA and not j.startswith('phu_'):
                raise ValueError(f'Không có khớp "{j}".' + (f' Ý bạn là: {", ".join(g)}?' if (g := difflib.get_close_matches(j, list(CHA), 3, .5)) else ' Ví dụ: vai_T, khuyu_P, goi_T, dau, duoi_1.'))
        for j in kd.get('mat') or {}:
            if j not in NUT_MAT:
                raise ValueError(f'Không có nút mặt "{j}". Có: {", ".join(NUT_MAT)}.')
    K.cu_chi = any(isinstance(kd.get(c), (str, dict)) and (_doc_tay(kd[c])['ngon'] in _CU_CHI_NGON or _doc_tay(kd[c])['huong'] is not None) for _, kd in ds for c in ('tay_T', 'tay_P')) if sd.co_tay and loai != 'bon_chan' else False
    K.su_kien = [(tk, q) for tk, kd in ds for q in ([kd['sk']] if isinstance(kd.get('sk'), str) else kd.get('sk', []))]
    K.nut = {}
    for tk, kd in ds:
        for n, v in kd.get('mat', {}).items():
            K.nut.setdefault(n, []).append((round(tk, 4), v))
    if lap:
        for n, v in K.nut.items():
            if v[0][0] > 0:
                v.insert(0, (0., v[-1][1]))
            if v[-1][0] < dai:
                v.append((round(dai, 4), v[0][1]))

    def kieu_cua(kd, phan):
        k = kd.get('kieu', 'êm')
        if isinstance(k, dict):
            k = next((v for q, v in k.items() if chuan(q) == chuan(phan) or chuan(phan).startswith(chuan(q) + ' ')), k.get('*', 'êm'))
        r = [chuan(q) for q in re.split(r'[ ,]+', k.strip())]
        for q in r:
            if q not in KIEU:
                raise ValueError(f'Không có kiểu "{q}". Có: êm, đều, bật, dồn, giữ, lên, rơi, đà, nảy.')
        return ' '.join(r)

    def ray(phan, doc, mac, tre=0., cong=None, vong=None):
        """Nối một phần qua các nhịp. doc: giá trị ghi -> hàm khung hoặc số. cong: phần cộng thêm sau mỗi vòng lặp."""
        ks = []
        for tk, kd in ds:
            if kd.get(phan) is not None:
                f = doc(kd[phan]); ks.append((tk, f if callable(f) else _hang_so(f), kieu_cua(kd, phan)))
        return noi_ks(ks or [(0., _hang_so(mac), 'em')], tre, cong, vong)

    def noi_ks(ks, tre=0., cong=None, vong=None):
        if lap and (len(ks) > 1 or cong is not None):
            c = np.zeros(1) if cong is None else np.asarray(cong, float)
            ks = [(tk + q * dai, (lambda ix, f=f, q=q: f(ix) + q * c), k) for q in (-1, 0, 1) for tk, f, k in ks]
        return _noi_muot(ks, t - tre * giay * chong, giay, vong)
    # chỗ đứng, hướng
    ngang = lambda v: np.array([v[0], -v[1]]) * L                               # (trái, trước) -> (x, y) mét
    cho = ray('cho', lambda v: ngang(v), (0, 0), cong=ngang(di))
    cho_dat = cho if any(kd.get('cho') is not None for _, kd in ds) or not lap else np.zeros((F, 2))      # tự đi đều: bàn chân tính trên đất đứng yên
    huong = ray('huong', lambda v: float(v), 0.)[:, 0]
    def tai(tk, x):                                                           # giá trị của một dãy ở nhịp tk
        return np.array([np.interp(tk, t, x[:, i]) for i in range(x.shape[1])]) if x.ndim == 2 else float(np.interp(tk, t, x))
    nhip_chan = [dict(kd) for _, kd in ds]
    quy = sd.co_chan and (np.linalg.norm(sd.khop['goi_T'] - sd.khop['co_chan_T']))
    chi_dat, chi_tay = _nhom_chi(sd)
    dang_quy = {}
    for kd in nhip_chan:                                                      # quỳ, bò: hông cao đúng bằng đùi, hong ghi phần lệch từ đó
        for c in ('chan_T', 'chan_P') if sd.co_chan else ():
            if kd.get(c) is not None:
                dang_quy[c] = _doc_chan(kd[c])['quy']
        kd['_quy'] = any(dang_quy.values())
    def doc_hong(tk_kd):
        v = _doc_hong(tk_kd['hong']).copy()
        if tk_kd.get('_quy') and sd.loai == 'nguoi':
            goc_dui = sd.khop['hang_T'][2] - sd.khop['goi_T'][2]
            v[2] += (goc_dui + sd.r_chan * 1.05 - sd.khop['hang_T'][2]) / L
        return np.array([v[0], -v[1], v[2]]) * L
    ks = [(tk, _hang_so(doc_hong(kd)), kieu_cua(kd, 'hong')) for (tk, _), kd in zip(ds, nhip_chan) if kd.get('hong') is not None]
    hong = noi_ks(ks or [(0., _hang_so(Z3), 'em')], -.0)
    xoay = ray('xoay', lambda v: _doc_goc(v, 'hông'), Z3, -.04)
    if loai == 'bon_chan':                                                    # con thấp, bẹt thì chúi, nghiêng ít hơn để không cạ đất
        tl = L / max(np.linalg.norm(sd.khop['nguc'] - sd.khop['hong']), 1e-6) / .8 if 'nguc' in sd.khop else 1.
        xoay = xoay * np.array([min(1, max(.25, tl)), min(1, max(.2, .55 * L / max(abs(sd.khop['co_chan_T'][0]), 1e-6))), 1.])
    than = ray('than', lambda v: _doc_goc(v, 'thân'), Z3, -.02)
    dau = ray('dau', lambda v: _doc_goc(v, 'đầu'), Z3, .03)
    ap = K.ap = np.clip(ray('ap', lambda v: float(v), 0.)[:, 0], 0, 1)
    if tho:                                                                   # thở nhẹ
        ch = max(1, round(dai / giay / 3.2)) if lap else dai / giay / 3.2
        if not lap or dai / giay > 1.8:
            q = np.sin(2 * np.pi * t / dai * ch)[:, None]; muc = float(tho)
            than = than + q * muc * np.array([-1.3, 0, 0]); dau = dau + q * muc * np.array([.9, 0, 0]); hong = hong + (q - 1) * muc * np.array([0, 0, .004 * L])
    co_co = 'co' in sd.khop
    Rh = _quay(np.stack([0 * huong, 0 * huong, huong], -1))
    # bàn chân trên đất: chỗ đặt, tự nhấc khi đổi chỗ
    chan_ks = {}
    for chi in chi_dat:
        ten, s, *_ = _goc_chi(sd, chi); goc = sd.khop[ten[2]]; ks = []
        for tk, kd in ds:
            if kd.get(chi) is None:
                continue
            c = _doc_chan(kd[chi])
            if c['quy']:
                p = _ban_chan(sd, chi)[0]; e = p - _quay((c['got'], 0, 0)) @ p; cz = goc[2] + e[2] - sd.r_chan        # cổ chân ở ngay sau gối
                c['v'] = c['v'] + np.array([0, -(math.sqrt(max(quy ** 2 - cz ** 2, 0)) - e[1]) / L, 0])
            c['kieu'] = kieu_cua(kd, chi); c['truot'] = kd.get('truot'); c['t'] = tk; ks.append(c)
        # đổi chỗ đứng hoặc hướng mà không ghi chân: chân cũng phải theo
        for tk, kd in ds:
            if (kd.get('cho') is not None or kd.get('huong') is not None) and kd.get(chi) is None and any(c['t'] < tk for c in ks):
                c = dict([c for c in ks if c['t'] < tk][-1]); c.update(t=tk, kieu='em', truot=kd.get('truot')); ks.append(c); ks.sort(key=lambda c: c['t'])
        for c in ks:
            hg = tai(c['t'], huong); R = _quay((0, 0, hg)); v = c['v'] * L
            c['nen'] = R @ np.array([goc[0] + s * v[0], goc[1] - v[1], 0]) + np.array([*tai(c['t'], cho if c['chu'] else cho_dat), v[2]]); c['yaw'] = hg + s * c['xoay']
        chan_ks[chi] = ks
    vong_di = np.array([*ngang(di), 0.]); goc_ks = {c: list(k) for c, k in chan_ks.items()}
    for chi, ks in chan_ks.items():
        if lap and len(ks) > 1:
            c = dict(ks[0]); c.update(t=ks[0]['t'] + dai, nen=c['nen'] + vong_di, _cuoi=True); ks.append(c)
        ra = []; w = .6 * giay
        for a, b in list(zip(ks, ks[1:])):                                    # đang đứng mà nhịp sau còn xa: đứng yên, gần tới mới nhấc
            if a['khung'] == 'dat' and a['nen'][2] < .02 * L and (b['khung'] != 'dat' or b['nen'][2] >= .02 * L) and b['t'] - a['t'] > 1.35 * w and 'deu' not in b['kieu']:
                ks.append(dict(a, t=b['t'] - w, kieu='em'))
        ks.sort(key=lambda c: c['t'])
        for a, b in zip(ks, ks[1:]):
            ra.append(a); xa = np.linalg.norm((b['nen'] - a['nen'])[:2]); g = b['t'] - a['t']; goc_quay = abs(b['yaw'] - a['yaw'])
            nam = a['khung'] == b['khung'] == 'dat' and max(a['nen'][2], b['nen'][2]) < .02 * L and not (a['quy'] and b['quy'])
            if nam and (xa > .04 * L or goc_quay > 12) and not b['truot'] and g > .12 * giay:
                w = min(g, .55 * giay); hai = [c for k2, c in goc_ks.items() if k2 != chi and k2[0] == chi[0]]
                cung = any(abs(p['t'] - a['t']) < 1e-6 and abs(q['t'] - b['t']) < 1e-6 and np.linalg.norm((q['nen'] - p['nen'])[:2]) > .04 * L
                           for k2 in hai for p, q in zip(k2, k2[1:])) and not b.get('_nhay')
                t0, t1 = b['t'] - w, b['t']
                if cung:                                                      # hai chân cùng đổi chỗ thì bước lần lượt
                    t0, t1 = (b['t'] - w, b['t'] - w * .45) if chi[-1] == 'T' else (b['t'] - w * .55, b['t'])
                giua = dict(a, t=(t0 + t1) / 2, kieu='em', nen=(a['nen'] + b['nen']) / 2 + np.array([0, 0, min(.16, .05 + .16 * xa / L) * L]), yaw=(a['yaw'] + b['yaw']) / 2, got=18.)
                if t0 - a['t'] > 1e-3:
                    ra.append(dict(a, t=t0, kieu='em'))
                ra.append(giua)
                if b['t'] - t1 > 1e-3:
                    ra.append(dict(b, t=t1, kieu='em'))
        ra.append(ks[-1])
        chan_ks[chi] = [c for c in ra if not c.get('_cuoi')] if lap and len(ks) > 1 else ra
    # thân: tính, rồi hạ hông cho chân với tới, nâng khi chìm, gập thêm khi tay chưa tới đất
    def than_nguoi(them_cui=0.):
        K.H = np.zeros((F, 3)); K.R['hong'] = Rh @ _quay(xoay + np.array([1., 0, 0]) * np.reshape(them_cui, (-1, 1)))
        for j, g in (('lung', than * .5), ('nguc', than * .5 if 'lung' in sd.khop else than), ('co', dau * .4), ('dau', dau * (.6 if co_co else 1))):
            if j in sd.khop:
                K.R[j] = _quay(g)
        K.H = _ap(Rh, hong) + np.concatenate([cho, np.zeros((F, 1))], 1)
        Rg, X = _fk(K, sd); day = _day_bau(sd, Rg, X)
        if sd.loai == 'nguoi' and sd.co_chan:                                   # mông, đùi khi nằm ngồi
            day = np.minimum(day, X['hang_T'][:, 2] - sd.r_chan)
        nang = np.where(ap > 0, -day * ap, 0); nang = np.maximum(nang, _loc(np.maximum(-day, 0), 1.5, lap))
        K.H[:, 2] += nang
        return _fk(K, sd)

    def giai_chan(chi, Rg, X):
        ten, s, u0, v0, _ = _goc_chi(sd, chi); ks = chan_ks[chi]; mui, got = _ban_chan(sd, chi); goc = sd.khop[ten[2]]
        neo = X[ten[0]]; RH = Rg[sd.cha[ten[0]]]; Lc = np.linalg.norm(u0) + np.linalg.norm(v0); cc = np.array([0, 0, goc[2]])

        def xoay_ban(g, y):                                                   # quay bàn chân quanh mũi hoặc gót
            p = np.where(g[:, None] > 0, mui, got); Ry = _quay(np.stack([0 * y, 0 * y, y], -1)); Rx = _quay(np.stack([g, 0 * g, 0 * g], -1))
            return cc + _ap(Ry, p - _ap(Rx, p)), Ry @ Rx
        nen_ks, co_ks, cuc_ks, w_ks, g_ks, y_ks, goi_ks = [], [], [], [], [], [], []
        for c in ks:
            k, tk = c['kieu'], c['t']; dat = c['khung'] == 'dat'
            if dat:
                n = c['nen']; day = lambda ix, n=n: np.broadcast_to(n, (len(ix), 3)); lech = xoay_ban(np.array([c['got']]), np.array([c['yaw']]))[0][0]
                co = lambda ix, n=n, e=lech: np.broadcast_to(n + e, (len(ix), 3))
            else:
                v = c['v'] * np.array([s, -1, 1]) * (Lc if sd.loai == 'nguoi' else L); co = lambda ix, v=v: neo[ix] + _ap(RH[ix], np.broadcast_to(v, (len(ix), 3))); day = lambda ix, f=co: f(ix) - cc
            cuc = lambda ix, f=co: (lambda d: np.concatenate([_dv(d), np.linalg.norm(d, axis=1, keepdims=True)], 1))(_ap(_tv(RH[ix]), f(ix) - neo[ix]))
            nen_ks.append((tk, day, k)); co_ks.append((tk, co, k)); cuc_ks.append((tk, cuc, k)); w_ks.append((tk, _hang_so(0. if dat else 1.), k.replace('nay', 'em').replace('da', 'em')))
            g_ks.append((tk, _hang_so(c['got']), k)); goi_ks.append((tk, _hang_so(np.array([s, -1, 1]) * (c['goi'] or (.10, 1, 0))), 'em'))
            y_ks.append((tk, _hang_so(c['yaw']), k) if dat else (tk, lambda ix, x=s * c['xoay']: huong[ix][:, None] + x, k))
        T = np.array([c['t'] for c in ks]); TT = np.concatenate([T - dai, T, T + dai]) if lap else T
        loai_k = [c['khung'] == 'dat' for c in ks] * (3 if lap else 1); i = np.clip(np.searchsorted(TT, t + 1e-9, 'right') - 1, 0, len(TT) - 1); j = np.minimum(i + 1, len(TT) - 1)
        da, db = np.array(loai_k)[i], np.array(loai_k)[j]; hai_dat = da & (db | (t <= TT[i] + 1e-9)); hai_hang = ~da & (~db | (i == j))
        c3 = vong_di
        nen = noi_ks(nen_ks, cong=c3); gg = noi_ks(g_ks)[:, 0]; yy = noi_ks(y_ks)[:, 0]; w = np.clip(noi_ks(w_ks)[:, 0], 0, 1); huong_goi = noi_ks(goi_ks)
        e, Rd = xoay_ban(gg, yy); P = nen + e
        # đích tính từ hông thì đã đi theo hông, vòng lặp dời theo hông rồi nên không cộng thêm
        if not hai_dat.all():
            P2 = _noi_vong(co_ks, ks, c3); P = np.where(hai_dat[:, None], P, P2)
            if hai_hang.any():
                def cong(a, b):
                    return _vong_cung(a, b, np.array([0, -.4, 0.]))
                q = noi_ks(cuc_ks, vong=cong); P3 = neo + _ap(RH, _dv(q[:, :3], (0, 0, -1)) * q[:, 3:4]); P = np.where(hai_hang[:, None], P3, P)
        P[:, 2] = np.maximum(P[:, 2], goc[2] * .85)
        l1, l2 = np.linalg.norm(u0), np.linalg.norm(v0); gan = 1.03 * math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(_gap_het(u0, v0))); q = P - neo
        ng = _ap(RH, np.array([s * 1., 0, 0])) * [1, 1, 0]; b1 = (q * ng).sum(1); them = np.where(np.linalg.norm(q, axis=1) < gan, -b1 + np.sqrt(np.maximum(b1 ** 2 + gan ** 2 - (q * q).sum(1), 0)), 0)
        P = P + ng * (them * ~hai_dat * (sd.loai != 'nguoi'))[:, None]                                 # chân dài mà thân thấp: bàn chân dạt ra ngoài chứ không ấn xuống đất
        kd = {'P': P, 'gan': gan, 'g': gg, 'y': yy, 'w': w, 'Rd': Rd, 'hai_dat': hai_dat, 'nen': nen, 'goi': huong_goi, 'neo': neo, 'Lc': Lc, 'ten': ten}
        return kd

    def _noi_vong(ks_, goc_ks, c3):
        ks2 = ks_
        if lap and len(ks_) > 1:                                              # nhịp bám đất phải cộng quãng đường, nhịp treo ở hông thì không
            ks2 = [(tk + q * dai, (lambda ix, f=f, q=q * (g['khung'] == 'dat'): f(ix) + q * c3), k) for q in (-1, 0, 1) for (tk, f, k), g in zip(ks_, goc_ks)]
        return _noi_muot(ks2, t, giay)

    def _vong_cung(a, b, lech):
        """Hai hướng xa nhau thì đi vòng cung, không đâm qua vai."""
        c = np.clip((a[:, :3] * b[:, :3]).sum(1, keepdims=True), -1, 1); g = np.degrees(np.arccos(c)); f = np.clip((g - 40) / 110, 0, 1); f = f * f * (3 - 2 * f)
        m = _dv(a[:, :3] + b[:, :3] + lech * (.4 + g / 180), (0, -1, 0)); return np.concatenate([(m - (a[:, :3] + b[:, :3]) / 2) * f, -.06 * f], 1)
    tay_doc = {c: [(tk, _doc_tay(kd[c]), kieu_cua(kd, c)) for tk, kd in ds if kd.get(c) is not None] or [(0., _doc_tay('buông'), 'em')] for c in chi_tay}
    dat_tay = {}
    for chi, ks in tay_doc.items():
        if not lap:                                                           # tay giữ dáng, chỉ chuyển trong khoảng một giây cuối
            ks += [(b[0] - .95 * giay, a[1], 'em') for a, b in zip(ks, ks[1:]) if b[0] - a[0] > 1.25 * giay and 'deu' not in b[2]]; ks.sort(key=lambda k: k[0])
        s = 1 if chi[-1] == 'T' else -1
        for tk, c, _ in ks:
            if c['khung'] == 'dat':
                hg = tai(tk, huong); v = (c['v'] + c['lech']) * L
                if c.get('duoi_vai'):                                         # bò: lưng dài, lưng ngắn thì tay vẫn đặt dưới vai
                    v[1] += .98 * np.linalg.norm(sd.khop['vai_T'][1:] - sd.khop['hong'][1:]) - .605 * L
                y0 = sd.khop['vai_' + chi[-1]]
                c['nen'] = _quay((0, 0, hg)) @ np.array([y0[0] + s * v[0], y0[1] - v[1], 0]) + np.array([*tai(tk, cho if c['chu'] else cho_dat), v[2] + .05 * A])
        TT = np.array([k[0] for k in ks]); la = np.array([k[1]['khung'] == 'dat' for k in ks]); i = np.clip(np.searchsorted(TT, t + 1e-9, 'right') - 1, 0, len(ks) - 1)
        if lap:
            i = np.where(t < TT[0], len(ks) - 1, i); j = (i + 1) % len(ks)
        else:
            j = np.minimum(i + 1, len(ks) - 1)
        dat_tay[chi] = la[i] & la[j]
    cui = np.zeros(F); Rg, X = than_nguoi()
    if any(d.any() for d in dat_tay.values()):                                # tay chống đất: gập thân thêm cho tới
        for _ in range(6):
            thieu = np.zeros(F); vai_z = np.full(F, -9.)
            for chi, d in dat_tay.items():
                if d.any():
                    nen = noi_ks([(tk, (lambda ix, n=c['nen']: np.broadcast_to(n, (len(ix), 3))) if 'nen' in c else _hang_so(X['vai_' + chi[-1]].mean(0)), k) for tk, c, k in tay_doc[chi]], cong=vong_di)
                    thieu = np.maximum(thieu, np.where(d, np.linalg.norm(nen - X['vai_' + chi[-1]], axis=1) - .985 * A, 0))
                    q = nen - X['vai_' + chi[-1]]; vai_z = np.maximum(vai_z, np.where(d, q[:, 2] + np.sqrt(np.maximum((.965 * A) ** 2 - q[:, 0] ** 2 - q[:, 1] ** 2, 0)), -9))
            nguoc = np.clip((xoay[:, 0] - 95) / 25, 0, 1) * (vai_z > -5)       # đang lộn ngược: giữ góc, đưa cả người lên xuống cho hai tay chống vừa thẳng
            if max((thieu * (nguoc < 1)).max(), np.abs(vai_z * (nguoc > 0)).max()) < .004 * A:
                break
            hong = hong + (_loc(vai_z * nguoc, 1, lap))[:, None] * np.array([0, 0, 1.])
            cui = cui + (1 - nguoc) * np.degrees(_loc(_noi_rong(thieu * (nguoc < 1), 3, lap), 2, lap)) / max(.2, np.linalg.norm(sd.khop['vai_T'] - sd.khop['hong'])) * .9
            cui = np.minimum(cui, 45); Rg, X = than_nguoi(cui)
    if cui.any() and any(c.get('duoi_vai') for ks in tay_doc.values() for _, c, _ in ks):
        dau = dau - np.minimum(cui, 40)[:, None] * np.array([1, 0, 0]) * 1.; Rg, X = than_nguoi(cui)      # thân phải cúi thêm cho tay tới đất thì đầu ngẩng bù, mặt khỏi úp xuống
    ha = np.zeros(F)
    for _ in range(2):                                                        # hông hạ vừa đủ để chân đang đứng không bị kéo dài
        can, nang = np.zeros(F), np.zeros(F)
        for chi in chi_dat:
            c = giai_chan(chi, Rg, X); v = c['neo'] - c['P']; ng = np.linalg.norm(v[:, :2], axis=1); toi = np.sqrt(np.maximum((.992 * c['Lc']) ** 2 - ng ** 2, (.25 * c['Lc']) ** 2))
            if sd.loai != 'nguoi':                                            # chân dài gấp sẵn: thân thấp quá thì nâng lên
                nang = np.maximum(nang, np.where(c['hai_dat'], np.sqrt(np.maximum(c['gan'] ** 2 - ng ** 2, 0)) - v[:, 2], 0))
            can = np.maximum(can, np.where(c['hai_dat'] & (c['nen'][:, 2] < .03 * L), v[:, 2] - toi, 0))
        if nang.max() > 1e-4:
            hong = hong + _loc(_noi_rong(nang, 2, lap), 1.5, lap)[:, None] * np.array([0, 0, 1.]); Rg, X = than_nguoi(cui)
        if can.max() < 1e-4:
            break
        # chỉ hạ khi còn chạm đất; lúc rời đất thì chân co theo
        ha = np.minimum(_loc(_noi_rong(can, 2, lap), 1.2, lap), .5 * L); goc_H = hong.copy(); hong = hong - ha[:, None] * np.array([0, 0, 1.]); Rg, X = than_nguoi(cui)
        del goc_H
    if sd.loai == 'bon_chan' and not lap and xoay[:, 0].min() < -5:                     # chân ngắn ngồi ngửa lưng thì chân trước hụt đất: bớt ngửa cho tới khi bàn chân chạm
        tay_dai = max(abs(X['co_chan_T'][0, 1] - X['co_tay_T'][0, 1]) if 'co_tay_T' in X else 0, .3 * L); dau0 = dau
        for _ in range(8):
            hut = np.zeros(F)
            for chi in chi_dat:
                if chi[:3] == 'tay':
                    c = giai_chan(chi, Rg, X); hut = np.maximum(hut, np.where(c['hai_dat'] & (c['nen'][:, 2] < .03 * L), np.linalg.norm(c['P'] - c['neo'], axis=1) - .995 * c['Lc'], 0))
            if hut.max() < .01 * L:
                break
            cui = np.minimum(cui + np.degrees(_loc(_noi_rong(hut, 2, lap), 1.5, lap) / tay_dai), np.maximum(-xoay[:, 0], 0))
            dau = dau0 - .8 * cui[:, None] * np.array([1, 0, 0]); Rg, X = than_nguoi(cui)
    K.cham = {}
    for chi in chi_dat:
        c = giai_chan(chi, Rg, X); ten = c['ten']; RH = Rg[sd.cha[ten[0]]]; doan = _dv(_ap(_tv(RH), c['P'] - c['neo']), (0, 0, -1))
        g0 = _dv(sd.khop[ten[2]] - sd.khop[ten[0]]); xo = _tu_toi(np.broadcast_to(g0, (F, 3)), doan)
        p0 = np.cross(_goc_chi(sd, chi)[4], g0)                                # hướng gối lúc đứng
        cuc = _ap(RH, _ap(xo, _dv(c['goi']) if sd.loai == 'nguoi' else np.broadcast_to(p0, (F, 3))))
        for _ in range(2):                                                    # bàn chân đang nhấc mà mũi hoặc gót thò xuống đất thì nâng cổ chân
            R1, R2, _ = _hai_xuong(sd, chi, c['neo'], c['P'], cuc)
            Rt = R2 @ _quay(np.stack([c['g'], 0 * c['g'], 0 * c['g']], -1)); R3 = _slerp(c['Rd'], Rt, c['w'])
            thap = np.maximum(0, -np.min([c['P'][:, 2] + _ap(R3, p)[:, 2] for p in _ban_chan(sd, chi)], 0)) * ~c['hai_dat']
            if thap.max() < 1e-4:
                break
            c['P'][:, 2] += thap
        _dat_cuc_bo(K, sd, Rg, ten[:3], (R1, R2, R3))
        if ten[3] in sd.khop:                                                 # ngón chân bẹt xuống đất khi nhấc gót
            K.R[ten[3]] = _quay(np.stack([-np.clip(c['g'], 0, 55) * (1 - c['w']) * (c['nen'][:, 2] < .05 * L), 0 * c['g'], 0 * c['g']], -1))
        dung = np.linalg.norm(np.gradient(c['nen'], axis=0), axis=1) < .006 * L
        K.cham[chi] = c['hai_dat'] & (c['nen'][:, 2] < .012 * L) & dung
    Rg, X = _fk(K, sd)
    for chi in chi_tay:
        _giai_tay(K, sd, chi, tay_doc[chi], dat_tay[chi], Rg, X, noi_ks, _vong_cung, vong_di, giay, Rh)
        c = dat_tay[chi]; K.cham[chi] = c & (np.linalg.norm(np.gradient(K._tay_nen[chi], axis=0), axis=1) < .006 * L) & (K._tay_nen[chi][:, 2] < .08 * A) if c.any() else c
    # cánh, đuôi, tai, vây
    for s, d in (('T', 1), ('P', -1)):
        if f'canh_{s}_1' in sd.khop:
            c = ray('canh_' + s, lambda v: (list(v) + [0, 0])[:3], Z3); c2 = ray('canh_' + s, lambda v: (list(v) + [0, 0])[:3], Z3, .05)
            K.R[f'canh_{s}_1'] = _quay(np.stack([c[:, 2], -d * c[:, 0], 0 * c[:, 0]], -1)); K.R[f'canh_{s}_2'] = _quay(np.stack([.5 * c2[:, 2], -d * c2[:, 1], 0 * c[:, 0]], -1))
        if f'tai_{s}' in sd.khop:
            c = ray('tai', lambda v: float(v), 0.)[:, 0]; K.R[f'tai_{s}'] = _quay(np.stack([0 * c, d * c, 0 * c], -1))
        if f'vay_{s}' in sd.khop:
            c = ray('vay', lambda v: float(v), 0., .02)[:, 0]; K.R[f'vay_{s}'] = _quay(np.stack([0 * c, d * c, 0 * c], -1))
    duoi = sorted(k for k in sd.khop if k.startswith('duoi_'))
    if duoi:
        vt = np.gradient(K.H - np.concatenate([_nen_di(K, vong_di)], 1), axis=0) * FPS / L; vq = np.gradient(np.unwrap(np.radians(huong + xoay[:, 2]))) * FPS
        for i, j in enumerate(duoi):                                          # đuôi trễ dần theo từng đốt
            c = ray('duoi', lambda v: (list(v) + [0, 0])[:3], Z3, .055 * i); n = len(duoi); k = int(round((i + 1) * .05 * FPS))
            tr = (lambda x: np.roll(x[:-1], k)[np.r_[0:F - 1, 0]]) if lap else (lambda x: x[np.maximum(np.arange(F) - k, 0)])
            K.R[j] = _quay(np.stack([c[:, 0] / n + c[:, 2] * (i / n) - np.clip(_loc(tr(vt[:, 2]), 1, lap) * 7, -22, 22), 0 * c[:, 0], -c[:, 1] / n - np.clip(_loc(tr(vq), 1, lap) * 4, -18, 18)], -1))
        for s, d in (('T', 1), ('P', -1)):
            if f'tai_{s}' in K.R:
                g = np.clip(_loc(vt[:, 2], 1, lap) * 6, -18, 18); K.R[f'tai_{s}'] = K.R[f'tai_{s}'] @ _quay(np.stack([0 * g, d * g, 0 * g], -1))
    ten_them = sorted({j for _, kd in ds for j in kd.get('khop', {})})
    for j in ten_them:
        ks = [(tk, _hang_so(kd['khop'][j]), kieu_cua(kd, 'khop')) for tk, kd in ds if j in kd.get('khop', {})]
        if j in sd.khop:
            g = _quay(noi_ks(ks)); K.R[j] = K.R[j] @ g if j in K.R else g
    K.di = np.array([*ngang(di), 0.]) if lap else Z3
    K.H = K.H - _nen_di(K, K.di)
    return K


def _nen_di(K, di):
    return (K.t / K.dai)[:, None] * di if K.lap else np.zeros((len(K.t), 3))


def _tu_toi(a, b):
    """Phép quay ngắn nhất từ hướng a tới hướng b."""
    h = np.cross(a, b); n = np.linalg.norm(h, axis=-1); g = np.arctan2(n, (a * b).sum(-1))
    return _quanh(_dv(h, (1, 0, 0)), g)


def _cuc_khuyu(e, s):
    """Hướng khuỷu tự nhiên theo hướng tay e (trục ngực)."""
    tr, len_, ra = np.clip(-e[:, 1], 0, 1), np.clip(e[:, 2], 0, 1), np.clip(s * e[:, 0], 0, 1)
    return np.stack([s * (.35 + .95 * len_ + .15 * tr), 1.0 * (1 - .85 * len_) * (1 - .55 * tr), -(.08 + .9 * tr) * (1 - .6 * len_) - .12 * ra], -1)


def _giai_tay(K, sd, chi, ks, dat, Rg, X, noi_ks, vong_cung, vong_di, giay, Rh):
    F = len(K.t); s = 1 if chi[-1] == 'T' else -1; ten = _goc_chi(sd, chi)[0]; A = sd.tay; bt = sd.ban_tay
    vai, RN = X[ten[0]], Rg[sd.cha[ten[0]]]; mat = np.array([s, -1, 1.])

    def ban(c):
        """Từ cổ tay tới điểm chạm của bàn tay (trục ngực) khi biết trước hướng ngón và lòng bàn tay."""
        if not c['diem'] or c['huong'] is None or c['long'] is None:
            return np.zeros(3)
        n = _dv(np.array(c['long'], float) * [1, -1, 1]); f = np.array(c['huong'], float) * [1, -1, 1]; f = _dv(f - f @ n * n); B = np.stack([f, np.cross(-n, f), -n], -1); N = _ngon_goc(sd, chi[-1])
        if c['diem'] == 'long' or not N:
            p = np.array([.42 * bt, 0, -.5 * sd.r_tay * (c['diem'] == 'long')])
        else:
            p = _ngon_diem(N, _ngon_quay(N, _dang_ngon(sd, chi[-1], c['ngon'])), c['diem'] if c['diem'] in N else 'giua')
        return B @ p * [s, 1, 1]

    def dich(c):
        k = c['khung']; g = dich0(c); b = ban(c)
        return g if not b.any() else lambda ix: g(ix) - _ap(RN[ix], np.broadcast_to(b, (len(ix), 3)))

    def dich0(c):
        k = c['khung']; lech = c['lech'] * mat * A
        if k == 'vai':
            v = c['v'] * mat * A + lech; return lambda ix: vai[ix] + _ap(RN[ix], np.broadcast_to(v, (len(ix), 3)))
        if k == 'dat':
            return lambda ix: np.broadcast_to(c['nen'], (len(ix), 3))
        if k in CHO_CHAN and sd.co_chan:
            j, d, _ = CHO_CHAN[k]; g = f'goi_{chi[-1]}'; h = f'hang_{chi[-1]}'; tr = _dv(X[g] - X[h]); m = _ap(Rg[h], np.array([0, -1., 0]))
            p = (X[h] + (X[g] - X[h]) * d if j == 'hang' else X[g]) + m * (sd.r_chan * 1.35) - tr * .30 * bt
            return lambda ix: p[ix] + _ap(RN[ix], np.broadcast_to(lech, (len(ix), 3)))
        if k == 'giua' and 'nguc' in sd.bau:                                  # giữa người, trước ngực: (ra ngoài, cách ngực, cao hơn vai) theo bề dài tay
            tam, b = sd.bau['nguc']; g = .5 * (sd.khop['vai_T'] + sd.khop['vai_P']) - sd.khop['nguc']; v = np.array([c['v'][0] * s * A, tam[1] - b[1] - c['v'][1] * A, g[2] + c['v'][2] * A]) + lech
            return lambda ix: X['nguc'][ix] + _ap(RN[ix], np.broadcast_to(v, (len(ix), 3)))
        if k in CHO and CHO[k][0] in sd.bau:
            j, h, bu, _ = CHO[k]; bu = (0, .06, 0) if c['diem'] else bu; tam, r = sd.bau[j]; h = _dv(np.array(h, float)); v = tam + h * mat * r + np.array(bu) * mat * bt + lech
            return lambda ix: X[j][ix] + _ap(Rg[j][ix], np.broadcast_to(v, (len(ix), 3)))
        return lambda ix: vai[ix] + _ap(RN[ix], np.broadcast_to(np.array(TAY['buong'][0]) * mat * A, (len(ix), 3)))
    P_ks = [(tk, dich(c), k) for tk, c, k in ks]
    cuc = lambda f: lambda ix: (lambda d: np.concatenate([_dv(d), np.linalg.norm(d, axis=1, keepdims=True)], 1))(_ap(_tv(RN[ix]), f(ix) - vai[ix]))
    q = noi_ks([(tk, cuc(f), k) for tk, f, k in P_ks], vong=lambda a, b: vong_cung(a, b, np.array([s * .45, -.75, 0])))
    P = vai + _ap(RN, _dv(q[:, :3], (0, 0, -1)) * np.minimum(q[:, 3:4], A * .998))
    K.__dict__.setdefault('_tay_nen', {})
    if dat.any():
        nen = noi_ks([(tk, f, k) for (tk, f, k), (_, c, _) in zip(P_ks, ks)], cong=vong_di) if all(c['khung'] == 'dat' for _, c, _ in ks) else \
            noi_ks([(tk, f if c['khung'] == 'dat' else _hang_so(next(d['nen'] for _, d, _ in ks if 'nen' in d)), k) for (tk, f, k), (_, c, _) in zip(P_ks, ks)])
        P = np.where(dat[:, None], nen, P); K._tay_nen[chi] = nen
    P[:, 2] = np.maximum(P[:, 2], .05 * A)
    cd = np.clip(noi_ks([(tk, _hang_so(float(CHO.get(c['khung'], ' ')[0] == 'dau')), 'em') for tk, c, _ in ks])[:, 0], 0, 1)      # tay đang đặt lên đầu, mặt
    P = _tranh_than(K, sd, chi, P, Rg, X, cd)
    e = _dv(_ap(_tv(RN), P - vai), (0, 0, -1)); tn = _cuc_khuyu(e, s)
    kh = noi_ks([(tk, _hang_so(np.append(np.array(c['khuyu'] or (0, 0, 0)) * mat * 1.6, 0 if c['khuyu'] is None else 1)), k.replace('nay', '').replace('da', '').strip() or 'em') for tk, c, k in ks])
    cu = _ap(RN, tn * (1 - np.clip(kh[:, 3:], 0, 1)) + kh[:, :3])
    R1, R2 = _xoay_khuyu(K, sd, chi, vai, P, cu, Rg, X)
    # bàn tay
    lg = noi_ks([(tk, _hang_so(np.append(np.array(c['long'] or (0, 0, 0), float) * mat, 0 if c['long'] is None else 1)), k.replace('nay', '').replace('da', '').strip() or 'em') for tk, c, k in ks])
    w = np.clip(lg[:, 3:], 0, 1); f0 = _ap(R2, np.array([s, 0., 0])); n0 = _ap(R2, np.array([0, 0, -1.])); khung = np.where(dat[:, None, None], Rh, RN)
    n = _dv(_ap(khung, lg[:, :3]) + n0 * (1 - w), (0, 0, -1)); do = (f0 * n).sum(1, keepdims=True)
    du = _ap(khung, np.array([0, -.75, .65])); du = du - (du * n).sum(1, keepdims=True) * n
    f = _dv(f0 - do * n + du * .9 * np.clip(np.abs(do) - .35, 0, 1), (0, -1, 0)); goc = np.arccos(np.clip((f * f0).sum(1), -1, 1))
    f = _ap(_mu(_vecto(_tu_toi(f0, f)) * np.minimum(1, np.radians(78) / np.maximum(goc, 1e-6))[:, None]), f0); n = _dv(n - (n * f).sum(1, keepdims=True) * f)
    X3 = np.stack([f * s, np.cross(-n, f * s), -n], -1)
    hg = noi_ks([(tk, _hang_so(np.append(np.array(c['huong'] if c['huong'] is not None else (0, 0, 0), float) * mat, 0 if c['huong'] is None else 1)), k.replace('nay', '').replace('da', '').strip() or 'em') for tk, c, k in ks]); co_h = np.clip(hg[:, 3], 0, 1)
    if co_h.any():                                                            # hướng ngón tay đặt riêng
        f1 = _ap(khung, hg[:, :3]); n1 = _dv(_ap(khung, lg[:, :3]) + n0 * (1 - w), (0, 0, -1)); f1 = _dv(f1 - (f1 * n1).sum(1, keepdims=True) * n1, (0, -1, 0))
        g1 = np.arccos(np.clip((f1 * f0).sum(1), -1, 1)); k1 = np.minimum(1, np.radians(88) / np.maximum(g1, 1e-6)); X4 = np.stack([f1 * s, np.cross(-n1, f1 * s), -n1], -1)
        X4 = _mu(_vecto(_tu_toi(f0, f1)) * (k1 - 1)[:, None]) @ X4; X3 = _slerp(X3, X4, co_h)
    vt = _ap(_tv(RN), P - vai); v = np.gradient(vt, axis=0) * FPS / A; v = _loc(v, 1.2, K.lap)                  # cổ tay trễ theo hướng vung
    lui = np.clip((_ap(RN, v) * n).sum(1) * 7, -26, 26) * np.where(dat, 0, 1) * (1 - .7 * co_h); truc = np.cross(n, f); X3 = _quanh(truc, np.radians(lui)) @ X3
    cb = _tv(R2) @ X3; xo = np.clip(2 * np.arctan2(cb[:, 2, 1] - cb[:, 1, 2], 1 + np.trace(cb, axis1=1, axis2=2)), -np.pi * .6, np.pi * .6)
    R2b = R2 @ _quay(np.stack([np.degrees(xo) * .72, 0 * xo, 0 * xo], -1))
    _dat_cuc_bo(K, sd, Rg, ten[:3], (R1, R2b, X3))
    X[ten[1]] = vai + _ap(R1, sd.khop[ten[1]] - sd.khop[ten[0]]); X[ten[2]] = X[ten[1]] + _ap(R2b, sd.khop[ten[2]] - sd.khop[ten[1]])
    ng = noi_ks([(tk, _hang_so(_dang_ngon(sd, chi[-1], c['ngon'])), k.replace('nay', '').replace('da', '').strip() or 'em') for tk, c, k in ks])
    N = _ngon_goc(sd, chi[-1])
    if N:
        co = {a: (np.empty((F, 3, 3)), np.empty((F, 3, 3))) for a in N}; M = np.diag([float(s), 1, 1])
        _, dau, nguoc = np.unique(np.round(ng, 4), axis=0, return_index=True, return_inverse=True); nguoc = nguoc.reshape(-1)
        for i, f_ in enumerate(dau):
            for a, (q1, q2) in _ngon_quay(N, ng[f_]).items():
                co[a][0][nguoc == i], co[a][1][nguoc == i] = M @ q1 @ M, M @ q2 @ M
        for a, q in co.items():
            for d in (1, 2):
                if f'ngon_{a}_{chi[-1]}_{d}' in sd.khop:
                    K.R[f'ngon_{a}_{chi[-1]}_{d}'] = q[d - 1]


# ───────────────────────── ngón tay ─────────────────────────
def _ngon_co(sd, s):
    return [a for a in _NGON if f'ngon_{a}_{s}_1' in sd.khop]


def _ngon_goc(sd, s):
    """Hình ngón tay lúc gốc, tính từ cổ tay, quy về tay trái: {ngón: (gốc, đốt giữa, đầu ngón)}."""
    m = np.array([1. if s == 'T' else -1., 1, 1]); g = sd.khop['co_tay_' + s]; ra = {}
    for a in _ngon_co(sd, s):
        p = (sd.khop[f'ngon_{a}_{s}_1'] - g) * m; q = sd.khop.get(f'ngon_{a}_{s}_2'); q = (q - g) * m if q is not None else p + [.1 * sd.ban_tay, 0, 0]
        d = getattr(sd, 'dau_ngon', {}).get(f'{a}_{s}'); ra[a] = (p, q, (d - g) * m if d is not None else q + (q - p) * 1.0)
    return ra


def _ngon_quay(N, v):
    """13 số -> {ngón: (quay đốt gốc, quay đốt ngọn)} cho tay trái, hình ngón N."""
    ra = {}
    for a, (p, q, e) in N.items():
        if a == 'cai':
            d0, d = _dv(q - p), _dv(np.array([v[0], -v[1], -v[2]], float)); R1 = _tu_toi(d0, d); k = np.cross(d, _dv(np.array([.25, .9, -.35]))); d2 = _tv(R1) @ _dv(k)     # đốt ngọn gập về phía lòng bàn tay
            ra[a] = (R1, _quanh(d2, np.radians(v[3])))
        else:
            i = _NGON.index(a) - 1; x = (i - 1.5) * v[12] * (1 if 'nhan' in N else 1.1)
            ra[a] = (_quay((0, v[4 + 2 * i], x * 1.) if abs(v[4 + 2 * i]) < 40 else (0, v[4 + 2 * i], x * .15)), _quay((0, v[5 + 2 * i], 0)))
    return ra


def _ngon_diem(N, Q, a, u=1.):
    """Chỗ trên đốt ngọn ngón a (u = 1 là đầu ngón), tính từ cổ tay."""
    p, q, e = N[a]; R1, R2 = Q[a]; return p + R1 @ (q - p) + R1 @ R2 @ ((e - q) * u)


def _dang_ngon(sd, s, ten):
    """Dáng ngón theo đúng bàn tay của nhân vật. Dáng cần chạm ngón thì giải cho ngón cái tới ngón trỏ. Trả 13 số."""
    if not isinstance(ten, str):
        v = tuple(float(x) for x in ten)
        if len(v) == 13:
            return np.array(v)
        c, t, g, u, x = v; k = np.clip(c / 50, 0, 1); cai = np.array(_CAI['mo']) * (1 - k) + np.array(_CAI['de']) * k
        return np.array([*cai, t, t * 1.05, g, g * 1.05, (g + u) / 2, (g + u) / 2 * 1.05, u, u * 1.05, x])
    kho = sd.__dict__.setdefault('_kho_ngon', {})
    if (s, ten) in kho:
        return kho[s, ten]
    v = np.array(NGON[ten], float); co = _ngon_co(sd, s); can = NGON_CAN.get(ten, '').split()
    if co and any(a not in co for a in can) or (can and not co):
        raise ValueError(f'Bàn tay nhân vật này {"chỉ có ngón " + ", ".join(_TEN_NGON[a] for a in co) if co else "không có ngón rời"} nên không làm được dáng "{_co_dau().get(ten, ten)}" (cần ngón {", ".join(_TEN_NGON[a] for a in can)}).')
    if co and 'nhan' not in co and ten == 'ba ngon':                           # thú bốn ngón: ba ngón là trỏ, giữa, út
        v[10:12] = v[4:6]
    if co and 'nhan' not in co and ten == 'bon ngon':                          # bốn ngón là cả bàn tay, kể cả ngón cái
        v = np.array(NGON['xoe'], float)
    if co and ten in CHAM_NGON and {'cai', 'tro'} <= set(co):
        N = _ngon_goc(sd, s); day = .11 * np.linalg.norm(N['tro'][2] - N['tro'][0]) * 2; cheo = CHAM_NGON[ten] == 'cheo'; x0 = np.r_[v[:6]]; x = x0.copy()
        do = np.array([1, 1, 1, .016, .014, .014])

        def sai(x):
            w = v.copy(); w[:6] = x; Q = _ngon_quay(N, w); L = np.linalg.norm(N['tro'][2] - N['tro'][0])
            c, t = _ngon_diem(N, Q, 'cai', .62 if cheo else .86), _ngon_diem(N, Q, 'tro', .62 if cheo else .86); d = (c - t) / L; e = np.linalg.norm(d)
            them = [(d[1] * 2.)] if not cheo else []                          # ok: hai đầu ngón chụm cùng một mặt phẳng
            return np.r_[d * (1 - min(1., day / L / max(e, 1e-6))) * 6, them, (x - x0) * do * .35]
        for _ in range(30):
            f = sai(x); J = np.stack([(sai(x + h) - f) / h.max() for h in np.diag([1e-3, 1e-3, 1e-3, .05, .05, .05])], 1); dx = np.linalg.lstsq(J.T @ J + 1e-3 * np.diag(do ** 2), -J.T @ f, rcond=None)[0]; x = x + np.clip(dx, -np.array([.3, .3, .3, 15, 15, 15]), np.array([.3, .3, .3, 15, 15, 15]))
            x[3:] = np.clip(x[3:], [-5, 5, 5], [75, 88, 100])
        v[:6] = x
    kho[s, ten] = v; return v


_TEN_NGON = {'cai': 'cái', 'tro': 'trỏ', 'giua': 'giữa', 'nhan': 'áp út', 'ut': 'út'}


# ───────────────────────── tránh xuyên thân ─────────────────────────
def _sau(sd, Rg, X, p, r, bo=()):
    """Độ lún (mét) của quả cầu tâm p bán kính r vào thân, đầu; > 0 là lún."""
    d = np.full(p.shape[0], -9.)
    for j, (c, b) in sd.bau.items():
        if j in bo:
            continue
        q = _ap(_tv(Rg[j]), p - X[j]) - c; bb = b + r; d = np.maximum(d, (1 - np.linalg.norm(q / bb, axis=1)) * bb.min())
    return d


def _tranh_than(K, sd, chi, P, Rg, X, cham_dau=0.):
    """Đẩy cổ tay ra khỏi thân và đầu."""
    r = sd.r_tay * .55
    if 'dau' in sd.bau:                                                       # đầu to, tay ngắn: giơ tay thì xoè ra hai bên đầu thay vì chui vào đầu
        s = 1 if chi[-1] == 'T' else -1; vai = X['vai_' + chi[-1]]; R0 = Rg[sd.cha['vai_' + chi[-1]]]; q = _ap(_tv(R0), P - vai); G = np.radians(np.arange(0, 121, 8.)); D = []
        bo = tuple(j for j in sd.bau if j != 'dau')
        for g in G:
            v = _ap(R0, q @ _quay((0, s * math.degrees(g), 0)).T); D.append(np.max([_sau(sd, Rg, X, vai + v * k, sd.r_tay * .8, bo) for k in (.55, .8, 1.)], 0))
        D = np.array(D); on = D < .3 * sd.r_tay; i = np.where(on.any(0), on.argmax(0), D.argmin(0)); i = np.where((q[:, 2] > .1 * sd.tay), i, 0)
        if i.any():
            g = _loc(_noi_rong(G[i], 2, K.lap), 2., K.lap) * (1 - cham_dau); P = vai + _ap(R0, _ap(_quay(np.stack([0 * g, s * np.degrees(g), 0 * g], -1)), q))
    for _ in range(2):
        for j, (c, b) in sd.bau.items():
            q = _ap(_tv(Rg[j]), P - X[j]) - c; k = np.linalg.norm(q / (b + r), axis=1, keepdims=True)
            day = _ap(Rg[j], q * (1 / np.maximum(k, .25) - 1)) * (k < 1)
            if np.any(day):
                P = P + np.where(k < 1, np.maximum(1, 0) * day, 0) * 1.0
    return P


_GOC_XOAY = np.radians(np.arange(-105, 106, 15.))


def _xoay_khuyu(K, sd, chi, vai, P, cu, Rg, X):
    """Chọn góc xoay khuỷu ít lún nhất, êm theo thời gian (quy hoạch động)."""
    e = _dv(P - vai, (0, 0, -1)); u, v = _goc_chi(sd, chi)[2:4]; gia = []
    for g in _GOC_XOAY:
        R1, R2, _ = _hai_xuong(sd, chi, vai, P, _ap(_quanh(e, np.full(len(P), g)), cu)); kh = vai + _ap(R1, u); q = np.zeros(len(P))
        for p, r, bo in ((kh, .8, ('nguc',) if False else ()), (vai + _ap(R1, u * .6), .45, ()), (kh + _ap(R2, v * .5), .75, ())):
            q = np.maximum(q, _sau(sd, Rg, X, p, sd.r_tay * r, bo))
        q = np.maximum(q, sd.r_tay * .8 - kh[:, 2]); gia.append((np.maximum(q, 0) / sd.r_tay * 6) ** 2 + 1.1 * g * g)
    C = np.stack(gia, 1); n = len(_GOC_XOAY); ph = (_GOC_XOAY[:, None] - _GOC_XOAY[None]) ** 2 * 60
    if not (C.min(1) < C[:, n // 2] - 1e-9).any():
        g = np.zeros(len(P))
    else:
        CC = np.concatenate([C, C[1:]]) if K.lap else C; tong = CC[0]; lui = []
        for c in CC[1:]:
            m = tong[None] + ph; b = m.argmin(1); lui.append(b); tong = m[np.arange(n), b] + c
        i = int(tong.argmin()); d = [i]
        for b in reversed(lui):
            i = b[i]; d.append(i)
        d = np.array(d[::-1])
        if K.lap:
            F = len(C); d = np.r_[d[F - 1:F - 1 + F // 2 + 1], d[F // 2 + 1:F]]; d[-1] = d[0]
        g = _loc(_GOC_XOAY[d], 1.8, K.lap)
    return _hai_xuong(sd, chi, vai, P, _ap(_quanh(e, g), cu))[:2]


# ───────────────────────── vào ra đúng hợp đồng ─────────────────────────
def _doan(b, t):
    """Dãy đúng/sai -> [(từ, tới)] nhịp, bỏ đoạn ngắn hơn hai khung."""
    d = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0])); return [(float(t[i]), float(t[j - 1])) for i, j in zip(d[::2], d[1::2]) if j - i > 2]


def _xuat(K, sd, ten):
    g = {j: np.round(_goc(R), 3) for j, R in K.R.items()}
    bo = [j for j in g if np.abs(g[j]).max() < .02 and j != 'hong']
    H = np.round(K.H / sd.chan, 5); ten_j = [j for j in g if j not in bo]
    return dict(ten=ten, bpm=K.bpm, lap=bool(K.lap), dai=K.dai, than=sd.loai, di=tuple(float(round(x, 5)) for x in K.di / sd.chan),
                moc=[(round(float(t), 5), {j: tuple(g[j][i].tolist()) for j in ten_j}, tuple(H[i].tolist())) for i, t in enumerate(K.t)], **({'ap': [round(float(x), 3) for x in K.ap]} if getattr(K, 'ap', None) is not None and K.ap.any() else {}),      # ap: lúc nào thân nằm, ngồi bệt trên đất
               
                cham=[(c, round(a, 4), round(b, 4)) for c, v in K.cham.items() for a, b in _doan(v, K.t)],
                nut={k: list(v) for k, v in K.nut.items()}, su_kien=list(K.su_kien), **({'tua': True} if getattr(K, 'tua', False) else {}), **({'cu_chi': True} if getattr(K, 'cu_chi', False) else {}))


def _nhap(dt, sd, fps=FPS):
    """Đọc động tác bất kỳ đúng hợp đồng (mốc dày hay thưa) thành từng khung."""
    K = _K(); K.tua = dt.get('tua', False); K.cu_chi = dt.get('cu_chi', False); K.bpm, K.lap, K.dai = float(dt['bpm']), bool(dt.get('lap')), float(dt['dai'])
    F = max(2, int(round(K.dai * 60 / K.bpm * fps)) + 1); K.t = np.linspace(0, K.dai, F); moc = sorted(dt['moc'], key=lambda m: m[0]); K.R = {}

    def ray(ks):
        if K.lap and len(ks) > 1:
            if ks[-1][0] >= K.dai - 1e-6:
                ks = ks[:-1] if ks[0][0] < 1e-6 else ks
            a, b = np.array(ks[0][1], float), None; ks = [(t + q * K.dai, v) for q in (-1, 0, 1) for t, v in ks]
            del a, b
        day = len(ks) > 3 and np.median(np.diff([t for t, _ in ks])) * 60 / K.bpm < 1.6 / 24
        if day:
            T = np.array([t for t, _ in ks]); V = np.array([v for _, v in ks], float); return np.stack([np.interp(K.t, T, V[:, i]) for i in range(3)], 1)
        return _noi_muot([(t, _hang_so(v), 'em') for t, v in ks], K.t, K.bpm / 60)
    for j in {j for m in moc for j in m[1]}:
        if j in sd.khop:
            ks = [(m[0], m[1][j]) for m in moc if j in m[1]]; V = np.array([v for _, v in ks], float)
            if K.lap and len(ks) > 2 and np.abs(V[-1] - V[0]).max() > 180:      # góc liền mạch qua 360 trong vòng lặp
                K.R[j] = _quay(np.stack([np.interp(K.t, [t for t, _ in ks], V[:, i]) for i in range(3)], 1))
            else:
                K.R[j] = _quay(ray(ks))
    K.H = ray([(m[0], m[2] if len(m) > 2 and m[2] is not None else (0, 0, 0)) for m in moc]) * sd.chan
    K.di = np.array(list(dt.get('di', (0, 0, 0))) + [0, 0, 0], float)[:3] * sd.chan; K.nut = dt.get('nut', {}); K.su_kien = dt.get('su_kien', [])
    K.cham = {}
    for c, a, b in dt.get('cham', []):
        q = _ten_chi(c, sd)
        if q:
            m = (K.t >= a - 1e-6) & (K.t <= b + 1e-6)
            if K.lap:
                m |= K.t <= b - K.dai + 1e-6
            K.cham[q] = K.cham.get(q, np.zeros(F, bool)) | m
    return K


def _ten_chi(c, sd):
    m = re.fullmatch(r'(chan|tay|ban_chan|ban_tay|co_chan|co_tay|mui_chan)_([TP])', str(c))
    if not m:
        return None
    q = ('tay_' if 'tay' in m[1] else 'chan_') + m[2]
    return q if _goc_co(sd, q) else None


def _goc_co(sd, q):
    return sd.co_tay if q[0] == 't' else sd.co_chan


def lam(ten, nhip, bpm=100, lap=False, dai=None, di=(0, 0), so_do=None, than=None, tho=True, chong=1., tua=False, sua=True):
    """Động tác tự đặt từ danh sách nhịp. Xem đầu tệp. di=(ngang, trước) bề dài chân mỗi vòng, chỉ cho động tác lặp:
    thân tự đi đều (hong chỉ ghi phần lệch), bàn chân ghi bằng số là chỗ thật trên đất: đứng yên thì ghi cùng một số; ghi bằng chữ thì tính từ chỗ thân đang tới.
    tua=True: đang tựa, đẩy, kéo, bám vật khác nên không xét thăng bằng."""
    sd = do_than(so_do, than) if not isinstance(so_do, SoDo) else so_do
    if not nhip:
        raise ValueError('Chưa có nhịp nào.')
    if dai is None:
        dai = max(t for t, _ in nhip) + (0 if not lap else 0)
        if dai <= 0:
            dai = 4
    K = _giai(nhip, float(bpm), bool(lap), float(dai), di, sd, tho, chong)
    K.tua = bool(tua)
    if sua:
        _sua(K, sd)
    return _xuat(K, sd, ten)


# ───────────────────────── phép ghép trên danh sách nhịp ─────────────────────────
_LAT_CHU = {'trai': 'phải', 'phai': 'trái'}


def _guong_1(kd):
    r = {}
    for k, v in kd.items():
        q = k[:-1] + {'T': 'P', 'P': 'T'}[k[-1]] if k.endswith(('_T', '_P')) else k
        if k == 'dang' and v:
            d = {a: b for a, b in v.items()} if isinstance(v, dict) else None
            r['dang'] = d or v; r['_guong_dang'] = True; continue
        if k in ('xoay', 'than', 'dau'):
            v = (_doc_goc(v, k) * [1, -1, -1]).tolist()
        elif k == 'hong':
            v = (_doc_hong(v) * [-1, 1, 1]).tolist()
        elif k == 'cho':
            v = (-v[0], v[1])
        elif k == 'huong':
            v = -v
        elif k == 'duoi':
            v = (list(v) + [0, 0])[:3]; v[1] = -v[1]
        elif k == 'khop':
            v = {re.sub(r'_([TP])(?=_|$)', lambda m: '_' + {'T': 'P', 'P': 'T'}[m[1]], j): (g[0], -g[1], -g[2]) for j, g in v.items()}
        elif k == 'mat':
            v = {j: -g if j == 'nhin_x' else g for j, g in v.items()}
        elif k == 'kieu' and isinstance(v, dict):
            v = {(j[:-1] + {'T': 'P', 'P': 'T'}[j[-1]] if j.endswith(('_T', '_P')) else j): g for j, g in v.items()}
        r[q] = v
    return r


def guong(nhip, loai='nguoi'):
    """Soi gương trái phải."""
    ra = []
    for t, kd in nhip:
        d = _bung(kd, loai) if kd.get('dang') else kd
        d = {**d, **{k: v for k, v in kd.items() if k in ('tay', 'chan', 'canh') and not kd.get('dang')}}
        r = _guong_1(d); r.pop('_guong_dang', None); ra.append((t, r))
    return ra


def dich(nhip, t):
    return [(a + t, k) for a, k in nhip]


def nhanh(nhip, k):
    """k = 2 là nhanh gấp đôi (nhịp ngắn còn một nửa)."""
    return [(a / k, q) for a, q in nhip]


def lap_lai(nhip, dai, n):
    return [(a + i * dai, k) for i in range(n) for a, k in nhip if a < dai - 1e-6 or i == n - 1]


def chong(nen, lop):
    """Chồng lớp: phần nào có trong lop thì theo lop, phần còn lại theo nền. Ví dụ vừa đi vừa vẫy: chong(nhịp đi, nhịp tay vẫy)."""
    def mo(kd):
        r = {}
        for k, v in kd.items():
            r.update({k + '_T': v, k + '_P': v} if k in ('tay', 'chan', 'canh') else {k: v})
        return r
    lop = [(t, mo(k)) for t, k in lop]; co = {k for _, kd in lop for k in kd if k not in ('kieu', 'sk', 'mat')}; ra = {}
    for t, kd in nen:
        d = _bung(kd, 'nguoi') if kd.get('dang') else mo(kd); ra[round(t, 5)] = {k: v for k, v in d.items() if k not in co}
    for t, kd in lop:
        t = round(t, 5); cu = ra.get(t, {}); k0, k1 = cu.get('kieu'), kd.get('kieu')
        ra[t] = {**cu, **{k: v for k, v in kd.items() if k != 'kieu'}}
        if k1 or k0:
            r = dict(k0) if isinstance(k0, dict) else ({'*': k0} if k0 else {})
            r.update(k1 if isinstance(k1, dict) else {p: k1 for p in kd if k1 and p in co}); ra[t]['kieu'] = r
    return sorted(ra.items())


def noi_nhip(ds, cach=.5):
    """Ghép nhiều đoạn [(nhip, dài), ...] thành một danh sách nhịp liền, cách nhau `cach` nhịp để chuyển êm. Trả (nhip, tổng dài)."""
    ra, t0 = [], 0.
    for nhip, dai in ds:
        ra += dich(nhip, t0); t0 += dai + cach
    return ra, t0 - cach


# ───────────────────────── phép ghép trên động tác đã xong ─────────────────────────
def _tron_K(A, B, w):
    F = len(A.t); I = np.broadcast_to(np.eye(3), (F, 3, 3)); w = np.broadcast_to(w, F)
    return {j: _slerp(A.R.get(j, I), B.R.get(j, I), w) for j in sorted(set(A.R) | set(B.R))}


def tron(a, b, ti_le=.5, so_do=None):
    """Trộn hai động tác, ti_le = phần của b. Hai động tác lặp được co về cùng số nhịp của a (nên chọn cùng kiểu bước)."""
    sd = do_than(so_do, a.get('than')); b = dict(b); k = a['dai'] / b['dai']
    b.update(bpm=a['bpm'], dai=a['dai'], moc=[(m[0] * k, *m[1:]) for m in b['moc']], cham=[(c, x * k, y * k) for c, x, y in b['cham']])
    A, B = _nhap(a, sd), _nhap(b, sd); A.R = _tron_K(A, B, ti_le); A.H = A.H * (1 - ti_le) + B.H * ti_le; A.di = A.di * (1 - ti_le) + B.di * ti_le
    if ti_le > .5:
        A.nut, A.su_kien = B.nut, B.su_kien
    A.cham = {c: A.cham.get(c, np.zeros(len(A.t), bool)) & B.cham.get(c, np.zeros(len(A.t), bool)) for c in A.cham}
    _sua(A, sd); return _xuat(A, sd, f"{a['ten']} + {b['ten']}")


def noi(a, b, cach=.5, so_do=None, vong_a=1, vong_b=1):
    """Nối êm hai động tác đã xong thành một động tác không lặp; `cach` nhịp để chuyển. Động tác lặp thì chạy vong_a, vong_b vòng."""
    sd = do_than(so_do, a.get('than')); r = _K(); ds = []
    for d, n in ((a, vong_a), (b, vong_b)):
        k = a['bpm'] / d['bpm']; d = dict(d, bpm=a['bpm'], dai=d['dai'] * k, moc=[(m[0] * k, *m[1:]) for m in d['moc']], cham=[(c, x * k, y * k) for c, x, y in d['cham']],
                                          nut={q: [(t * k, v) for t, v in s] for q, s in d['nut'].items()}, su_kien=[(t * k, s) for t, s in d.get('su_kien', [])])
        K = _nhap(d, sd); n = n if K.lap else 1; F = len(K.t); ix = np.r_[[i for v in range(n) for i in range(F - 1)], F - 1].astype(int); vg = np.r_[np.repeat(np.arange(n), F - 1), n - 1]
        q = _K(); q.R = {j: R[ix] for j, R in K.R.items()}; q.H = K.H[ix] + (K.t[ix] / K.dai + vg)[:, None] * K.di if K.lap else K.H[ix]
        q.cham = {c: v[ix] for c, v in K.cham.items()}; q.t = K.t[ix] + vg * K.dai; q.dai = K.dai * n
        q.nut = {s: [(t + v * K.dai, x) for v in range(n) for t, x in p] for s, p in K.nut.items()}; q.sk = [(t + v * K.dai, s) for v in range(n) for t, s in K.su_kien]; ds.append(q)
    A, B = ds; g = max(1, int(round(cach * 60 / a['bpm'] * FPS))); n1, n2 = len(A.t), len(B.t); F = n1 + g - 1 + n2
    r.bpm, r.lap, r.dai = a['bpm'], False, (F - 1) / FPS * a['bpm'] / 60; r.t = np.linspace(0, r.dai, F); r.di = Z3; r.tua = bool(a.get('tua') or b.get('tua')); r.cu_chi = bool(a.get('cu_chi') or b.get('cu_chi'))
    B.H = B.H + (A.H[-1] - B.H[0]) * [1, 1, 0]
    u = np.arange(1, g) / g; w = u * u * (3 - 2 * u); I = np.eye(3)[None]
    r.R = {}
    for j in sorted(set(A.R) | set(B.R)):
        ra, rb = A.R.get(j, np.repeat(I, n1, 0)), B.R.get(j, np.repeat(I, n2, 0))
        va, vb = _vecto(_tv(ra[-2]) @ ra[-1]) if n1 > 1 else Z3, _vecto(_tv(rb[0]) @ rb[1]) if n2 > 1 else Z3      # theo đà rồi mới sang
        tr = np.arange(1, g)[:, None]; ex = np.repeat(ra[-1:], g - 1, 0) @ _mu(va * 4 * (1 - np.exp(-tr / 4))); ev = np.repeat(rb[:1], g - 1, 0) @ _mu(-vb * 4 * (1 - np.exp(-(g - tr) / 4)))
        r.R[j] = np.concatenate([ra, _slerp(ex, ev, w), rb])
    r.H = np.concatenate([A.H, A.H[-1] * (1 - w[:, None]) + B.H[0] * w[:, None], B.H]); s = r.t[n1 + g - 1]
    r.cham = {c: np.r_[A.cham.get(c, np.zeros(n1, bool)), np.zeros(g - 1, bool), B.cham.get(c, np.zeros(n2, bool))] for c in set(A.cham) | set(B.cham)}
    _buoc_chuyen(r, sd, n1, g, A, B)
    r.nut = {k: A.nut.get(k, []) + [(t + s, v) for t, v in B.nut.get(k, [])] for k in set(A.nut) | set(B.nut)}; r.su_kien = A.sk + [(t + s, v) for t, v in B.sk]
    _sua(r, sd); return _xuat(r, sd, f"{a['ten']}, {b['ten']}")


def _buoc_chuyen(r, sd, n1, g, A, B):
    """Trong đoạn chuyển: chân đang đứng thì đứng yên nếu chỗ mới gần, xa thì nhấc sang, lần lượt từng chân."""
    if g < 3:
        return
    Rg, X = _fk(r, sd); a, b = n1 - 1, n1 + g - 1; u = (np.arange(a + 1, b) - a) / g
    for chi in _nhom_chi(sd)[0]:
        if not (r.cham.get(chi) is not None and r.cham[chi][a] and r.cham[chi][b]):
            continue
        q = _goc_chi(sd, chi)[0][2]; pa, pb = X[q][a], X[q][b]; xa = np.linalg.norm((pb - pa)[:2])
        v = np.clip(u * 2 - (0 if chi[-1] == 'T' else 1), 0, 1); v = v * v * (3 - 2 * v) if xa > .04 * sd.chan else u
        P = X[q].copy(); P[a + 1:b] = pa + (pb - pa) * v[:, None]; P[a + 1:b, 2] += (4 * v * (1 - v)) * min(.16, .05 + .2 * xa / sd.chan) * sd.chan * (xa > .04 * sd.chan)
        _sua_chi(r, sd, Rg, X, chi, P); Rg, X = _fk(r, sd)


def guong_xong(d):
    """Soi gương một động tác đã xong."""
    lat = lambda j: re.sub(r'_([TP])(?=_|$)', lambda m: '_' + {'T': 'P', 'P': 'T'}[m[1]], j)
    return dict(d, ten=d['ten'] + ' (gương)', di=(-d.get('di', (0, 0, 0))[0], *d.get('di', (0, 0, 0))[1:]),
                moc=[(t, {lat(j): (x, -y, -z) for j, (x, y, z) in k.items()}, (-h[0], h[1], h[2])) for t, k, h in d['moc']],
                cham=[(lat(c), a, b) for c, a, b in d['cham']], nut={k: [(t, -v if k == 'nhin_x' else v) for t, v in s] for k, s in d['nut'].items()})


# ───────────────────────── kiểm và tự sửa ─────────────────────────
NGUONG = dict(truot=.05, giat_chi=.17, giat_than=.075, goc=40., chim=.02, lun=.35, nga=.35)
_TRAN = {'co': 62, 'dau': 62, 'lung': 62, 'nguc': 62, 'co_tay_T': 95, 'co_tay_P': 95, 'co_chan_T': 85, 'co_chan_P': 85, 'mui_chan_T': 65, 'mui_chan_P': 65}


def _tran(sd, j):
    return _TRAN.get(j) and (_TRAN[j] + (35 if sd.loai == 'bon_chan' and j[:3] == 'co_' else 0))


_VN = {'chan_T': 'chân trái', 'chan_P': 'chân phải', 'tay_T': 'tay trái', 'tay_P': 'tay phải', 'dau': 'đầu', 'hong': 'hông', 'co': 'cổ', 'lung': 'lưng', 'nguc': 'ngực'}


def _ten_vn(j):
    if j in _VN:
        return _VN[j]
    b = {'khuyu': 'khuỷu', 'goi': 'gối', 'co_tay': 'cổ tay', 'co_chan': 'cổ chân', 'vai': 'vai', 'hang': 'háng', 'mui_chan': 'mũi chân'}
    return b.get(j[:-2], j[:-2]) + (' trái' if j.endswith('T') else ' phải') if j[-2:] in ('_T', '_P') else j


def _tam(sd, Rg, X):
    """Trọng tâm."""
    m = {'hong': .16, 'lung': .15, 'nguc': .22, 'dau': .13}; tong, p = 0, 0
    for j, w in m.items():
        if j in sd.bau:
            p = p + w * (X[j] + _ap(Rg[j], sd.bau[j][0])); tong += w
    for j, w in [(f'{a}_{s}', w) for s in 'TP' for a, w in (('khuyu', .03), ('co_tay', .02), ('goi', .08), ('co_chan', .04))]:
        if j in X:
            p = p + w * X[j]; tong += w
    return p / max(tong, 1e-9)


def _ngoai(p, D):
    """Khoảng cách từ p ra ngoài đa giác lồi của các điểm D (0 nếu ở trong), và hướng kéo về."""
    D = sorted(map(tuple, np.round(D, 5))); D = list(dict.fromkeys(D))
    def nua(ds):
        r = []
        for q in ds:
            while len(r) > 1 and (r[-1][0] - r[-2][0]) * (q[1] - r[-2][1]) - (r[-1][1] - r[-2][1]) * (q[0] - r[-2][0]) <= 0:
                r.pop()
            r.append(q)
        return r[:-1]
    V = np.array(nua(D) + nua(D[::-1]) if len(D) > 2 else D); n = len(V); gan, trong = None, n > 2
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]; ab = b - a; s = np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1); q = a + s * ab; d = q - p
        if gan is None or d @ d < gan @ gan:
            gan = d
        if ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0]) < 0:
            trong = False
    return np.zeros(2) if trong else gan


def _diem_cham(sd, Rg, X, chi):
    ten, *_ = _goc_chi(sd, chi)
    if chi[0] == 't' and sd.loai != 'bon_chan':
        return [X[ten[2]]]
    mui, got = _ban_chan(sd, chi); return [X[ten[2]] + _ap(Rg[ten[2]], p) for p in (mui, got)]


def _do(K, sd):
    """Đo mọi lỗi theo khung. Trả [(loại, chỗ, mảng mức theo khung, ngưỡng)] và số liệu phụ cho phần sửa."""
    Rg, X = _fk(K, sd); F = len(K.t); H = sd.cao; di = _nen_di(K, K.di); ra = []; phu = {}
    chan, tay = _nhom_chi(sd)
    for chi, b in K.cham.items():                                             # trượt
        if not b.any():
            continue
        m = np.zeros(F); D = [p + di for p in _diem_cham(sd, Rg, X, chi)]
        for i0, i1 in _doan_ix(b, K.lap):
            ix = np.arange(i0, i1 + 1); vong = (ix // (F - 1)) * (ix > F - 1); jx = np.where(ix > F - 1, ix - (F - 1), ix); td = 0
            Q = [q[jx][:, :2] + vong[:, None] * K.di[:2] for q in D]; b1 = [np.r_[0, np.linalg.norm(np.diff(q, axis=0), axis=1)] for q in Q]; td = np.cumsum(np.min(b1, 0)); m[jx] = np.maximum(m[jx], td[-1])
        ra.append(('trượt', chi, m / sd.chan, NGUONG['truot']))
    # bật vòng quanh khung nối vòng lặp
    def hai(x):
        y = np.concatenate([x[-2:-1], x, x[1:2]]) if K.lap else np.concatenate([2 * x[:1] - x[1:2], x, 2 * x[-1:] - x[-2:-1]]); return np.linalg.norm(y[2:] - 2 * y[1:-1] + y[:-2], axis=1)
    goc = X['hong'] + di
    for j in ('co_tay_T', 'co_tay_P', 'co_chan_T', 'co_chan_P', 'dau'):
        if j in X:
            th = j == 'dau'; g = hai(X[j] - X['hong']) / H; ra.append(('giật', j, g, NGUONG['giat_than' if th else 'giat_chi']))
    ra.append(('giật', 'hong', hai(X['hong']) / H, NGUONG['giat_than'])); del goc
    for j in _TRAN:                                                           # quá tầm
        tr = _tran(sd, j)
        if j in K.R and j in sd.khop:
            ra.append(('quá tầm', j, np.degrees(np.linalg.norm(_vecto(K.R[j]), axis=1)), tr + 8))
    for chi in chan + tay:
        ten, s, u, v, h = _goc_chi(sd, chi)
        if ten[1] in K.R:
            d = _ap(K.R[ten[1]], _dv(v)); d0 = _dv(u); g = np.degrees(np.arctan2((np.cross(d0, d) * h).sum(1), (d * d0).sum(1)))    # gập theo đúng chiều khớp
            g0 = np.degrees(np.arctan2(np.cross(d0, _dv(v)) @ h, d0 @ _dv(v))); q = -g if g0 <= .5 else g; del q
            nguoc = np.maximum(0, g if chi[0] == 'c' or sd.loai == 'bon_chan' else g); phu[chi] = g
            ra.append(('quá tầm', ten[1], np.where(nguoc > 0, nguoc + 150, -g), 188 - math.degrees(_gap_het(u, v)))); phu['g0_' + chi] = g0
    day = _day_bau(sd, Rg, X); m = np.maximum(0, -day)                        # chìm đất
    ra.append(('chìm đất', 'thân', m / H, NGUONG['chim']))
    for chi in chan + tay:
        ten, *_ = _goc_chi(sd, chi); m = np.maximum.reduce([-p[:, 2] for p in _diem_cham(sd, Rg, X, chi)] + [-X[ten[1]][:, 2]]); ra.append(('chìm đất', chi, np.maximum(m, 0) / H, NGUONG['chim']))
    for chi in tay:                                                           # xuyên thân
        ten, *_ = _goc_chi(sd, chi); r = sd.r_tay * .7; kh, ct = X[ten[1]], X[ten[2]]
        m = np.max([_sau(sd, Rg, X, p, r) for p in (kh, (kh + ct) / 2, ct)], 0); ra.append(('xuyên thân', chi, np.maximum(m, 0) / sd.r_tay, NGUONG['lun'] + .75))
    if sd.co_chan and sd.loai != 'bon_chan':
        r = sd.r_chan; m = np.zeros(F)
        for a in ('goi', 'co_chan'):
            m = np.maximum(m, r * 1.1 - np.linalg.norm(X[a + '_T'] - X[a + '_P'], axis=1))
        ra.append(('xuyên thân', 'hai chân', np.maximum(m, 0) / r, NGUONG['lun']))
    # thăng bằng: chỉ xét khi có chân chạm đất và thân không tựa đất
    c = _tam(sd, Rg, X) + di; v = np.gradient(_loc(c, 1.5, False), axis=0) * FPS; w0 = math.sqrt(9.8 / max(.2, float(np.median(c[:, 2])))); m = np.zeros(F); keo = np.zeros((F, 2))
    chm = {q: b for q, b in K.cham.items() if b.any()}
    if chm and not getattr(K, 'tua', False):
        goi = [X[j] + di for j in ('goi_T', 'goi_P') if j in X and sd.loai == 'nguoi']      # quỳ, bò thì gối cũng đỡ
        D = {q: [p + di for p in _diem_cham(sd, Rg, X, q)] for q in chm}; tua = day < .03 * H
        for i in range(F):
            pt = [d[i, :2] for q, b in chm.items() if b[i] for d in D[q]] + [g[i, :2] for g in goi if g[i, 2] < 1.4 * sd.r_chan]
            if not pt or tua[i] or np.linalg.norm(v[i, :2]) > .55 * sd.chan * w0 * .5:
                continue
            pt = [p + np.array(e) * .07 * sd.chan for p in pt for e in ((1, 0), (-1, 0), (0, .5), (0, -.5))]
            a, b = _ngoai(c[i, :2], pt), _ngoai(c[i, :2] + v[i, :2] / w0, pt); q = a if a @ a < b @ b else b; m[i] = np.linalg.norm(q) / sd.chan; keo[i] = a
    if sd.loai in ('nguoi', 'bon_chan') and not getattr(K, 'tua', False):     # treo giữa trời lâu hơn một cú nhảy
        thap = np.minimum(day, np.min([v[:, 2] for v in X.values()], 0) - max(0, min(v[2] for v in sd.khop.values()))) / H; treo = np.zeros(F)
        for i, j in _doan_ix(thap > .05, False):
            if (j - i + 1) / FPS > .95:
                treo[i:j + 1] = thap[i:j + 1]
        ra.append(('lơ lửng', 'hong', treo, .05))
    ra.append(('mất thăng bằng', 'hong', m, .42 if np.any(K.di) else .10)); phu.update(keo=keo, Rg=Rg, X=X, di=di, day=day)
    return ra, phu


def _doan_ix(b, lap):
    """Các đoạn liền (chỉ số đầu, cuối); vòng lặp thì đoạn cuối nối sang đoạn đầu (chỉ số vượt F-1)."""
    d = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0])); s = [(int(i), int(j) - 1) for i, j in zip(d[::2], d[1::2])]; F = len(b)
    if lap and len(s) > 1 and s[0][0] == 0 and s[-1][1] == F - 1:
        s = s[1:-1] + [(s[-1][0], F - 1 + s[0][1])]
    return s


_KE = {'lơ lửng': 'cả người treo giữa trời quá lâu, cách đất {m:.0%} chiều cao; hạ hong xuống, hoặc thêm tua=True nếu đang bơi, bay, bám',
       'trượt': '{c} trượt trên đất {m:.0%} bề dài chân', 'giật': '{c} giật (đổi tốc độ đột ngột {m:.2f}, nên dưới {n:.2f})', 'quá tầm': '{c} gập quá tầm ({m:.0f} độ)',
       'chìm đất': '{c} chìm xuống đất {m:.1%} chiều cao', 'xuyên thân': '{c} xuyên vào thân ({m:.1f} lần bề dày tay)', 'mất thăng bằng': 'đứng lệch, sắp ngã ({m:.0%} bề dài chân ra ngoài chân đỡ)'}


def _loi(K, sd):
    ra = []
    for loai, cho, m, ng in _do(K, sd)[0]:
        b = m > ng
        for i, j in _doan_ix(b, False):
            if loai == 'mất thăng bằng' and (j - i + 1) / FPS < NGUONG['nga'] or loai == 'xuyên thân' and j - i < 1:
                continue
            q = float(m[i:j + 1].max()); so = q if loai != 'quá tầm' or q < 150 or _TRAN.get(cho) else q
            ra.append(dict(loai=loai, cho=cho, tu=round(float(K.t[i]), 3), den=round(float(K.t[j]), 3), muc=round(q / ng, 2),
                           cau=f'Nhịp {K.t[i]:.2f}' + (f' tới {K.t[j]:.2f}' if j > i else '') + ': ' + _KE[loai].format(c=_ten_vn(cho), m=so, n=ng)))
    return sorted(ra, key=lambda x: -x['muc'])


def kiem(dt, so_do=None):
    """Soi một động tác bất kỳ đúng hợp đồng. Trả danh sách lỗi {loai, cho, tu, den, muc, cau}; muc > 1 là vượt ngưỡng. Rỗng là đạt."""
    sd = do_than(so_do, dt.get('than')); return _loi(_nhap(dt, sd), sd)


def bao_loi(dt, so_do=None):
    ds = kiem(dt, so_do); return f'"{dt["ten"]}": ' + ('đạt, không thấy lỗi.' if not ds else f'{len(ds)} chỗ cần xem\n  ' + '\n  '.join(d['cau'] for d in ds))


def tu_sua(dt, so_do=None):
    """Sửa trượt chân, quá tầm, giật, mất thăng bằng, chìm đất, xuyên thân cho động tác bất kỳ đúng hợp đồng. Trả động tác mới (mốc dày)."""
    sd = do_than(so_do, dt.get('than')); K = _nhap(dt, sd); _sua(K, sd, 4); return _xuat(K, sd, dt['ten'])


def _sua(K, sd, lan=3):
    chan, tay = _nhom_chi(sd); F = len(K.t); tot = None
    for j in [j for chi in chan + tay for j in _goc_chi(sd, chi)[0][:3]] + ['hong']:                 # động tác ngoài không ghi khớp nào thì khớp đó đứng yên
        K.R.setdefault(j, np.repeat(np.eye(3)[None], F, 0))
    for lk in range(lan + 1):
        ds, phu = _do(K, sd); te = {(a, c): m > n for a, c, m, n in ds}; hong_doi = False
        for (a, c), b in te.items():                                          # lệch thoáng qua là đà đi, không phải sắp ngã
            if a == 'mất thăng bằng':
                for i, j in _doan_ix(b, False):
                    if (j - i + 1) / FPS < NGUONG['nga']:
                        b[i:j + 1] = False
        diem = sum(float(np.maximum(m / n - 1, 0)[te[(a, c)]].sum()) + 3 * float(te[(a, c)].any()) for a, c, m, n in ds)
        if tot is None or diem < tot[0]:                                      # giữ bản ít lỗi nhất, sửa không được thì trả bản cũ
            tot = (diem, dict(K.R), K.H.copy())
        if lk == lan:
            break
        if not any(b.any() for b in te.values()):
            break
        for (a, c), b in te.items():
            if a == 'quá tầm' and b.any() and c in _TRAN:                     # kéo góc về trong tầm
                v = _vecto(K.R[c]); g = np.linalg.norm(v, axis=1); K.R[c] = _mu(v * np.minimum(1, np.radians(_tran(sd, c)) / np.maximum(g, 1e-6))[:, None])
            elif a == 'quá tầm' and b.any():
                chi = next(q for q in chan + tay if _goc_chi(sd, q)[0][1] == c); _, _, u, v, h = _goc_chi(sd, chi); g = phu[chi]; dich_g = np.clip(g, math.degrees(_gap_het(u, v)) - 180, max(0, phu['g0_' + chi]))
                K.R[c] = _quanh(np.broadcast_to(h, (F, 3)), np.radians(dich_g - g)) @ K.R[c]
            elif a == 'giật' and b.any():                                     # làm mượt quanh chỗ giật
                w = np.clip(_loc(_noi_rong(b.astype(float), 3, K.lap), 1.2, K.lap) * 1.0, 0, 1)
                if c == 'hong':
                    K.H = K.H + (_loc(K.H, 1.3, K.lap) - K.H) * w[:, None]; hong_doi = True
                else:
                    nhom = _goc_chi(sd, ('tay_' if 'tay' in c else 'chan_') + c[-1])[0][:3] if c != 'dau' else ['hong', 'lung', 'nguc', 'co', 'dau']
                    for j in nhom:
                        if j in K.R:
                            R = K.R[j]; tb = _loc(R.reshape(F, 9), 1.3, K.lap).reshape(F, 3, 3); U, _, V = np.linalg.svd(tb); q = U @ V; K.R[j] = _slerp(R, q, w)
        b = te.get(('mất thăng bằng', 'hong'))
        if b is not None and b.any():
            k = phu['keo'] * b[:, None]; s = _loc(k, 4, K.lap); K.H[:, :2] += s * .9; hong_doi = True
        b = te.get(('chìm đất', 'thân'))
        if b is not None and b.any():
            K.H[:, 2] += _loc(_noi_rong(np.maximum(0, -phu['day']), 2, K.lap), 1.2, K.lap); hong_doi = True
        giua = np.max([np.maximum(0, -phu['X'][_goc_chi(sd, c)[0][1]][:, 2]) * te[('chìm đất', c)] for c in chan] or [np.zeros(F)], 0)
        if giua.any():                                                        # gối, khuỷu chìm: nâng cả người
            K.H[:, 2] += _loc(_noi_rong(giua, 3, K.lap), 2, K.lap) * 1.3; hong_doi = True
        Rg0, X0, di = phu['Rg'], phu['X'], phu['di']; Rg, X = _fk(K, sd)
        for chi in list(chan) + [c for c in tay if K.cham.get(c) is not None and K.cham[c].any()]:       # khóa bàn chân, đưa lên khỏi đất
            ten, *_ = _goc_chi(sd, chi); P = X0[ten[2]].copy(); b = K.cham.get(chi, np.zeros(F, bool)); can = hong_doi or any(te.get((a, c)) is not None and te[(a, c)].any() for a in ('trượt', 'chìm đất', 'quá tầm', 'giật') for c in (chi, ten[1], ten[2]))
            if not can or ten[0] not in K.R:
                continue
            D = _diem_cham(sd, Rg0, X0, chi); lech = np.zeros((F, 3)); cung = np.zeros(F)
            if te.get(('trượt', chi)) is not None and te[('trượt', chi)].any():
                for i, j in _doan_ix(b, K.lap):
                    ix = np.arange(i, j + 1); vg = (ix > F - 1).astype(float); jx = np.where(ix > F - 1, ix - F + 1, ix); q = [d[jx] + di[jx] + vg[:, None] * K.di for d in D]; v = [np.linalg.norm(np.diff(z[:, :2], axis=0), axis=1).sum() for z in q]
                    z = q[int(np.argmin(v))]; e = np.median(z, 0) - z; e[:, 2] = 0; lech[jx] = e; cung[jx] = 1
                xa = _loc(lech, 1.6, K.lap) / np.maximum(_loc(cung, 1.6, K.lap), 1e-3)[:, None]; w = np.clip(_loc(_noi_rong(cung, 2, K.lap), 1.5, K.lap), 0, 1)[:, None]; lech = np.where(cung[:, None] > 0, lech, xa * w)
            thap = np.min([d[:, 2] for d in D], 0); lech[:, 2] += np.maximum(0, -thap)
            Rb = Rg[ten[2]]; Rg[ten[2]] = Rg0[ten[2]]; thieu = _sua_chi(K, sd, Rg, X, chi, P + lech); del Rb
            if (thieu * b).max() > 1e-3:                                      # chân không với tới: hạ hông
                K.H[:, 2] -= _loc(_noi_rong(thieu * b, 2, K.lap), 1.5, K.lap); hong_doi = True
            Rg, X = _fk(K, sd)
        for chi in tay:
            if te.get(('xuyên thân', chi)) is not None and te[('xuyên thân', chi)].any() or te[('chìm đất', chi)].any():
                ten, s, *_ = _goc_chi(sd, chi); b = te[('xuyên thân', chi)] | te[('chìm đất', chi)]; w = np.clip(_loc(_noi_rong(b.astype(float), 4, K.lap), 1.5, K.lap) * 1.0, 0, 1)
                P = X[ten[2]].copy(); P[:, 2] = np.maximum(P[:, 2], .05 * sd.tay); P2 = _tranh_than(K, sd, chi, P, Rg, X); P = P + _loc(P2 - P, 1., K.lap); goc = X[ten[0]]; e = _dv(P - goc, (0, 0, -1))
                cu = X[ten[1]] - goc; cu = _dv(cu - (cu * e).sum(1, keepdims=True) * e, (0, 1, 0)); R1, R2 = _xoay_khuyu(K, sd, chi, goc, P, cu, Rg, X); R3 = Rg[ten[2]]
                _dat_cuc_bo(K, sd, Rg, ten[:3], (_slerp(Rg[ten[0]], R1, w), _slerp(Rg[ten[1]], R2, w), R3)); Rg, X = _fk(K, sd)
        b = te.get(('xuyên thân', 'hai chân'))
        if b is not None and b.any():                                         # tách hai chân
            w = _loc(_noi_rong(b.astype(float), 3, K.lap), 1.5, K.lap)[:, None]
            for chi in ('chan_T', 'chan_P'):
                if not (K.cham.get(chi) is not None and (K.cham[chi] & b).any()):
                    ten, s, *_ = _goc_chi(sd, chi); ngang = _ap(Rg['hong'], np.array([s * .6 * sd.r_chan, 0, 0])); _sua_chi(K, sd, Rg, X, chi, X[ten[2]] + ngang * w); Rg, X = _fk(K, sd)
        if K.lap:                                                             # khung cuối trùng khung đầu
            for j in K.R:
                K.R[j] = np.concatenate([K.R[j][:-1], K.R[j][:1]])
            K.H[-1] = K.H[0]
    if tot:
        K.R, K.H = tot[1], tot[2]
    return K


# ───────────────────────── soi bằng người que ─────────────────────────
def ve_khung(K, sd, i, rong, cao, goc=35., cao_nhin=10., ti_le=None, dat_giua=None, Rg=None, X=None):
    """Vẽ một khung bằng khối tròn đơn giản: bên trái cam, bên phải xanh. Trả ảnh PIL."""
    from PIL import Image, ImageDraw
    Q = 2; im = Image.new('RGB', (rong * Q, cao * Q), (232, 240, 247)); d = ImageDraw.Draw(im); a, b = math.radians(goc), math.radians(cao_nhin)
    N = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b)], [math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)]])
    tl = (ti_le or cao / (sd.cao * 1.5)) * Q; g0 = np.array(dat_giua if dat_giua is not None else [0, 0, sd.cao * .5]); t2 = lambda p: (N @ (np.asarray(p) - g0)) * [tl, -tl, 1] + [rong * Q / 2, cao * Q / 2, 0]
    for k in range(-12, 13):                                                  # lưới đất 25 cm theo bề dài chân
        o = sd.chan * .5; g = np.round(g0[:2] / o) * o
        for p, q in (((g[0] + k * o, g[1] - 12 * o, 0), (g[0] + k * o, g[1] + 12 * o, 0)), ((g[0] - 12 * o, g[1] + k * o, 0), (g[0] + 12 * o, g[1] + k * o, 0))):
            p, q = t2(p), t2(q); d.line([p[0], p[1], q[0], q[1]], fill=(203, 217, 226), width=Q)
    x = {j: v[i] for j, v in X.items()}; R = {j: v[i] for j, v in Rg.items()}; vat = []
    def mau(j):
        return (236, 134, 62) if '_T' in j else ((62, 120, 214) if '_P' in j else (120, 128, 140))
    for j, (c, r) in sd.bau.items():
        vat.append(('bau', x[j] + R[j] @ c, R[j] * r, (244, 205, 170) if j == 'dau' else {'hong': (108, 116, 130), 'lung': (150, 160, 172), 'nguc': (170, 180, 190)}.get(j, (150, 150, 150)), j))
    for j, c in sd.cha.items():
        if j in ('lung', 'nguc') and sd.bau or j.startswith(('hang', 'phu')):
            continue
        r = {'khuyu': sd.r_tay, 'co_ta': sd.r_tay * .85, 'ban_t': sd.r_tay * .8, 'goi_T': sd.r_chan, 'goi_P': sd.r_chan, 'co_ch': sd.r_chan * .8, 'mui_c': sd.r_chan * .65, 'ngon_': sd.r_tay * .32, 'co': sd.r_tay * 1.1, 'dau': sd.r_tay * 1.1, 'canh_': sd.r_tay * .5, 'duoi_': sd.r_tay * .7, 'vai_T': .02 * sd.chan, 'vai_P': .02 * sd.chan}.get(j[:5], sd.r_tay * .45)
        vat.append(('que', x[c], x[j], mau(j), r))
        if j.startswith('canh') and j.endswith('_2'):
            p2 = x[j] + R[j] @ ((sd.khop[j] - sd.khop[c]) * 1.0); vat.append(('que', x[j], p2, mau(j), r * .7)); vat.append(('mang', [x[c], x[j], p2, p2 + R[j] @ [0, .12 * sd.chan, 0], x[j] + R[j] @ [0, .3 * sd.chan, 0], x[c] + R['nguc'] @ [0, .3 * sd.chan, 0]], mau(j)))
        if j.startswith('duoi') and sd.loai == 'ca' and j.endswith('_4') or j.startswith(('vay', 'tai')):
            o = R[j] @ (np.array([0, .16, .14]) * sd.chan); o2 = R[j] @ (np.array([0, .16, -.14]) * sd.chan); vat.append(('mang', [x[j], x[j] + o, x[j] + o2], mau(j)))
    for chi in _nhom_chi(sd)[0]:
        ten = _goc_chi(sd, chi)[0]; m, g = _ban_chan(sd, chi); nh = np.array([0, 0, sd.r_chan * .5]); vat.append(('que', x[ten[2]] + R[ten[2]] @ (g + nh), x[ten[2]] + R[ten[2]] @ (m * [1, .8, 1] + nh), tuple(int(v * .8) for v in mau(chi)), sd.r_chan * .5))
    for k in vat:                                                             # bóng đổ
        if k[0] == 'bau':
            r = np.linalg.norm(k[2], axis=1); p = t2([*k[1][:2], 0]); d.ellipse([p[0] - r[0] * tl, p[1] - r[1] * tl * max(.12, math.sin(b)), p[0] + r[0] * tl, p[1] + r[1] * tl * max(.12, math.sin(b))], fill=(190, 203, 213))
        elif k[0] == 'que':
            p, q = t2([*k[1][:2], 0]), t2([*k[2][:2], 0]); d.line([p[0], p[1], q[0], q[1]], fill=(190, 203, 213), width=max(1, int(k[4] * tl)))
    sau = lambda k: (N[2] @ (k[1] if k[0] == 'bau' else np.mean([k[1], k[2]], 0) if k[0] == 'que' else np.mean(k[1], 0)))
    for k in sorted(vat, key=sau):
        toi = lambda c, f: tuple(int(v * f) for v in c)
        if k[0] == 'bau':
            u = np.linspace(0, 2 * np.pi, 40); S = N[:2] @ k[2]; U, s, _ = np.linalg.svd(S); p = t2(k[1]); e = (U @ (s[:, None] * np.stack([np.cos(u), np.sin(u)]))).T * [tl, -tl]
            d.polygon([tuple(p[:2] + q) for q in e], fill=k[3], outline=toi(k[3], .62)); d.polygon([tuple(p[:2] + q * .62 + [-s[0] * tl * .12, -s[1] * tl * .14]) for q in e], fill=tuple(min(255, v + 14) for v in k[3]))
            if k[4] == 'dau':                                                 # mặt: mắt, mũi
                for vv, r, c in (((.36, -.9, .1), .11, (40, 40, 50)), ((-.36, -.9, .1), .11, (40, 40, 50)), ((0, -1.05, -.15), .1, (222, 120, 96))):
                    h = k[2] / np.linalg.norm(k[2], axis=0) @ _dv(np.array(vv) * [1, 1, 1]); P = k[1] + k[2] @ np.array(vv)
                    if N[2] @ h > .05:
                        p = t2(P); r = r * np.linalg.norm(k[2][:, 0]) * tl; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=c)
        elif k[0] == 'que':
            p, q = t2(k[1]), t2(k[2]); r = max(1.5, k[4] * tl)
            for f, c in ((1., toi(k[3], .62)), (.8, k[3])):
                w = r * f; n = np.array([-(q - p)[1], (q - p)[0]]); n = n / max(np.linalg.norm(n), 1e-6) * w; d.polygon([tuple(p[:2] + n), tuple(q[:2] + n), tuple(q[:2] - n), tuple(p[:2] - n)], fill=c)
                for z in (p, q):
                    d.ellipse([z[0] - w, z[1] - w, z[0] + w, z[1] + w], fill=c)
        else:
            d.polygon([tuple(t2(p)[:2]) for p in k[1]], fill=tuple(min(255, int(v * .6 + 100)) for v in k[2]), outline=toi(k[2], .7))
    return im.resize((rong, cao), Image.LANCZOS)


def xem(dt, tep=None, so_do=None, so_khung=16, goc=35., cot=8, tu=0., den=None, co=170):
    """Dải khung liền nhau của một động tác. goc: 0 nhìn thẳng mặt, 90 nhìn từ bên trái. Lưu ra tep và trả ảnh PIL."""
    from PIL import Image, ImageDraw
    sd = do_than(so_do, dt.get('than')); K = _nhap(dt, sd); Rg, X = _fk(K, sd); di = _nen_di(K, K.di); den = K.dai if den is None else den
    X = {j: v + di for j, v in X.items()}
    ix = np.unique(np.round(np.linspace(np.searchsorted(K.t, tu - 1e-6), min(len(K.t) - 1, np.searchsorted(K.t, den - 1e-6)), so_khung)).astype(int)); hang = math.ceil(len(ix) / cot)
    im = Image.new('RGB', (cot * co, hang * int(co * 1.25)), (255, 255, 255)); d = ImageDraw.Draw(im); H = max(sd.cao, .1); cn = max(float(v[ix][:, 2].max()) for v in X.values()) + .1 * H
    tam = np.mean([(np.min([v[:, :2] for v in X.values()], 0)), np.max([v[:, :2] for v in X.values()], 0)], 0)
    day = 2 * max(np.linalg.norm(v[ix][:, :2] - tam[ix], axis=1).max() for v in X.values()) + 1.2 * (sd.bau['dau'][1].max() if 'dau' in sd.bau else 0); tl = min(co * 1.25 / (max(cn, H) * 1.22), co / max(day * .92, H * .5))
    for n, i in enumerate(ix):
        o = ve_khung(K, sd, i, co - 2, int(co * 1.25) - 2, goc, 10., tl, [*tam[i], max(cn, H) * .48], Rg, X); x, y = n % cot * co, n // cot * int(co * 1.25)
        im.paste(o, (x, y)); d.text((x + 5, y + 4), f'{K.t[i]:.2f}', fill=(70, 80, 90)); c = ' '.join(q[0].upper() + q[-1] for q, b in K.cham.items() if b[i]); d.text((x + 5, y + int(co * 1.25) - 16), c, fill=(60, 140, 80))
    if tep:
        im.save(tep)
    return im


# ───────────────────────── dáng đi, chạy theo núm ─────────────────────────
# buoc: bề dài một bước (bề dài chân); cham: phần thời gian mỗi chân ở trên đất (dưới .5 là chạy); nhac: nhấc chân; nhun: hông nhún;
# ha: hông hạ; lac: hông đưa sang chân trụ; xoay_hong, vung (tay, độ), cui (lưng), dau, rong (độ rộng hai chân), got (nhấc gót), nay: nhún lên nhanh
DI = {'': dict(bpm=110, buoc=.62, cham=.60, nhac=.13, nhun=.035, ha=.035, lac=.05, xoay_hong=7, vung=26, khuyu=18, cui=3, dau=0, rong=-.03, got=42),
      'vui': dict(bpm=126, buoc=.62, cham=.55, nhac=.24, nhun=.075, ha=.05, lac=.05, xoay_hong=9, vung=44, khuyu=48, cui=-3, dau=-4, lac_dau=7, nghieng=5, got=50, mat=dict(cuoi=.8)),
      'buon': dict(bpm=68, buoc=.38, cham=.70, nhac=.05, nhun=.022, ha=.075, lac=.05, xoay_hong=3, vung=7, khuyu=6, cui=20, dau=26, lac_dau=3, nghieng=3, got=28, mat=dict(buon=.8)),
      'ron ren': dict(bpm=62, buoc=.58, cham=.66, nhac=.34, nhun=.05, ha=.17, lac=.08, xoay_hong=5, vung=6, cui=20, dau=-16, lac_dau=14, got=52, nhon=24, tay='trước thấp, lên 0.35, vào 0.02, thả lỏng, lòng xuống'),
      'hien ngang': dict(bpm=98, buoc=.74, cham=.60, nhac=.17, nhun=.045, ha=.05, lac=.06, xoay_hong=10, vung=36, khuyu=22, cui=-9, dau=-3, rong=.05, nghieng=6, got=40, tay_ra=.16),
      'gia': dict(bpm=66, buoc=.30, cham=.74, nhac=.05, nhun=.018, ha=.12, lac=.06, xoay_hong=4, vung=8, khuyu=20, cui=33, dau=-20, lac_dau=3, nghieng=4, got=20, rong=.04, tay_P='trước thấp, trước 0.05, cầm, lòng vào', tay_T='lưng'),
      'met': dict(bpm=72, buoc=.40, cham=.70, nhac=.05, nhun=.05, ha=.10, lac=.10, xoay_hong=6, vung=16, khuyu=4, cui=24, dau=20, nghieng=8, lac_dau=6, got=30),
      'gian': dict(bpm=132, buoc=.62, cham=.58, nhac=.20, nhun=.05, ha=.05, lac=.05, xoay_hong=9, vung=34, khuyu=55, cui=11, dau=-2, got=36, rong=.03, ngon='nắm'),
      'deu buoc': dict(bpm=112, buoc=.62, cham=.58, nhac=.26, nhun=.03, ha=.03, lac=.03, xoay_hong=4, vung=52, khuyu=8, cui=-4, dau=-2, got=30, ngon='nắm'),
      'be tap di': dict(bpm=104, buoc=.30, cham=.62, nhac=.12, nhun=.03, ha=.05, lac=.12, xoay_hong=9, vung=8, cui=5, dau=-3, nghieng=9, rong=.14, got=22, tay='dang ngang, lên 0.35, trước 0.25, xoè'),
      'chay': dict(bpm=168, buoc=1.25, cham=.34, nhac=.36, nhun=.075, ha=.05, lac=.02, xoay_hong=11, vung=52, khuyu=88, cui=13, dau=-8, got=62, rong=-.05, ngon='nắm'),
      'chay cham': dict(bpm=150, buoc=.72, cham=.42, nhac=.24, nhun=.06, ha=.07, lac=.03, xoay_hong=8, vung=36, khuyu=84, cui=7, dau=-4, got=50, rong=-.03, ngon='nắm'),
      'chay tron': dict(bpm=190, buoc=1.15, cham=.35, nhac=.36, nhun=.06, ha=.06, lac=.02, xoay_hong=10, vung=0, cui=-8, dau=-10, got=60, rong=0, tay='giơ cao, trước 0.3, xoè', lac_dau=9, mat=dict(ham=.7, tron=.8)),
      'nhay chan sao': dict(bpm=120, buoc=.72, cham=.44, nhac=.42, nhun=.13, ha=.04, lac=.04, xoay_hong=10, vung=58, khuyu=30, cui=-2, dau=-5, got=52, nghieng=5, mat=dict(cuoi=.9))}


def di_bo(kieu='', **nut):
    """Một vòng hai bước. kieu: tên trong DI, hoặc bỏ trống rồi tự đặt núm. Trả dict(nhip, dai, di, bpm) cho lam(**...)."""
    lac = [k for k in nut if k not in {q for d in DI.values() for q in d}]
    if lac:
        raise ValueError(f'Không có núm "{lac[0]}". Có: {", ".join(sorted({q for d in DI.values() for q in d}))}.')
    p = {**DI[''], 'rong': -.03, 'lac_dau': 0, 'nghieng': 3, 'nhon': 0, 'tay_ra': 0, 'ngon': 'thả lỏng', 'mat': {}, **_tim(kieu, DI, 'kiểu đi'), **nut}
    S, D, r = 2 * p['buoc'], p['cham'], []; chay = D < .5
    for chi, f in (('chan_T', 0.), ('chan_P', 1.)):                           # một vòng 2 nhịp; chân trái đặt ở nhịp 0
        y = p['buoc'] * f + S * D / 2; b, h, g = p['rong'], p['nhac'], p['got']; T = 2 * D; nh = p['nhon']
        ks = [(0, (y, 0, nh or (-6 if chay else -18))), (.16 * T, (y, 0, nh)), (.60 * T, (y, 0, nh + 4)), (T, (y, 0, g)),
              (T + (2 - T) * (.38 if chay else .32), (y + S * (.22 if chay else .30), h * (1. if chay else .85), g * .9)), (T + (2 - T) * .72, (y + S * .74, h * (.62 if chay else .8), 8)), ]
        for t, (yy, z, gg) in ks:
            t = f + t; q = math.floor(t / 2 + 1e-9); r.append((t - 2 * q, {chi: dict(dat=(b, yy - S * q, z), got=gg, xoay=5)}))
    for f, s in ((0., 1), (1., -1)):                                          # s = 1: chân trái đang đặt trước
        thap, cao = (-p['ha'] - p['nhun'], -p['ha'] + p['nhun'])
        r += [(f, dict(xoay=(p['cui'] * .35, 0, -s * p['xoay_hong']), than=(p['cui'] * .65, 0, s * p['xoay_hong'] * 1.9), dau=(p['dau'], s * p['lac_dau'] * .4, -s * p['xoay_hong'] * .9)))]
        r += [((f + (D * .85 if chay else .16)) % 2, dict(hong=(s * p['lac'] * .6, 0, thap))), ((f + (.5 + D if chay else .62)) % 2, dict(hong=(s * p['lac'] * (.2 if chay else 1), 0, cao)))]
        r += [((f + .45) % 2, dict(xoay=(p['cui'] * .35, -s * p['nghieng'] * .5, 0), than=(p['cui'] * .65, s * p['nghieng'], 0), dau=(p['dau'] - p['nhun'] * 40, -s * p['nghieng'] * .5 + s * p['lac_dau'], 0)))]
        for t, h in (('T', 1), ('P', -1)):
            co = p.get('tay_' + t) or p.get('tay')
            if co:
                r.append((f, {'tay_' + t: co})); continue
            g = math.radians(-s * h * p['vung'] + p['vung'] * .12); k = math.radians(p['khuyu'] * (1.25 if s * h < 0 else .75)); dd = np.array([math.sin(g) * .5 + math.sin(g + k) * .5, -math.cos(g) * .5 - math.cos(g + k) * .5])
            r.append((f + .02, {'tay_' + t: dict(o=(.15 + p['tay_ra'] - .12 * max(0, dd[0]), float(dd[0]), float(dd[1])), ngon=p['ngon'])}))
    r.append((0., dict(mat=p['mat']))) if p['mat'] else None
    return dict(nhip=_gop(r), dai=2, di=(0, S), bpm=p['bpm'], lap=True, tho=False)


def _gop(r):
    """Gộp các mục cùng nhịp."""
    d = {}
    for t, k in sorted(r, key=lambda q: q[0]):
        d.setdefault(round(t, 5), {}).update(k)
    return sorted(d.items())


# bốn chân: pha đặt từng chân trong một vòng, phần chạm đất, núm thân
DI4 = {'di': dict(bpm=104, dai=4, pha=dict(chan_T=0, tay_T=.25, chan_P=.5, tay_P=.75), cham=.64, buoc=.95, nhac=.13, nhun=.014, ha=.04, lung=3, dau=5, xoay=3),
       'nuoc kieu': dict(bpm=150, dai=2, pha=dict(chan_T=0, tay_P=0, chan_P=.5, tay_T=.5), cham=.44, buoc=1.15, nhac=.24, nhun=.045, ha=.05, lung=2, dau=4, xoay=2),
       'phi': dict(bpm=132, dai=1, pha=dict(chan_T=0, chan_P=.10, tay_T=.42, tay_P=.52), cham=.27, buoc=2.3, nhac=.22, nhun=.09, ha=.03, lung=15, dau=11, xoay=2),
       'rinh': dict(bpm=70, dai=4, pha=dict(chan_T=0, tay_T=.25, chan_P=.5, tay_P=.75), cham=.70, buoc=.70, nhac=.16, nhun=.012, ha=.22, lung=2, dau=4, xoay=5, cui_dau=24)}


def di_bon_chan(kieu='di', **nut):
    """Một vòng bước bốn chân. Núm: xem DI4."""
    p = {**_tim(kieu or 'di', DI4, 'kiểu đi bốn chân'), **nut}; N, S, D, r = p['dai'], p['buoc'], p['cham'], []; phi = p['lung'] > 10
    for chi, f in p['pha'].items():
        y = S * f + S * D / 2; w = 1 - D; h = p['nhac']
        for t, yy, z, g in ((0, y, 0, 0), (.55 * D, y, 0, 0), (D, y, 0, 30), (D + w * .35, y + S * .28, h, 42), (D + w * .72, y + S * .80, h * .7, 5)):
            t += f; q = math.floor(t + 1e-9); r.append(((t - q) * N, {chi: dict(dat=(-.02, yy - S * q, z), got=g, xoay=0)}))
    n = 1 if phi else 2
    for i in range(n * 2):
        u = i / (2 * n); len_ = i % 2; q = (u + (.70 if phi else D * .5 - .02)) % 1; s = 1 if i < n else -1
        r.append((q * N, dict(hong=(0 if phi else s * p['nhun'] * .8, 0, -p['ha'] + (p['nhun'] if len_ else -p['nhun'])))))
        r.append((((u + (.30 if phi else .1)) % 1) * N, dict(xoay=((p['lung'] * .45 if not len_ else -p['lung'] * .45), 0, 0 if phi else s * p['xoay'] * (1 - len_)), than=((p['lung'] if not len_ else -p['lung'] * .8), 0, 0 if phi else -s * p['xoay'] * 1.6 * (1 - len_)),
                          dau=(p.get('cui_dau', 0) + (-p['dau'] - p['lung'] * .6 if not len_ else p['dau'] + p['lung'] * .5) if phi else p.get('cui_dau', 0) + (p['dau'] if len_ else -p['dau']), 0, 0 if phi else s * p['xoay'] * .6 * (1 - len_)),
                          duoi=((25 if phi else 12) + (8 if len_ else 0), (10 * s if not phi else 0), 0))))
    return dict(nhip=_gop(r), dai=N, di=(0, S), bpm=p['bpm'], lap=True, tho=False)


def _song(n, dai, f):
    return [(dai * i / n, f(2 * math.pi * i / n)) for i in range(n)]


def _ca_boi(manh=1., **_):
    s = math.sin
    return dict(dai=2, bpm=100, lap=True, tho=False, di=(0, 1.2 * manh), nhip=_song(8, 2, lambda a: dict(
        hong=(.03 * s(a), 0, .03 * s(a)), xoay=(0, 4 * s(a), 9 * manh * s(a)), khop={'lung': (0, 0, -9 * manh * s(a + .5)), 'nguc': (0, 0, -6 * manh * s(a + .9)), 'dau': (0, 0, -3 * manh * s(a + 1.2)),
              'duoi_1': (0, 0, 13 * manh * s(a - .7)), 'duoi_2': (0, 0, 17 * manh * s(a - 1.3)), 'duoi_3': (0, 0, 20 * manh * s(a - 1.9)), 'duoi_4': (0, 0, 22 * manh * s(a - 2.5))}, vay=18 + 16 * s(a + .6))))


def _bay(bien_len=52, bien_xuong=-38, bpm=150, nhun=.10, cao=1.6, di=1.6, **_):
    return dict(dai=1, bpm=bpm, lap=True, tho=False, di=(0, di), nhip=[
        (0, dict(hong=(0, 0, cao - nhun), canh=(bien_len, -12, -8), xoay=(50, 0, 0), dau=(-44, 0, 0), chan='duỗi, sau 0.45, lên 0.25', duoi=(-4, 0, 0))),
        (.42, dict(hong=(0, 0, cao + nhun), canh=(bien_xuong, -10, 10), xoay=(56, 0, 0), dau=(-50, 0, 0), duoi=(8, 0, 0))),
        (.72, dict(canh=(8, -62, 4)))])


# ───────────────────────── thư viện: dữ liệu viết bằng đúng cách ở đầu tệp ─────────────────────────
# tên: dict(than, bpm, lap, dai, nhip) hoặc hàm trả dict đó. Thêm động tác mới: thêm một mục ở đây, hoặc gọi lam() ngay trong cảnh.
_D = 'đứng'
THU_VIEN = {
    # ── người ──
    'đứng thở': dict(bpm=60, lap=True, dai=6, nhip=[
        (0, dict(dang=_D, hong=(.05, 0, -.03), xoay=(0, -3, 3), than=(1, 4, -3), dau=(2, -3, 0), tay='buông')), (2.6, dict(dau=(0, 2, 10))),
        (3, dict(hong=(-.05, 0, -.03), xoay=(0, 3, -3), than=(1, -4, 3))), (4.6, dict(dau=(3, 0, -8)))]),
    'nhảy lên': dict(bpm=110, dai=5, nhip=[
        (0, dict(dang=_D)), (1, dict(hong=(0, -.10, -.34), xoay=(20, 0, 0), than=(14, 0, 0), dau=(-14, 0, 0), tay='ra sau', chan='đứng')),
        (1.35, dict(hong=(0, 0, .09), xoay=(0, 0, 0), than=(-6, 0, 0), dau=(-10, 0, 0), tay='giơ cao, trước 0.3', chan='nhón, gót 58', kieu='dồn')),
        (1.95, dict(hong=(0, 0, .62), than=(-9, 0, 0), dau=(-6, 0, 0), tay='giơ cao, xoè', chan_T=(0, .05, .50), chan_P=(0, -.12, .52), kieu={'hong': 'lên', '*': 'êm'}, mat=dict(cuoi=1))),
        (2.55, dict(hong=(0, 0, .02), than=(2, 0, 0), dau=(6, 0, 0), tay='dang chéo lên, trước 0.2', chan='đứng, gót 24', kieu={'hong': 'rơi', '*': 'êm'}, sk='chạm đất')),
        (2.95, dict(hong=(0, -.08, -.28), xoay=(16, 0, 0), than=(12, 0, 0), dau=(-10, 0, 0), tay='trước thấp', chan='đứng')),
        (3.8, dict(hong=(0, 0, .0), xoay=(0, 0, 0), than=(-2, 0, 0), dau=(0, 0, 0), tay='buông')), (4.4, dict(dang=_D))]),
    'nhảy xa': dict(bpm=110, dai=5.5, nhip=[
        (0, dict(dang=_D, cho=(0, 0))), (1, dict(hong=(0, -.16, -.36), xoay=(26, 0, 0), than=(16, 0, 0), dau=(-22, 0, 0), tay='ra sau, lên 0.2', chan='đứng', cho=(0, 0))),
        (1.4, dict(cho=(0, .30), hong=(0, 0, -.02), xoay=(18, 0, 0), than=(-6, 0, 0), dau=(-12, 0, 0), tay='trước cao', chan=dict(dat=(0, -.30, 0), got=60), kieu='dồn')),
        (2.0, dict(cho=(0, 1.15), hong=(0, 0, .42), xoay=(8, 0, 0), than=(14, 0, 0), tay='giơ cao, trước 0.4', chan=dict(dat=(0, -.05, .55), got=25), kieu={'hong': 'lên', 'cho': 'đều', '*': 'êm'})),
        (2.6, dict(cho=(0, 2.0), hong=(0, -.28, -.16), xoay=(4, 0, 0), than=(30, 0, 0), dau=(-20, 0, 0), tay='ra trước, xuống 0.2', chan='đứng, mũi 14', kieu={'hong': 'rơi', 'cho': 'đều', '*': 'êm'}, sk='chạm đất')),
        (3.0, dict(cho=(0, 2.0), hong=(0, -.10, -.42), xoay=(18, 0, 0), than=(26, 0, 0), dau=(-26, 0, 0), tay='trước thấp, trước 0.2', chan='đứng')),
        (4.0, dict(hong=(0, .02, .0), xoay=(0, 0, 0), than=(-3, 0, 0), dau=(0, 0, 0), tay='buông')), (4.7, dict(dang=_D))]),
    'ngồi': dict(bpm=90, dai=3.5, nhip=[
        (0, dict(dang=_D)), (.6, dict(xoay=(10, 0, 0), than=(16, 0, 0), dau=(4, 0, 0), hong=(0, -.10, -.06), tay='trước thấp', chan=_D)),
        (1.7, dict(hong=(0, -.42, -.40), xoay=(22, 0, 0), than=(20, 0, 0), dau=(-20, 0, 0), tay='đùi')), (2.1, dict(hong=(0, -.44, -.49), xoay=(0, 0, 0), than=(8, 0, 0), dau=(-2, 0, 0))),
        (2.7, dict(hong=(0, -.44, -.47), xoay=(-4, 0, 0), than=(3, 0, 0), dau=(0, 0, 0), tay='đùi'))]),
    'đứng dậy': dict(bpm=90, dai=3.2, nhip=[
        (0, dict(dang='ngồi ghế', hong=(0, -.44, -.47), chan=_D)), (.8, dict(hong=(0, -.42, -.47), xoay=(18, 0, 0), than=(26, 0, 0), dau=(-24, 0, 0), tay='gối')),
        (1.5, dict(hong=(0, -.12, -.24), xoay=(26, 0, 0), than=(18, 0, 0), dau=(-18, 0, 0), tay='đùi')), (2.2, dict(hong=(0, .02, .0), xoay=(0, 0, 0), than=(-4, 0, 0), dau=(2, 0, 0), tay='buông, trước 0.1')), (2.8, dict(dang=_D))]),
    'cúi': dict(bpm=80, dai=4, nhip=[
        (0, dict(dang=_D)), (.35, dict(than=(-4, 0, 0), dau=(-3, 0, 0))), (1.4, dict(hong=(0, -.13, -.02), xoay=(34, 0, 0), than=(24, 0, 0), dau=(16, 0, 0), tay='đùi, xuống 0.1')),
        (2.2, dict(hong=(0, -.13, -.02), xoay=(35, 0, 0), than=(26, 0, 0), dau=(18, 0, 0))), (3.3, dict(hong=(0, 0, 0), xoay=(0, 0, 0), than=(-2, 0, 0), dau=(-3, 0, 0), tay='buông')), (3.8, dict(dang=_D))]),
    'nhặt': dict(bpm=90, dai=5, nhip=[
        (0, dict(dang=_D)), (.5, dict(dau=(24, 0, -8), than=(6, 0, 0))), (1.6, dict(dang='ngồi xổm', chan_T='đứng, trước 0.18, ra 0.1', chan_P='đứng, sau 0.18, gót 34, ra 0.08', than=(28, 0, 6), dau=(8, 0, -8), tay_T='gối', tay_P=dict(dat=(.05, .52, .10), ngon='xoè'))),
        (2.0, dict(tay_P=dict(dat=(.05, .52, .03), ngon='cầm'), sk='cầm')), (2.4, dict(tay_P='trước thấp, cầm')), (3.4, dict(hong=(0, 0, 0), xoay=(0, 0, 0), than=(-2, 0, 0), dau=(16, 0, -8), tay_T='buông', tay_P='ra trước, 70%, lên 0.05, cầm, lòng lên', chan='đứng')),
        (4.2, dict(dau=(6, 0, 0), than=(0, 0, 0), mat=dict(cuoi=.7)))]),
    'ném': dict(bpm=110, dai=5, nhip=[
        (0, dict(dang=_D, tay_P='co ngực, cầm')), (1.3, dict(xoay=(-6, 0, -42), than=(-12, -8, -26), dau=(0, 0, 58), hong=(-.12, -.14, -.12), tay_P=dict(o=(.62, -.42, .30), ngon='cầm', khuyu='ngang'), tay_T='ra trước, lên 0.1', chan_T='bước trước', chan_P='đứng, xoay 40, sau 0.1')),
        (1.75, dict(xoay=(4, 0, 10), than=(-4, 0, 4), dau=(0, 0, -8), hong=(.06, .16, -.12), tay_T='co ngực', kieu='dồn')),
        (1.95, dict(xoay=(10, 0, 26), than=(12, 6, 24), dau=(-6, 0, -34), hong=(.08, .22, -.11), tay_P=dict(o=(.10, .78, .55), ngon='xoè', long='trước'), chan_P='đứng, sau 0.1, gót 40, xoay 10', kieu='dồn', sk='thả')),
        (2.5, dict(xoay=(18, 0, 34), than=(24, 6, 30), dau=(-22, 0, -44), hong=(.08, .26, -.16), tay_P=dict(o=(-.45, .55, -.55), ngon='thả lỏng'), tay_T='ra sau', chan_P='đứng, sau 0.05, gót 58, xoay 8', kieu='bật')),
        (3.6, dict(xoay=(0, 0, 0), than=(0, 0, 0), dau=(0, 0, 0), hong=(0, .05, -.03), tay='buông')), (4.5, dict(dang=_D))]),
    'bắt': dict(bpm=110, dai=4.5, nhip=[
        (0, dict(dang=_D)), (.9, dict(dang='tấn', dau=(-8, 0, 0), tay='ra trước, 85%, xoè, lòng trước, ra 0.06')), (1.5, dict(tay='ra trước, lên 0.12, xoè, lòng trước, ra 0.08', than=(12, 0, 0), hong=(0, .06, -.18))),
        (1.75, dict(tay='ra trước, 88%, cầm, lòng vào, ra 0.02', sk='bắt', kieu='dồn')), (2.3, dict(tay='ngực, cầm, trước 0.10, xuống 0.05', than=(16, 0, 0), dau=(20, 0, 0), hong=(0, -.10, -.28), kieu='bật')),
        (3.5, dict(hong=(0, 0, -.03), than=(2, 0, 0), dau=(6, 0, 0), chan='đứng', mat=dict(cuoi=.8)))]),
    'đẩy': dict(tua=True, bpm=76, lap=True, dai=4, di=(0, .8), nhip=[
        (0, dict(hong=(.03, 0, -.22), xoay=(28, 0, 5), than=(12, 0, -4), dau=(-22, 0, 0), tay='ra trước, 88%, lên 0.06, xoè, lòng trước, vào 0.02', chan_T=dict(dat=(0, .18, 0)), chan_P=dict(dat=(0, -.50, 0), got=40))),
        (.7, dict(chan_P=dict(dat=(0, -.50, 0), got=52), hong=(.04, 0, -.24))), (1.2, dict(chan_P=dict(dat=(-.02, .10, .09), got=25))), (1.8, dict(chan_P=dict(dat=(0, .56, 0)), hong=(0, 0, -.20), dau=(-14, 0, 0))),
        (2, dict(xoay=(30, 0, -5), than=(14, 0, 4), chan_T=dict(dat=(0, .18, 0), got=30))), (2.7, dict(chan_T=dict(dat=(0, .18, 0), got=52), hong=(-.04, 0, -.24), dau=(-24, 0, 0))), (3.2, dict(chan_T=dict(dat=(-.02, .60, .09), got=25))), (3.8, dict(chan_T=dict(dat=(0, .96, 0)), chan_P=dict(dat=(0, .30, 0), got=34), hong=(0, 0, -.20)))]),
    'kéo': dict(tua=True, bpm=80, lap=True, dai=4, di=(0, -.5), nhip=[
        (0, dict(hong=(0, -.10, -.20), xoay=(-16, 0, 0), than=(12, 0, 0), dau=(-4, 0, 0), tay_T='ra trước, nắm, lòng vào, vào 0.05', tay_P='ra trước, 82%, nắm, lòng vào, vào 0.05', chan_T=dict(dat=(0, .32, 0)), chan_P=dict(dat=(.05, -.22, 0)))),
        (1.4, dict(hong=(0, -.22, -.30), xoay=(-28, 0, 0), than=(4, 0, 0), dau=(8, 0, 0), tay_T='ra trước, 62%, nắm, lòng vào, vào 0.05', tay_P='ra trước, 45%, nắm, lòng vào, vào 0.02', kieu='dồn', mat=dict(nham_mat=.6))),
        (2.0, dict(chan_P=dict(dat=(.05, -.22, 0)), hong=(0, -.12, -.24))), (2.4, dict(chan_P=dict(dat=(.05, -.5, .08)), chan_T=dict(dat=(0, .32, 0)))), (2.8, dict(chan_P=dict(dat=(.05, -.72, 0)), xoay=(-20, 0, 0), hong=(0, .02, -.20), mat=dict(nham_mat=0))), (3.0, dict(chan_T=dict(dat=(0, .32, 0), got=-10))), (3.4, dict(chan_T=dict(dat=(0, .05, .08)))), (3.8, dict(chan_T=dict(dat=(0, -.18, 0))))]),
    'leo': dict(tua=True, bpm=80, lap=True, dai=4, tho=False, nhip=[
        (0, dict(hong=(.04, 0, .50), xoay=(6, 4, 4), than=(0, -8, -4), dau=(-24, 0, 8), tay_T='giơ cao, trước 0.35, nắm, lòng trước', tay_P='trước cao, xuống 0.45, nắm, lòng trước', chan_T='co cao', chan_P=dict(hang=(.05, .28, -.90)))),
        (1.2, dict(hong=(.02, 0, .60))), (2, dict(hong=(-.04, 0, .50), xoay=(6, -4, -4), than=(0, 8, 4), dau=(-24, 0, -8), tay_P='giơ cao, trước 0.35, nắm, lòng trước', tay_T='trước cao, xuống 0.45, nắm, lòng trước', chan_P='co cao', chan_T=dict(hang=(.05, .28, -.90)))), (3.2, dict(hong=(-.02, 0, .60)))]),
    'ngã': dict(bpm=100, dai=5.5, nhip=[
        (0, dict(dang=_D)), (.7, dict(than=(-10, 8, 0), dau=(-10, 0, 0), hong=(.04, -.10, .0), tay='dang ngang, lên 0.15, xoè', chan_P='đá trước, 0.0' if False else 'co gối', chan_T=_D, mat=dict(ham=.8, tron=1))),
        (1.2, dict(hong=(0, -.32, -.30), xoay=(-26, 0, 0), than=(16, 0, 0), dau=(16, 0, 0), tay='trước cao, xoè', chan_P=dict(hang=(.05, .75, -.55)), chan_T='đứng, trước 0.1, mũi 15')),
        (1.6, dict(hong=(0, -.75, -.86), xoay=(-34, 0, 0), than=(28, 0, 0), dau=(26, 0, 0), ap=1, tay='trước cao, 80%, xoè', chan=dict(hang=(.10, .86, .05)), kieu='dồn', sk='chạm đất')),
        (2.0, dict(hong=(0, -.80, -.86), xoay=(-62, 0, 0), than=(26, 0, 0), dau=(26, 0, 0), ap=1, chan=dict(hang=(.14, .80, .05)))),
        (2.8, dict(hong=(0, -.80, -.86), xoay=(-20, 0, 0), than=(18, 0, 0), dau=(4, 0, 0), ap=1, chan='đứng, sau 0.05, ra 0.12, mũi 8', tay='đùi')), (3.4, dict(dau=(8, 0, 20))), (3.8, dict(dau=(8, 0, -20))), (4.2, dict(dau=(8, 0, 12))), (4.8, dict(dau=(2, 0, 0), tay_P='gáy'))]),
    'lăn': dict(bpm=100, lap=True, dai=4, di=(-3.2, 0), tho=False, nhip=[
        (0, dict(hong=(0, 0, -.8), ap=1, xoay=(-90, 0, 0), khop={'hong': (0, 0, 0)}, than=(6, 0, 0), dau=(8, 0, 0), tay='giơ cao, vào 0.05, thả lỏng', chan=dict(hang=(-.04, .06, -.98), got=30))), (2, dict(hong=(0, 0, -.8), khop={'hong': (0, 0, -180)}, than=(-4, 0, 0), dau=(-6, 0, 0), kieu='đều')), (4, dict(kieu='đều'))]),
    'nhào lộn': dict(bpm=100, dai=5.5, nhip=[
        (0, dict(dang=_D, cho=(0, 0))), (1.0, dict(dang='ngồi xổm', cho=(0, 0), tay=dict(dat=(.05, .55, 0)), dau=(20, 0, 0), chan='đứng, ra 0.05, gót 30')),
        (1.6, dict(cho=(0, .35), hong=(0, .12, -.30), xoay=(88, 0, 0), than=(58, 0, 0), dau=(58, 0, 0), ap=1, tay='trước cao, ra 0.1', chan=dict(hang=(.03, .35, -.80), got=40), kieu='dồn')),
        (2.1, dict(cho=(0, 1.0), hong=(0, 0, -.70), xoay=(185, 0, 0), than=(66, 0, 0), dau=(50, 0, 0), ap=1, tay='bó gối', chan='co cao', kieu={'xoay': 'đều', 'cho': 'đều', '*': 'êm'})),
        (2.6, dict(cho=(0, 1.75), hong=(0, 0, -.70), xoay=(290, 0, 0), than=(62, 0, 0), dau=(40, 0, 0), ap=1, tay='bó gối', chan='co cao', kieu={'xoay': 'đều', 'cho': 'đều', '*': 'êm'})),
        (2.85, dict(ap=0)),      # lăn gần hết vòng thì hai chân đỡ, thân không tựa đất nữa
        (3.1, dict(cho=(0, 2.15), hong=(0, -.16, -.62), xoay=(372, 0, 0), than=(30, 0, 0), dau=(-16, 0, 0), ap=0, tay='ra trước, xuống 0.1', chan='đứng', kieu={'chan': 'dồn', '*': 'êm'})),
        (4.0, dict(cho=(0, 2.15), hong=(0, 0, .02), xoay=(360, 0, 0), than=(-6, 0, 0), dau=(-4, 0, 0), tay='giơ cao, ra 0.2, xoè', mat=dict(cuoi=1))), (5.0, dict(hong=(0, 0, -.015), than=(0, 0, 0), dau=(0, 0, 0), tay='buông'))]),
    'lộn trên không': dict(bpm=110, dai=5, nhip=[
        (0, dict(dang=_D)), (1, dict(hong=(0, -.08, -.38), xoay=(18, 0, 0), than=(16, 0, 0), dau=(-10, 0, 0), tay='ra sau', chan=_D)), (1.35, dict(hong=(0, 0, .09), xoay=(0, 0, 0), than=(-8, 0, 0), tay='giơ cao', chan='nhón, gót 58', kieu='dồn')),
        (1.95, dict(hong=(0, 0, 1.15), xoay=(-185, 0, 0), than=(50, 0, 0), dau=(30, 0, 0), tay='bó gối', chan='co cao', kieu={'hong': 'lên', '*': 'êm'}, mat=dict(cuoi=1))),
        (2.55, dict(hong=(0, -.05, -.02), xoay=(-352, 0, 0), than=(12, 0, 0), dau=(0, 0, 0), tay='dang ngang, trước 0.3', chan='đứng, gót 16', kieu={'hong': 'rơi', '*': 'êm'}, sk='chạm đất')),
        (2.95, dict(hong=(0, -.10, -.34), xoay=(-344, 0, 0), than=(18, 0, 0), dau=(-16, 0, 0), chan='đứng')), (3.9, dict(hong=(0, 0, 0), xoay=(-360, 0, 0), than=(-5, 0, 0), dau=(0, 0, 0), tay='giơ cao, ra 0.2')), (4.8, dict(than=(0, 0, 0), tay='buông'))]),
    'đánh võ vui': dict(bpm=116, dai=9, nhip=[
        (0, dict(dang='tấn', than=(4, 0, -10))), (.8, dict(xoay=(0, 0, -16), than=(4, 0, -16), dau=(0, 0, 30), tay_P='co ngực, sau 0.25', tay_T='thủ, trước 0.15')),
        (1.2, dict(xoay=(4, 0, 16), than=(6, 0, 24), dau=(0, 0, -38), hong=(.05, .10, -.26), tay_P='ra trước, nắm, lòng xuống', tay_T='co ngực, sau 0.25', kieu='bật nảy', sk='đấm')), (2.0, dict(xoay=(4, 0, 16), than=(6, 0, 24))),
        (2.4, dict(xoay=(4, 0, -16), than=(6, 0, -24), dau=(0, 0, 38), hong=(-.05, .10, -.26), tay_T='ra trước, nắm, lòng xuống', tay_P='co ngực, sau 0.25', kieu='bật nảy', sk='đấm')), (3.2, dict(xoay=(0, 0, 0), than=(4, 0, 0), dau=(0, 0, 0), hong=(.14, 0, -.10), tay='thủ', chan_T='đứng')),
        (3.7, dict(hong=(.17, -.02, -.05), xoay=(-6, 0, 0), chan_P='co cao')), (4.1, dict(xoay=(-20, 0, 10), than=(12, 0, 6), dau=(8, 0, -10), hong=(.17, .02, -.03), chan_P=dict(hang=(0, .97, .12), got=-10), tay_P='dang chéo xuống, sau 0.1, nắm', tay_T='thủ', kieu='bật', sk='đá')),
        (4.8, dict(hong=(.16, 0, -.06), xoay=(-4, 0, 0), chan_P='co cao')), (5.5, dict(dang='tấn')), (6.2, dict(than=(2, 0, 0), tay='khoanh, trước 0.12, lên 0.12, nắm', hong=(0, 0, -.18))), (7.0, dict(dang='tấn', hong=(0, 0, -.30), tay_T='dang ngang, lên 0.1, nắm', tay_P='trước cao, xoè, lòng trước', dau=(0, 0, 0), mat=dict(cuoi=.9), kieu='bật nảy')), (8.6, dict(hong=(0, 0, -.29)))]),
    'đá bóng': dict(bpm=110, dai=5, nhip=[
        (0, dict(dang=_D, cho=(0, 0))), (.9, dict(cho=(0, .45), chan_T='đứng, ra 0.05', chan_P=dict(dat=(0, -.45, 0), got=40), hong=(.08, .02, -.08), than=(8, 0, 0), dau=(18, 0, 0), tay='buông, ra 0.15')),
        (1.4, dict(hong=(.12, .02, -.10), xoay=(6, 0, -22), than=(2, 6, 26), chan_P=dict(hang=(.10, -.62, -.50), got=45), tay_T='trước cao, ra 0.3', tay_P='ra sau, ra 0.2', chan_T='đứng, ra 0.05')),
        (1.75, dict(hong=(.12, .06, -.05), xoay=(-6, 0, 10), than=(12, 4, -12), dau=(20, 0, 0), chan_P=dict(hang=(0, .35, -.92), got=30), kieu='dồn', sk='đá')),
        (2.15, dict(hong=(.12, .08, -.01), xoay=(-18, 0, 24), than=(18, 4, -26), dau=(4, 0, 0), chan_P=dict(hang=(-.05, .88, -.02), got=30), tay_T='ra sau, ra 0.3', tay_P='ra trước, ra 0.3', kieu='bật')),
        (2.9, dict(hong=(.10, 0, -.04), xoay=(0, 0, 0), than=(4, 0, 0), dau=(-4, 0, 0), chan_P='co gối')), (3.5, dict(dang=_D, tay='giơ cao, ra 0.15, nắm', hong=(0, 0, 0), dau=(-8, 0, 0), mat=dict(cuoi=1))), (4.8, dict(tay='giơ cao, ra 0.15, nắm, xuống 0.05'))]),
    'vẫy': dict(bpm=120, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, hong=(.05, 0, -.02), xoay=(0, -3, 0), than=(0, 7, 5), dau=(0, -9, -3), tay_P=dict(o=(.62, .18, .62), ngon='xoè', long='trước'), tay_T='buông', mat=dict(cuoi=.9))), (1, dict(tay_P=dict(o=(.22, .22, .80), ngon='xoè', long='trước'), than=(0, 4, 4), dau=(0, -5, -3))),
        (2, dict(tay_P=dict(o=(.62, .18, .62), ngon='xoè', long='trước'), than=(0, 7, 5), dau=(0, -9, -3))), (3, dict(tay_P=dict(o=(.22, .22, .80), ngon='xoè', long='trước'), than=(0, 4, 4), dau=(0, -5, -3)))]),
    'chỉ': dict(bpm=100, dai=4, nhip=[
        (0, dict(dang=_D)), (.6, dict(tay_P='co ngực', than=(2, 0, 8), dau=(0, 0, -6), hong=(-.02, -.05, -.04))), (1.1, dict(tay_P='ra trước, lên 0.12, chỉ, lòng xuống', than=(7, 0, 14), xoay=(2, 0, 5), dau=(-4, 0, -18), hong=(.0, .08, -.03), kieu='bật nảy', sk='chỉ')),
        (2.8, dict(tay_P='ra trước, lên 0.12, chỉ, lòng xuống', than=(6, 0, 13))), (3.7, dict(dang=_D))]),
    'vỗ tay': dict(bpm=126, lap=True, dai=2, tho=False, nhip=[
        (0, dict(dang=_D, tay=dict(o=(-.36, .58, .02), ngon='thẳng', long='vào'), hong=(.02, 0, -.045), than=(3, 0, 0), dau=(5, 3, 0), mat=dict(cuoi=.9), kieu='dồn', sk='vỗ')), (.5, dict(tay=dict(o=(.02, .60, .10), ngon='xoè', long='vào'), hong=(0, 0, -.01), than=(-1, 0, 0), dau=(-2, 0, 0))),
        (1, dict(tay=dict(o=(-.36, .58, .02), ngon='thẳng', long='vào'), hong=(-.02, 0, -.045), than=(3, 0, 0), dau=(5, -3, 0), kieu='dồn', sk='vỗ')), (1.5, dict(tay=dict(o=(.02, .60, .10), ngon='xoè', long='vào'), hong=(0, 0, -.01), than=(-1, 0, 0), dau=(-2, 0, 0)))]),
    'gật': dict(bpm=120, dai=4, nhip=[(0, dict(dang=_D)), (.4, dict(dau=(-9, 0, 0))), (.9, dict(dau=(20, 0, 0), than=(3, 0, 0))), (1.4, dict(dau=(-4, 0, 0), than=(1, 0, 0))), (1.9, dict(dau=(15, 0, 0), than=(2, 0, 0))), (2.6, dict(dau=(0, 0, 0), than=(0, 0, 0), mat=dict(cuoi=.6)))]),
    'lắc': dict(bpm=120, dai=4, nhip=[(0, dict(dang=_D)), (.5, dict(dau=(5, 0, 28), than=(0, 0, 4))), (1.1, dict(dau=(5, 0, -28), than=(0, 0, -4))), (1.7, dict(dau=(5, 0, 24), than=(0, 0, 3))), (2.3, dict(dau=(4, 0, -16), than=(0, 0, -2))), (3.0, dict(dau=(0, 0, 0), than=(0, 0, 0)))]),
    'khoanh tay': dict(bpm=90, dai=5, nhip=[
        (0, dict(dang=_D)), (.7, dict(tay_T='bụng, trước 0.15', tay_P='trước thấp', dau=(4, 0, 0))), (1.4, dict(tay_T='khoanh', tay_P='khuỷu kia, trước 0.04', than=(-5, 0, 0), dau=(-4, 0, 0), hong=(.04, .02, -.02), xoay=(0, -3, 0))), (3, dict(dau=(-4, 9, 0))), (4.4, dict(dau=(-2, 6, 4)))]),
    'nấu ăn': dict(bpm=100, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, than=(10, 0, 4), dau=(20, 0, -4), hong=(.03, 0, -.03), tay_T=dict(o=(.02, .62, -.42), ngon='cầm', long='vào'), tay_P=dict(o=(.12, .60, -.24), ngon='cầm', long='vào'))), (.5, dict(tay_P=dict(o=(-.10, .70, -.24), ngon='cầm', long='vào'), than=(12, 0, 7))),
        (1, dict(tay_P=dict(o=(-.28, .60, -.24), ngon='cầm', long='vào'))), (1.5, dict(tay_P=dict(o=(-.10, .50, -.24), ngon='cầm', long='vào'), than=(10, 0, 0))), (2, dict(tay_P=dict(o=(.12, .60, -.24), ngon='cầm', long='vào'), hong=(-.03, 0, -.03), dau=(18, 5, 4))),
        (2.5, dict(tay_P=dict(o=(-.10, .70, -.24), ngon='cầm', long='vào'), than=(12, 0, 7))), (3, dict(tay_P=dict(o=(-.28, .60, -.24), ngon='cầm', long='vào'))), (3.5, dict(tay_P=dict(o=(-.10, .50, -.24), ngon='cầm', long='vào'), than=(10, 0, 0)))]),
    'nếm thử': dict(bpm=90, dai=5, nhip=[(0, dict(dang=_D, tay_P='trước thấp, cầm', dau=(18, 0, 0))), (1.2, dict(tay_P='miệng, trước 0.15', dau=(8, 0, 0), than=(6, 0, 0))), (1.8, dict(tay_P='miệng', dau=(-4, 0, 0), mat=dict(nham_mat=.8))), (2.8, dict(tay_P='co ngực, cầm', dau=(-6, 7, 0), than=(-4, 0, 0))), (3.6, dict(tay_P='ra trước, 75%, ngón cái, lòng vào', dau=(2, 0, 0), mat=dict(nham_mat=0, cuoi=1), kieu='bật nảy')), (4.8, dict(dau=(0, 0, 0)))]),
    'gõ máy': dict(bpm=140, lap=True, dai=4, nhip=[
        (0, dict(dang='ngồi ghế', chan=_D, hong=(0, -.44, -.47), than=(9, 0, 0), dau=(9, 0, 3), tay_T=dict(o=(-.10, .60, -.36), ngon='cầm', long='xuống'), tay_P=dict(o=(-.10, .60, -.31), ngon='thả lỏng', long='xuống')))] +
        [(i * .5, {'tay_T': dict(o=(-.10 + .06 * math.sin(i * 2.1), .60, -.36 + .05 * (i % 2)), ngon='cầm' if i % 2 == 0 else 'thả lỏng', long='xuống'), 'tay_P': dict(o=(-.08 + .07 * math.cos(i * 1.7), .60, -.31 - .05 * (i % 2)), ngon='cầm' if i % 2 else 'thả lỏng', long='xuống')}) for i in range(1, 8)] + [(2, dict(dau=(7, 3, -5)))]),
    'uống nước': dict(bpm=80, dai=5, nhip=[
        (0, dict(dang=_D, tay_P='trước thấp, cầm, lòng vào')), (1, dict(tay_P='miệng, trước 0.12, xuống 0.05', dau=(6, 0, 0))), (1.6, dict(tay_P='miệng', dau=(-16, 0, 0), than=(-5, 0, 0), sk='uống')), (2.8, dict(tay_P='miệng, lên 0.10', dau=(-26, 0, 0), than=(-8, 0, 0), mat=dict(nham_mat=1))), (3.6, dict(tay_P='co ngực, cầm, trước 0.1', dau=(2, 0, 0), than=(2, 0, 0), mat=dict(nham_mat=0, cuoi=.8))), (4.5, dict(tay_P='trước thấp, cầm, lòng vào', dau=(0, 0, 0), than=(0, 0, 0)))]),
    'bơi': dict(tua=True, bpm=96, lap=True, dai=4, tho=False, di=(0, 1.6), nhip=[                # hông ở độ cao mặt nước do cảnh đặt: cao 0.9
        (0, dict(hong=(0, 0, .9), xoay=(82, 18, 0), than=(-6, 0, 0), dau=(-24, 0, 0), tay_T='giơ cao, thẳng', tay_P='ra sau, thẳng, xuống 0.2')), (1, dict(hong=(0, 0, .93), tay_T=dict(o=(.12, .72, -.25), ngon='thẳng'), tay_P=dict(o=(.42, -.45, .45), ngon='thả lỏng', khuyu='ngang'), dau=(-16, 0, -34))),
        (2, dict(hong=(0, 0, .9), xoay=(82, -18, 0), dau=(-24, 0, 0), tay_P='giơ cao, thẳng', tay_T='ra sau, thẳng, xuống 0.2')), (3, dict(hong=(0, 0, .93), tay_P=dict(o=(.12, .72, -.25), ngon='thẳng'), tay_T=dict(o=(.42, -.45, .45), ngon='thả lỏng', khuyu='ngang'), dau=(-20, 0, 6)))] +
        [(i * .5, {'chan_T': dict(hang=(0, .16 if i % 2 else -.20, -.96), got=45), 'chan_P': dict(hang=(0, -.20 if i % 2 else .16, -.96), got=45)}) for i in range(8)]),
    'bò': dict(bpm=100, lap=True, dai=4, di=(0, .5), tho=False, nhip=[
        (0, dict(dang='bò', tay_T=dict(dat=(.02, .50, 0), duoi_vai=True), tay_P=dict(dat=(.02, .25, 0), duoi_vai=True), chan_T='bò gối, sau 0.42', chan_P='bò gối, sau 0.17', hong=(.03, -.30, 0), than=(8, 0, 6), dau=(-70, 0, -6))),
        (1.2, dict(tay_P=dict(dat=(.02, .25, 0), duoi_vai=True), chan_T='bò gối, sau 0.57')), (1.6, dict(tay_P=dict(dat=(.03, .58, .12), duoi_vai=True))),
        (2, dict(tay_P=dict(dat=(.02, .75, 0), duoi_vai=True), chan_T='bò gối, sau 0.17', hong=(-.03, -.30, 0), than=(8, 0, -6), dau=(-70, 0, 6))),
        (3.2, dict(tay_T=dict(dat=(.02, .50, 0), duoi_vai=True), chan_P='bò gối, sau 0.57')), (3.6, dict(tay_T=dict(dat=(.03, .83, .12), duoi_vai=True)))]),
    'reo mừng': dict(bpm=132, lap=True, dai=2, tho=False, nhip=[
        (0, dict(dang=_D, hong=(0, 0, -.14), than=(6, 0, 0), dau=(-4, 0, 0), tay='giơ cao, 80%, nắm', chan=_D, mat=dict(cuoi=1, ham=.5))), (.35, dict(hong=(0, 0, .08), chan='nhón, gót 55', kieu='dồn')), (.8, dict(hong=(0, 0, .30), than=(-8, 0, 0), dau=(-12, 0, 0), tay='giơ cao, ra 0.15, nắm', chan=(0, -.05, .24), kieu={'hong': 'lên'})), (1.25, dict(hong=(0, 0, .03), chan='đứng, gót 22', kieu={'hong': 'rơi'})), (1.55, dict(hong=(0, 0, -.16), chan=_D))]),
    'nhún vai': dict(bpm=100, dai=3.5, nhip=[(0, dict(dang=_D)), (.7, dict(tay=dict(o=(.42, .42, -.42), ngon='xoè', long='lên'), dau=(0, 12, 0), than=(-3, 0, 0), hong=(0, 0, -.05), kieu='bật nảy')), (2.2, dict(tay=dict(o=(.42, .42, -.42), ngon='xoè', long='lên'), dau=(0, 13, 0))), (3.1, dict(dang=_D))]),
    'suy nghĩ': dict(bpm=70, lap=True, dai=6, nhip=[(0, dict(dang=_D, tay_P='cằm', tay_T='bụng, trước 0.05', hong=(.06, 0, -.03), xoay=(0, -4, 0), than=(3, 5, 0), dau=(6, -6, 8), mat=dict(nhin_z=.4))), (2.5, dict(dau=(-6, 5, 14))), (4.5, dict(dau=(2, 0, -10), hong=(.04, 0, -.03)))]),
    'chào khán giả': dict(bpm=80, dai=5, nhip=[(0, dict(dang=_D)), (1, dict(tay_P='dang chéo lên', tay_T='hông', than=(-6, 0, 0), dau=(-4, 0, 0), mat=dict(cuoi=1))), (2.2, dict(tay_P='bụng', tay_T='ra sau', xoay=(30, 0, 0), than=(30, 0, 0), dau=(14, 0, 0), hong=(0, -.14, -.08), chan_P='bước sau, trước 0.15')), (3.0, dict(xoay=(30, 0, 0), than=(31, 0, 0))), (4.2, dict(dang=_D))]),
    'trồng chuối': dict(bpm=100, dai=9, nhip=[
        (0, dict(dang=_D, cho=(0, 0))), (1.5, dict(dang='ngồi xổm', cho=(0, 0), tay='đất, trước 0.22')), (3, dict(cho=(0, .4), xoay=(180, 0, 0), than=(0, 0, 0), dau=(-16, 0, 0), tay='đất, sau 0.18', chan='duỗi')),
        (4, dict(chan='duỗi, ra 0.12', xoay=(182, 0, 0))), (5, dict(cho=(0, .4), chan='duỗi', xoay=(180, 0, 0), tay='đất, sau 0.18', mat=dict(cuoi=1))), (6.5, dict(dang='ngồi xổm', cho=(0, 0), tay='đất, trước 0.22')), (8, dict(dang=_D, cho=(0, 0)))]),
    'quét nhà': dict(bpm=90, lap=True, dai=4, di=(0, .7), nhip=[
        (0, dict(than=(22, 0, 14), dau=(10, 0, -6), tay_T='trước thấp, vào 0.1, nắm, lòng vào', tay_P='trước thấp, trước 0.12, xuống 0.12, vào 0.1, nắm, lòng vào', chan_T='bước trước, sau 0.08', chan_P='bước sau, trước 0.08')),
        (1, dict(than=(24, 0, -16), dau=(10, 0, 6), kieu={'than': 'dồn'})), (2, dict(than=(22, 0, 14), dau=(10, 0, -6), chan_P='bước trước, sau 0.08', chan_T='bước sau, trước 0.08')), (3, dict(than=(24, 0, -16), dau=(10, 0, 6), kieu={'than': 'dồn'}))]),
    # ── bốn chân ──
    '4 bắt tay': dict(than='bon_chan', bpm=90, dai=7, nhip=[
        (0, dict(dang=_D)), (1.5, dict(dang='ngồi')), (2.3, dict(tay_P=dict(hang=(0, .72, -.28), got=20), dau=(26, -8, 0), kieu='nảy')), (2.8, dict(tay_P=dict(hang=(0, .72, -.40), got=20))), (3.3, dict(tay_P=dict(hang=(0, .72, -.24), got=20))),
        (3.8, dict(tay_P=dict(hang=(0, .72, -.40), got=20))), (4.4, dict(tay_P=dict(hang=(0, .70, -.28), got=20), mat=dict(cuoi=1))), (5.3, dict(tay_P='đứng, sau 0.06', dau=(30, 0, 0)))]),
    '4 đứng thở': dict(than='bon_chan', bpm=60, lap=True, dai=6, nhip=[(0, dict(dang=_D, duoi=(20, 14, 6), dau=(0, 0, 6))), (1.5, dict(duoi=(20, -14, 6))), (3, dict(duoi=(20, 14, 6), dau=(4, 6, -10), tai=8)), (4.5, dict(duoi=(20, -14, 6), tai=0))]),
    '4 thu mình': lambda cui=1., co=None, **_: dict(than='bon_chan', bpm=110, dai=3, nhip=[(0, dict(dang=_D)), (.5, dict(dang=_D, hong=(0, 0, .03), dau=(-10, 0, 0))), (1.3, dict(dang='nằm', than=(46*cui, 0, 0), dau=(20*cui if co is None else co, 0, 0), hong=(0, 0, -.62), tay='đứng, sau 0.12', duoi=(0, 24, 0), mat=dict(nham_mat=1))), (3, dict(than=(46*cui, 0, 0), dau=(23*cui if co is None else co+3, 0, 0)))]),      # cui: gập lưng, co: cúi cổ (độ); dien_vien tự tìm hai số này theo từng con cho mõm vừa chạm đất
    '4 vẫy đuôi': dict(than='bon_chan', bpm=150, lap=True, dai=2, nhip=[(0, dict(dang=_D, duoi=(26, 46, 8), hong=(.02, 0, 0), dau=(-4, 0, 5), tai=6)), (1, dict(duoi=(26, -46, 8), hong=(-.02, 0, 0), dau=(-4, 0, -5)))]),
    '4 ngồi': dict(than='bon_chan', bpm=80, dai=4, nhip=[(0, dict(dang=_D)), (.6, dict(dau=(8, 0, 0), hong=(0, .02, -.05))), (2, dict(dang='ngồi', duoi=(-10, 12, 0))), (2.4, dict(hong=(0, .16, -.50))), (3, dict(dang='ngồi', duoi=(-6, -16, 0))), (3.6, dict(duoi=(-6, 14, 0)))]),
    '4 nằm': dict(than='bon_chan', bpm=80, dai=5, nhip=[(0, dict(dang=_D)), (1.2, dict(xoay=(10, 0, 0), hong=(0, -.02, -.22), tay='đứng, trước 0.25', dau=(-8, 0, 0))), (2.6, dict(dang='nằm', duoi=(-12, 18, 10))), (4, dict(dau=(14, 0, 0), duoi=(-12, 10, 10)))]),
    '4 lắc mình': dict(than='bon_chan', bpm=120, dai=5, nhip=[(0, dict(dang=_D)), (.7, dict(hong=(0, 0, -.10), dau=(18, 0, 0), chan='đứng, ra 0.10', tay='đứng, ra 0.10', mat=dict(nham_mat=1)))] +
        [(1 + i * .25, dict(xoay=(0, s * a * .7, 0), than=(0, s * a * .8, 0), dau=(10, -s * a * 1.5, 0), duoi=(20, -s * a * 1.6, 0), tai=s * a * 1.2)) for i, (s, a) in enumerate(zip([1, -1] * 5, (12, 22, 26, 26, 26, 24, 22, 16, 9, 4)))] + [(4, dict(dang=_D, dau=(-6, 0, 0), duoi=(20, 0, 0), tai=0, mat=dict(nham_mat=0)))]),
    '4 nhảy cóc': dict(than='bon_chan', bpm=110, lap=True, dai=2, di=(0, 1.8), tho=False, nhip=[      # ếch, cóc, thỏ
        (0, dict(hong=(0, 0, -.10), xoay=(0, 0, 0), dau=(0, 0, 0), chan=dict(dat=(0, 0, 0)), tay=dict(dat=(0, 0, 0)))), (.55, dict(hong=(0, -.25, -.16), xoay=(-8, 0, 0), chan=dict(dat=(0, 0, 0)), tay=dict(dat=(0, 0, 0)))),
        (.85, dict(hong=(0, -.20, .12), xoay=(-24, 0, 0), dau=(14, 0, 0), chan=dict(dat=(0, 0, 0), got=45), tay=dict(hang=(.05, .45, -.55), got=15))),
        (1.25, dict(hong=(0, .05, .55), xoay=(0, 0, 0), dau=(0, 0, 0), chan=dict(hang=(.10, -.65, -.60), got=50), tay=dict(hang=(.05, .60, -.50), got=0))),
        (1.62, dict(hong=(0, .10, .12), xoay=(14, 0, 0), dau=(-10, 0, 0), chan=dict(hang=(.05, -.10, -.75), got=20), tay=dict(dat=(0, 1.8, 0)), sk='chạm đất')), (1.85, dict(chan=dict(dat=(0, 1.8, 0))))]),
    '4 vồ': dict(than='bon_chan', bpm=110, dai=6, nhip=[
        (0, dict(dang=_D, cho=(0, 0))), (1, dict(dang='núp', cho=(0, 0), hong=(0, -.12, -.16), duoi=(16, 0, 0))), (1.4, dict(xoay=(12, 0, 5), duoi=(16, 24, 0))), (1.8, dict(xoay=(12, 0, -5), duoi=(16, -24, 0))), (2.2, dict(xoay=(13, 0, 0), hong=(0, -.16, -.24), cho=(0, 0), tay='đứng, trước 0.22', chan=_D)),
        (2.55, dict(cho=(0, .35), hong=(0, 0, .02), xoay=(-24, 0, 0), than=(-8, 0, 0), dau=(18, 0, 0), chan=dict(dat=(0, -.35, 0), got=40), tay=dict(hang=(0, .45, -.55), got=20))),
        (3.1, dict(cho=(0, 1.2), hong=(0, 0, .42), xoay=(4, 0, 0), than=(-4, 0, 0), dau=(0, 0, 0), chan=dict(hang=(0, -.62, -.62), got=40), tay=dict(hang=(.02, .80, -.35), got=0), kieu={'hong': 'lên', 'cho': 'đều', '*': 'êm'}, mat=dict(ham=.7))),
        (3.6, dict(cho=(0, 2.0), hong=(0, .02, .0), xoay=(22, 0, 0), than=(6, 0, 0), dau=(-10, 0, 0), tay='đứng, trước 0.22', chan=dict(hang=(0, -.10, -.55), got=30), kieu={'hong': 'rơi', 'cho': 'đều', '*': 'êm'}, sk='chạm đất')), (4.0, dict(cho=(0, 2.0), hong=(0, 0, -.18), xoay=(8, 0, 0), than=(4, 0, 0), dau=(6, 0, 0), chan='đứng, trước 0.1', tay='đứng, trước 0.22')), (5.2, dict(dang=_D, cho=(0, 2.0)))]),
    # ── chim, cá, côn trùng ──
    'chim vỗ cánh': lambda **k: dict(_bay(**k), than='chim'),
    'chim lượn': dict(than='chim', bpm=60, lap=True, dai=6, di=(0, 6), tho=False, nhip=[(0, dict(dang='bay', chan='duỗi, sau 0.45, lên 0.25', canh=(9, 4, 0), xoay=(54, 8, 0), hong=(.10, 0, 1.6), duoi=(0, 6, 0))), (3, dict(canh=(14, 2, 0), xoay=(54, -8, 0), hong=(-.10, 0, 1.72), duoi=(0, -6, 0)))]),
    'chim đậu': dict(than='chim', bpm=110, dai=6, nhip=[
        (0, dict(dang='bay', cho=(0, 0), chan='duỗi, sau 0.45, lên 0.25', canh=(40, 0, 0))), (.5, dict(canh=(-30, -10, 0), xoay=(40, 0, 0), dau=(-34, 0, 0))), (1, dict(cho=(0, 1.6), hong=(0, 0, 1.2), canh=(58, 0, 0), xoay=(8, 0, 0), dau=(-6, 0, 0), chan='đá trước, lên 0.1')), (1.4, dict(canh=(-18, -10, 0), hong=(0, 0, .75))), (1.8, dict(canh=(60, 0, 0), xoay=(-14, 0, 0))),
        (2.2, dict(cho=(0, 2.3), hong=(0, 0, .02), canh=(-8, -10, 0), chan='đứng', kieu={'hong': 'dồn', '*': 'êm'}, sk='chạm đất')), (2.5, dict(hong=(0, 0, -.22), xoay=(10, 0, 0), canh=(30, -10, 0), dau=(-8, 0, 0))), (3.4, dict(hong=(0, 0, 0), xoay=(0, 0, 0), dau=(0, 0, 0), canh=(-78, -10, 0))), (4.2, dict(dau=(0, 0, 40), kieu='bật')), (4.9, dict(dau=(0, 12, -36), kieu='bật')), (5.6, dict(dau=(0, 0, 0), kieu='bật'))]),
    'chim đi': dict(than='chim', bpm=130, lap=True, dai=2, tho=False, di=(0, .9), nhip=[
        (0, dict(canh=(-78, -10, 0), hong=(.05, 0, -.10), chan_T=(0, .22, 0), chan_P=dict(dat=(0, -.22, 0), got=35), dau=(12, 0, 0))), (.45, dict(chan_P=(0, .22, .30), hong=(.07, 0, -.04), dau=(-12, 0, 0), kieu={'dau': 'bật'})), (1, dict(chan_T=dict(dat=(0, .22, 0), got=35), chan_P=(0, .67, 0), hong=(-.05, 0, -.10), dau=(12, 0, 0))), (1.45, dict(chan_T=(0, .67, .30), hong=(-.07, 0, -.04), dau=(-12, 0, 0), kieu={'dau': 'bật'}))]),
    'cá bơi': lambda **k: dict(_ca_boi(**k), than='ca'),
    'côn trùng bay': lambda bpm=600, **k: dict(than='con_trung', bpm=bpm, lap=True, dai=20, tho=False, di=(0, 3), nhip=_gop(
        [(i, dict(canh=(55 if i % 2 else -28, 0, 14 if i % 2 else -14))) for i in range(20)] + [(0, dict(hong=(.12, 0, 1.5), xoay=(12, 6, 0), duoi=(-10, 0, 0))), (5, dict(hong=(0, 0, 1.68), xoay=(6, 0, 5))), (10, dict(hong=(-.12, 0, 1.5), xoay=(12, -6, 0), duoi=(-18, 0, 0))), (15, dict(hong=(0, 0, 1.62), xoay=(6, 0, -5)))]))}
for _k, _v in (('đi', ''), ('đi vui', 'vui'), ('đi buồn', 'buon'), ('đi rón rén', 'ron ren'), ('đi hiên ngang', 'hien ngang'), ('đi già', 'gia'), ('đi mệt', 'met'), ('đi giận', 'gian'), ('đi đều bước', 'deu buoc'),
               ('đi tập tễnh', 'be tap di'), ('chạy', 'chay'), ('chạy chậm', 'chay cham'), ('chạy trốn', 'chay tron'), ('nhảy chân sáo', 'nhay chan sao')):
    THU_VIEN[_k] = lambda kieu=_v, **k: di_bo(kieu, **k)
for _k, _v in (('4 đi', 'di'), ('4 nước kiệu', 'nuoc kieu'), ('4 phi', 'phi'), ('4 rình', 'rinh')):
    THU_VIEN[_k] = lambda kieu=_v, **k: dict(di_bon_chan(kieu, **k), than='bon_chan')

# ── cử chỉ bàn tay ── tay phải làm, muốn tay trái thì guong_xong(...) hoặc nv.lam(..., guong=True)
def _khoe(ngon, **k):
    return {**dict(o=(.36, .56, .12), ngon=ngon, long='trước', huong='lên'), **k}


_NGHIENG = dict(dang='đứng', than=(0, 3, 4), dau=(0, 7, -3), hong=(.03, 0, -.02))
CU_CHI = {     # tên: (dáng tay phải, dáng tay trái hoặc None, dáng người kèm theo, nút mặt)
    'ok': (_khoe('ok'), None, _NGHIENG, dict(cuoi=.8)),
    'ngón cái lên': (dict(o=(.06, .74, -.06), ngon='ngón cái', long='vào', huong='trước'), None, _NGHIENG, dict(cuoi=.9)),
    'ngón cái xuống': (dict(o=(-.02, .60, .02), ngon='ngón cái', long='trước', huong='vào', khuyu='ngang'), None, dict(dang='đứng', than=(3, -2, 3), dau=(6, -6, 4)), dict(buon=.6)),
    'chữ V': (_khoe('chữ V'), None, _NGHIENG, dict(cuoi=1)),
    'nắm đấm': (_khoe('nắm đấm', o=(.30, .50, .20)), None, dict(dang='đứng', than=(-3, 0, 5), dau=(-4, 0, -4)), dict(cuoi=.5)),
    'tim ngón tay': (_khoe('tim ngón tay', long=(-.72, .70, 0), huong=(-.15, .1, 1)), None, _NGHIENG, dict(cuoi=1)),
    'chỉ trỏ': (dict(o=(.04, .94, .10), ngon='chỉ', long='xuống', huong='trước'), None, dict(dang='đứng', than=(5, 0, 12), dau=(-2, 0, -14), hong=(0, .05, -.02)), {}),
    'gọi điện': (dict(o='tai', ngon='gọi điện', long='vào', huong=(-.12, .85, .50), diem='cái', khuyu=(.5, .1, -1), lech=(.03, .05, -.03)), None, dict(dang='đứng', dau=(2, -9, -4), than=(0, -3, 0)), dict(cuoi=.5)),
    'suỵt': (dict(o='miệng', ngon='chỉ', long='vào', huong='lên', diem='trỏ', lech=(-.03, .0, .07)), None, dict(dang='đứng', than=(7, 0, 0), dau=(5, 0, 0)), dict(tron=.5)),
    'chắp tay': (dict(giua=(0, .42, -.20), ngon='thẳng', long='vào', huong=(0, .30, 1), diem='lòng'), 'P', dict(dang='đứng', than=(5, 0, 0), dau=(12, 0, 0)), dict(nham_mat=.6)),
    'trái tim hai tay': (dict(giua=(.012, .50, -.02), ngon='nửa tim', long=(-.98, 0, -.17), huong=(-.17, 0, .98), diem='trỏ'), 'P', dict(dang='đứng', dau=(3, 8, 0), than=(-2, 0, 0)), dict(cuoi=1))}
for _i, _n in enumerate(('một ngón', 'hai ngón', 'ba ngón', 'bốn ngón', 'năm ngón'), 1):
    CU_CHI[f'đếm {_i}'] = (_khoe(_n), None, dict(dang='đứng', than=(0, 2, 3), dau=(0, 4, -2)), {})
CU_CHI_KHAC = {'like': 'ngón cái lên', 'thich': 'ngón cái lên', 'gio ngon cai': 'ngón cái lên', 'khong thich': 'ngón cái xuống', 'dislike': 'ngón cái xuống', 'hai ngon': 'chữ V', 'chu v': 'chữ V', 'tha tim': 'tim ngón tay', 'ban tim': 'tim ngón tay', 'trai tim': 'trái tim hai tay', 'tim hai tay': 'trái tim hai tay', 'suyt': 'suỵt', 'im lang': 'suỵt', 'goi dien thoai': 'gọi điện',
         'vai': 'chắp tay', 'cau nguyen': 'chắp tay', 'lac ngon tay': 'vẫy ngón', 'dem': 'đếm 1 tới 5', 'dem 1 den 5': 'đếm 1 tới 5', 'gio nam dam': 'nắm đấm', 'okay': 'ok',
         'chap tay': 'hai tay'}


def _tay_cu_chi(ten, sd):
    """(tay phải, tay trái hoặc None) của một cử chỉ, hợp với bàn tay của nhân vật; không làm được thì báo rõ."""
    if sd.loai != 'nguoi' or not sd.co_tay or _doan_loai(sd.khop) == 'bon_chan':
        raise ValueError(f'Nhân vật này không có hai tay nên không làm được "{ten}". Dùng người, thú đứng hai chân, robot.')
    p, t, *_ = CU_CHI[ten]; p = dict(p)
    so = len(_ngon_co(sd, 'P'))
    if so in (3, 4) and ten[:3] == 'đếm' and int(ten[-1]) > so:               # bàn tay ba, bốn ngón: thiếu bao nhiêu thì tay kia giơ nốt
        t2 = ('một ngón', 'hai ngón')[int(ten[-1]) - so - 1]; return _khoe('xoè'), _khoe(t2)
    if ten == 'suỵt' and 'nhan' not in _ngon_co(sd, 'P'):                     # thú có mõm: đưa ngón ra trước mõm
        p['lech'] = (-.02, .28, .13)
    for s, v in (('P', p), ('T', p if t == 'P' else t)):
        if v:
            try:
                _dang_ngon(sd, s, chuan(v['ngon']))
            except ValueError as e:
                raise ValueError(re.sub(r'dáng ".*?"', f'"{ten}"', str(e))) from None
    if t == 'P':                                                              # hai tay phải chạm nhau: dò chỗ cao thấp, gần xa hợp với bụng, mõm, tay ngắn
        kho = sd.__dict__.setdefault('_kho_hai', {})
        if ten not in kho:
            ds, (x, y0, z0) = [], p['giua']
            for z in (z0, z0 - .16, z0 - .32, z0 + .12):
                for y in (y0, y0 + .18, y0 - .15):
                    q = {**p, 'giua': (x, y, z)}; K = _giai([(0, {**CU_CHI[ten][2], 'tay': q})], 60., False, .1, (0, 0), sd, 0, 0); Rg, X = _fk(K, sd); D = []
                    for s in 'TP':
                        N = _ngon_goc(sd, s); e = _ngon_diem(N, _ngon_quay(N, _dang_ngon(sd, s, chuan(p['ngon']))), 'tro') if p['diem'] == 'trỏ' and 'tro' in N else np.array([.42 * sd.ban_tay, 0, -.5 * sd.r_tay])
                        if p['diem'] == 'trỏ' and f'ngon_tro_{s}_2' in X:
                            a, b = f'ngon_tro_{s}_1', f'ngon_tro_{s}_2'; m = np.array([1. if s == 'T' else -1., 1, 1]); D.append(X[b][0] + Rg[b][0] @ ((N['tro'][2] - N['tro'][1]) * m))
                        else:
                            D.append(X['co_tay_' + s][0] + Rg['co_tay_' + s][0] @ (e * [1 if s == 'T' else -1, 1, 1]))
                    ds.append((float(np.linalg.norm(D[0] - D[1])) / sd.ban_tay + .02 * len(ds), q))
            kho[ten] = min(ds, key=lambda u: u[0])
        ho, p = kho[ten]
        if ho > .55:
            raise ValueError(f'Tay nhân vật này ngắn, hai bàn tay không chạm được nhau nên không làm được "{ten}". Dùng "tim ngón tay" hoặc cử chỉ một tay.')
    return p, (p if t == 'P' else t)


def _nhip_cu_chi(ten, sd):
    sua = lambda d, **k: {**d, **k}
    if ten == 'đếm 1 tới 5':
        ds = [_tay_cu_chi(f'đếm {i}', sd) for i in range(1, 6)]; n = [(0, dict(dang='đứng'))]
        for i, (p, t) in enumerate(ds):
            n.append((1 + i, dict(tay_P=p, **({'tay_T': t} if t else {}), dau=(4, 4, -3), than=(1, 2, 3), sk=f'đếm {i + 1}'))); n.append((1.55 + i, dict(tay_P=p, dau=(-1, 4, -3))))
        return dict(nhip=n + [(7.4, dict(dang='đứng'))], bpm=100, dai=8)
    if ten == 'vẫy ngón':
        p = dict(_khoe('một ngón')); _dang_ngon(sd, 'P', 'mot ngon'); n = [(0, dict(dang='đứng'))]
        for i in range(6):
            x = 1 if i % 2 else -1; n.append((1 + i * .5, dict(tay_P=sua(p, o=(.36 + .05 * x, .56, .12), huong=(.55 * x, .1, 1)), dau=(2, 0, 9 * x), than=(3, 0, 2))))
        return dict(nhip=n + [(4.9, dict(dang='đứng'))], bpm=110, dai=5.6)
    p, t = _tay_cu_chi(ten, sd); kem, mat = CU_CHI[ten][2:]; hai = {'tay_P': p, **({'tay_T': t} if t else {})}
    gan = {k: 'trước thấp, trước 0.05' for k in hai}; n = [(0, dict(dang='đứng')), (.45, dict(gan, hong=(0, 0, -.035), than=(3, 0, 0))), (1.15, {**kem, **hai, 'mat': mat, 'kieu': 'êm' if t or p.get('diem') else 'nảy', 'sk': ten})]
    if ten in ('ok', 'ngón cái lên', 'ngón cái xuống', 'chữ V', 'nắm đấm', 'tim ngón tay'):                             # nhấn nhẹ thêm một lần
        n += [(2.0, {**hai}), (2.25, dict(tay_P=sua(p, lech=(0, .05, .05) if 'xuống' not in ten else (0, .04, -.07)), dau=(8, 5, -3))), (2.6, {**hai, 'dau': kem.get('dau', (0, 0, 0))})]
    return dict(nhip=n + [(3.6, {**kem, **hai}), (4.7, dict(dang='đứng', mat={k: 0 for k in mat}))], bpm=100, dai=5.2)


for _k in [*CU_CHI, 'đếm 1 tới 5', 'vẫy ngón']:
    THU_VIEN[_k] = (lambda ten: lambda sd=None, **k: {**_nhip_cu_chi(ten, sd or do_than()), **k})(_k)
CAC_CU_CHI = [*CU_CHI, 'đếm 1 tới 5', 'vẫy ngón']
TEN = {t: list(d for d in THU_VIEN if (d.startswith('4 ') if t == 'bon_chan' else d.startswith('chim ') if t == 'chim' else d.startswith('cá ') if t == 'ca' else d.startswith('côn ') if t == 'con_trung' else
                                      not d.startswith(('4 ', 'chim ', 'cá ', 'côn ')))) for t in THAN_MAU}
_KHAC = {'dung': 'đứng thở', 'tho': 'đứng thở', 'vay tay': 'vẫy', 'nhay': 'nhảy lên', 'ngoi xuong': 'ngồi', 'cui chao': 'cúi', 'nhat do': 'nhặt', 'gat dau': 'gật', 'lac dau': 'lắc', 'chay nhanh': 'chạy', 'danh vo': 'đánh võ vui', 'da banh': 'đá bóng', 'chi tay': 'chỉ', 'go may tinh': 'gõ máy',
         'te': 'ngã', 'chao': 'vẫy', 'uong': 'uống nước', 'dam da': 'đánh võ vui', 'an mung': 'reo mừng', 'dau hong': 'đứng thở'}
_TT = {t: {chuan(re.sub(r'^(4|chim|cá|côn trùng) ', '', d)): d for d in v} for t, v in TEN.items()}


def ten_dung(ten, than='nguoi'):
    """Tên trong thư viện ứng với tên người dùng gõ; None nếu không có."""
    k = chuan(ten); b = _TT.get(than, {}); return b.get(k) or next((d for d in TEN.get(than, ()) if chuan(d) == k), None) or (_KHAC.get(k) if than == 'nguoi' else None)


def nhip_cua(ten, than='nguoi', **nut):
    """Danh sách nhịp gốc của một mẫu trong thư viện, để sửa rồi đưa vào lam(**...). Trả dict(nhip, bpm, dai, lap, di, tho, than)."""
    than = _tim(than, LOAI, 'loại thân'); b = dict(_TT[than]); b.update({chuan(d): d for d in TEN[than]})
    if than == 'nguoi':
        b.update({k: v for k, v in _KHAC.items() if k not in b})
    elif 'dung tho' in b:
        b.setdefault('dung', b['dung tho'])
    v = THU_VIEN[_tim(ten, b, f'động tác cho {than}')]
    if callable(v):
        return dict({'than': than}, **v(**nut))
    r = dict(v, than=than); la = [k for k in nut if k not in ('bpm', 'dai', 'tho')]
    if la:
        raise ValueError(f'"{ten}" không có núm "{la[0]}". Muốn đổi thì lấy nhip_cua("{ten}") rồi sửa nhịp.')
    r.update(nut); return r


def lay(ten, than=None, so_do=None, **nut):
    """Lấy động tác trong thư viện, hợp với số đo nhân vật. nut: bpm=..., hoặc núm của DI, DI4 cho dáng đi."""
    sd = do_than(so_do, than); q = nhip_cua(ten, sd.loai, **nut, **({'sd': sd} if ten_dung(ten, sd.loai) in CAC_CU_CHI else {}))
    if q.get('nhip') is THU_VIEN['trồng chuối']['nhip'] and 'dau' in sd.bau:
        c, b = sd.bau['dau']; dinh = sd.khop['dau'][2] + c[2] + b[2] - sd.khop['vai_T'][2]
        if .93 * sd.tay < dinh + .02 * sd.cao:                                # tay ngắn hơn đầu: chống bằng đầu, hai tay xoè bên cạnh
            q['nhip'] = [(t, {k: ('giơ cao, ra 0.4, xoè' if k == 'tay' else v) for k, v in kd.items()} | ({'ap': 1} if 'xoay' in kd and kd['xoay'][0] > 90 else {})) for t, kd in q['nhip']]+[(2.7, dict(ap=0)), (5.4, dict(ap=0))]
            q['nhip'].sort(key=lambda m: m[0])      # chỉ tựa đầu khi đã dốc ngược; lúc còn ngồi xổm thì hai chân đỡ
    return lam(ten, so_do=sd, **q)


def _lenh(a):
    if not a or a[0] == 'huong_dan':
        print(__doc__)
    elif a[0] == 'ten':
        for t, v in TEN.items():
            print(f'{t}: ' + ', '.join(v))
    elif a[0] == 'xem':
        xem(lay(a[1], a[3] if len(a) > 3 else None), a[2]); print(a[2])
    elif a[0] == 'kiem':
        loi = 0
        for t, v in TEN.items():
            for d in v:
                x = lay(d, t); s = kiem(x); loi += len(s); print(('  ' if not s else 'X ') + bao_loi(x))
        print(f'{loi} lỗi'); return int(loi > 0)
    else:
        print('Lệnh: ten | huong_dan | xem "tên" tệp.png [loại thân] | kiem'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(_lenh(sys.argv[1:]))
