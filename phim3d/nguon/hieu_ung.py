"""Hiệu ứng và pha hành động: hạt khói bụi, chữ, màn hình, chuyển động kiểu hoạt hình.

    ho.tang_toc(2); ho.truot(4, 'trai'); ho.nhay(6); ho.phanh(9); ho.xoay(11)     # pha hành động của một xe
    p.hieu_ung(6, 'no', tai=ho); p.chu(6, 'BOOM!'); p.cham_lai(6, .8)              # thêm vào phim

Mọi thứ là hàm thuần của số khung: hạt chỉ ghi lúc sinh ra (chỗ, vận tốc, tuổi thọ), máy vẽ tính chỗ đứng theo tuổi,
nên vẽ lại khung nào cũng ra y hệt. app/web3d/hieu_ung.js vẽ; đường Blender chỉ có chuyển động, chữ, lóe sáng, viền tối.

canh.json có thêm khoá hieu_ung (off = vị trí byte trong canh.bin, float32 nếu không ghi khác):
  {hat:{off, n}       n bản ghi 28 số (xem HAT), gồm nhóm lần lượt: vết trên đường, hạt, hạt bay quanh máy
   nhom:off N*6       mỗi khung: đầu, cuối của từng nhóm (chỉ số bản ghi) có thể đang sống
   man:off N*24       số liệu màn hình mỗi khung (xem MAN)
   neo:off N*8*4      chỗ đứng (x, y, z, hướng) của tối đa 8 nhân vật, cho hạt gắn theo xe
   xe:[{ma_tran:off N*16, quay:off N, hop:[thấp nhất, cao nhất], banh:[[x, y, r, nửa bề dày], ...]}]   để nhòe chuyển động
   chu:{off, dau:off N*2 (bản ghi đầu, số bản ghi)}   mỗi bản ghi 12 số (xem CHU)      kieu:[[12 số]...] bảng màu chữ
   sdf:{off, co, n}   n ảnh 1 kênh 8 bit, co x co      khoi:{off, co, n}   n ảnh cụm khói RGBA 8 bit (pháp tuyến, độ dày, độ đặc)}
"""
import json, math, os, re, sys, unicodedata, zlib
import numpy as np
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
import chung, lai_xe

PHONG = os.path.join(chung.GOC, 'app', 'web', 'phong', 'be-vietnam-pro-{}-800-normal.woff2')
MUC = {'tat': 0., 'nhe': .5, 'vua': 1., 'ruc_ro': 1.6}
KHOI, HINH, SANG, VET, BIEU, LUA, VONG, BAY, MUA, VANH = range(10)      # cách vẽ một hạt; MUA: vệt nước rơi quanh máy, VANH: vòng nước nảy trên mặt đường
O_SDF, O_KHOI = 160, 128
HINH_TEN = ('tim', 'sao', 'than', 'hoi', 'mo_hoi', 'den', 'not_nhac', 'gian', 'ngu', 'la', 'canh_hoa', 'tuyet', 'giay', 'bong', 'giot', 'lap_lanh')
# biểu tượng trên đầu: (hình, màu trên, màu dưới, giây)
BIEU_TUONG = {'tim': ('tim', (1, .42, .55), (.95, .12, .32), 1.5), 'sao': ('sao', (1, .93, .35), (1, .68, .08), 1.3), 'cham_than': ('than', (1, .82, .2), (1, .36, .1), 1.1),
    'cham_hoi': ('hoi', (.45, .85, 1), (.12, .48, .95), 1.3), 'mo_hoi': ('mo_hoi', (.78, .95, 1), (.25, .68, 1), 1.2), 'bong_den': ('den', (1, .97, .5), (1, .78, .12), 1.6),
    'not_nhac': ('not_nhac', (.75, .55, 1), (.42, .22, .92), 1.5), 'gian': ('gian', (1, .42, .3), (.86, .1, .1), 1.2), 'ngu': ('ngu', (.75, .85, 1), (.4, .5, .95), 1.8),
    'nuoc_mat': ('giot', (.80, .96, 1), (.25, .68, 1), 1.5)}
TU_MAT = {'buon': 'nuoc_mat', 'ngac_nhien': 'cham_than', 'so': 'mo_hoi', 'gian': 'gian', 'ngu': 'ngu'}      # nét mặt -> biểu tượng tự hiện
NO_TAI_CHO = ('no', 'tia_lua', 'khoi', 'bui', 'nuoc', 'lua', 'phao_giay', 'lap_lanh')
QUANH_MAY = ('la', 'canh_hoa', 'tuyet', 'bong_bong', 'dom_sang', 'phao_giay')
MAN_HINH = ('loe_sang', 'rung_may', 'vach_toc')
TREN_TROI = ('phao_hoa',)      # nở trên trời, app tự chọn khoảng trời thấy được trong khung máy
MAU_PHAO = (((1, .24, .30), (1, .80, .25)), ((.20, .62, 1), (.75, .95, 1)), ((1, .70, .12), (1, .95, .62)), ((.95, .30, .85), (1, .72, .92)), ((.22, .85, .38), (.88, 1, .45)), ((.60, .38, 1), (1, .55, .75)))
MAU_SAC = {      # bão hòa, tương phản, nhuộm (đỏ, lục, lam), viền tối. Không tông nào được rút bớt màu: người xem tưởng phim hỏng. 'buon' là tên cũ, không đổi màu
    'thuong': (1.06, 1.03, (1, 1, 1), .10), 'ruc_ro': (1.2, 1.06, (1.02, 1, .99), .10), 'am': (1.1, 1.03, (1.06, 1, .9), .16), 'mat': (1.02, 1.03, (.93, 1, 1.07), .14),
    'vui': (1.18, 1.04, (1.04, 1.02, .95), .06), 'buon': (1.06, 1.03, (1, 1, 1), .10), 'cang_thang': (.95, 1.16, (1.05, .96, .92), .34), 'mo_mong': (1.05, .93, (1.05, .98, 1.06), .12)}
MAU_CHU = {      # đầu trên, đầu dưới, viền, khối nổi phía dưới
    'cam': ((1, .92, .3), (1, .47, .07), (.32, .07, .05), (.62, .13, .06)), 'do': ((1, .55, .32), (.93, .1, .14), (.29, .02, .07), (.52, .02, .09)),
    'xanh': ((.6, .97, 1), (.1, .56, .98), (.03, .13, .36), (.05, .24, .6)), 'la': ((.86, 1, .42), (.2, .75, .22), (.04, .24, .1), (.06, .4, .16)),
    'hong': ((1, .8, .93), (1, .32, .62), (.38, .04, .24), (.66, .08, .4)), 'tim': ((.88, .77, 1), (.52, .3, .97), (.16, .05, .37), (.28, .1, .6)), 'trang': ((1, 1, 1), (.86, .93, 1), (.08, .13, .27), (.14, .22, .42))}
CHO_CHU = {'giua': (0, .06), 'tren': (0, .62), 'duoi': (0, -.68), 'trai': (-.5, .3), 'phai': (.5, .3), 'tren_trai': (-.5, .62), 'tren_phai': (.5, .62)}

# bản ghi hạt, 28 số: chỗ sinh xyz, giờ sinh | vận tốc xyz, tuổi thọ | trọng lực, cản, cỡ đầu, cỡ cuối | màu đầu, độ đậm | màu cuối, góc
#                     | tốc độ quay, kiểu, ô hình, neo (0: đứng ngoài đời, k: gắn theo nhân vật thứ k) | mặt sàn, số ngẫu nhiên, viền, 0
# màn hình, 24 số: bão hòa, tương phản, nhuộm rgb, viền tối, quầng sáng, vạch tốc độ | lóe rgb, độ lóe, chỗ lấy nét (m), độ mờ nền, độ nhòe, nắng
#                | tâm vạch x y, nhòe tỏa, đồng hồ hạt | giờ thật của phim (cho biểu tượng), số thứ tự máy quay, 0...
SO_MAN = 24


def muot(k): k = np.clip(k, 0, 1); return k*k*(3-2*k)
def lo_xo(x, nhip=2.6, tat=5.5): return np.where(np.asarray(x) > 0, np.exp(-tat*np.maximum(x, 0))*np.sin(2*math.pi*nhip*np.maximum(x, 0)), 0.)      # bật qua lại rồi tắt dần
def bung(k):
    """0 -> 1, vọt quá đà rồi về."""
    k = min(1., max(0., k))-1; return 1+2.4*k**3+1.4*k*k
def bao(x, vao, het, ra):
    """Bật dần trong vao, giữ tới het, tắt dần trong ra."""
    return float(muot(x/max(vao, 1e-6))*(1-muot((x-het)/max(ra, 1e-6)))) if x > 0 else 0.
def _ti_le(): return min(16/9, float(getattr(sys.modules.get('phim'), 'TI_LE', 16/9)))      # app đặt trước khi dựng cảnh
def _nua_cao():
    """Nửa chiều cao khung, đơn vị là 9/16 bề ngang (khung 16:9 thì đúng bằng chiều cao)."""
    return 8/9/_ti_le()
def _ong_khung(): return 16/9*max(1., 1/_ti_le())
def _so(x, ten, a=-1e9, b=1e9):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return min(b, max(a, float(x)))
def _hat(*a): return np.random.Generator(np.random.PCG64(zlib.crc32('|'.join(map(str, a)).encode())))
def _bao_loi(p, loi):
    if loi not in p.nhac_hu: p.nhac_hu.append(loi)


# ───────────────────────── pha hành động của một nhân vật ─────────────────────────
class CuaNhanVat:
    """Các pha hành động. Gọi theo thứ tự nào cũng được, giây t là giây của phim. Thân, bánh, máy quay tự ăn khớp."""
    def _hd(s, loai, t, **k):
        t = _so(t, 'thời điểm')
        if not 0 <= t < s.p.giay: _bao_loi(s.p, f'pha {loai} của {s.ten} đặt ở giây {t:g}, ngoài đoạn dài {s.p.giay:g} giây')
        s.viec_hd.append(dict(loai=loai, t=t, **k)); return t

    def tang_toc(s, t, dai=1.6, them=8):
        """Phụt lửa bứt tốc: ghì xuống lấy đà, chồm đầu vọt đi nhanh thêm `them` m/giây trong `dai` giây rồi về tốc độ cũ. Chạy thêm khoảng them*dai mét."""
        s._hd('tang_toc', t, dai=_so(dai, 'dai', .6, 8), them=_so(them, 'them', 1, 14))

    def phanh(s, t, trong=.8, con=0):
        """Phanh cháy lốp từ giây t, sau `trong` giây còn `con` m/giây: chúi mũi, khói, vệt bánh, dừng thì bật ngược lại."""
        s._hd('phanh', t, dai=_so(trong, 'trong', .3, 3), con=_so(con, 'con', 0, 30))

    def truot(s, t, ben='trai', dai=1.3, goc=.55):
        """Trượt đuôi: mũi xe quay về phía `ben` ('trai' hoặc 'phai'), đuôi văng ra, khói lốp mù mịt, rồi bẻ lái về thẳng."""
        if ben not in ('trai', 'phai'): raise ValueError("ben phải là 'trai' hoặc 'phai'")
        s._hd('truot', t, dai=_so(dai, 'dai', .7, 4), goc=_so(goc, 'goc', .2, .9)*(1 if ben == 'trai' else -1))

    def nhay(s, t, cao=1.2, doc=True):
        """Bay qua dốc: ở giây t bánh trước lên dốc (app tự đặt con dốc), bay cao `cao` mét, đáp có nhún và bụi. Xe chạy chậm dưới 6 m/giây hoặc doc=False: nhảy tại chỗ. Trả về giây bánh chạm đất (tính theo tốc độ, cham_lai đã ghi trước đó)."""
        cao = _so(cao, 'cao', .2, 3); s._hd('nhay', t, cao=cao, doc=bool(doc)); return round(s._luc_dap(float(t), cao, doc), 2)

    def xoay(s, t, vong=1, trong=.9):
        """Quay tít `vong` vòng (số âm: chiều ngược lại) trong `trong` giây, xong hoa mắt."""
        vong = _so(vong, 'vong', -3, 3)
        if not round(vong): raise ValueError('vong phải là số vòng nguyên, vd 1 hoặc -2')
        s._hd('xoay', t, vong=round(vong), dai=_so(trong, 'trong', .5, 4))

    def lac_lu(s, t, den=None, nhip=120):
        """Lắc lư, nhún theo nhạc từ giây t tới giây den; nhip: số phách mỗi phút."""
        den = s.p.giay if den is None else _so(den, 'den'); s._hd('lac_lu', t, dai=max(.4, den-float(t)), nhip=_so(nhip, 'nhip', 50, 200))

    def giat_minh(s, t, bieu_tuong=True):
        """Giật mình nảy lên, mắt tròn, có dấu chấm than trên đầu."""
        s._hd('giat_minh', t); s.cam_xuc(max(0, t-.04), 'ngac_nhien', trong=.12)
        if bieu_tuong: s.bieu_tuong(t+.06, 'cham_than')

    def cham_ve(s, khac, t):
        """Hai xe chạy song song ghé vào cụng vè nhau một cái thay cho bắt tay. Chạm đúng giây t."""
        if khac not in s.p.nv or khac is s: raise ValueError('cham_ve cần một nhân vật khác, vd ho.cham_ve(te, 3)')
        t = _so(t, 'thời điểm')
        for a, b in ((s, khac), (khac, s)): a._hd('cham_ve', t, khac=b, chinh=a is s)

    def bieu_tuong(s, t, ten, to=1, dai=None):
        """Biểu tượng nảy lên trên đầu: tim, sao, cham_than, cham_hoi, mo_hoi, bong_den, not_nhac, gian, ngu, nuoc_mat."""
        if ten not in BIEU_TUONG: raise ValueError(f"không có biểu tượng '{ten}', chọn một trong: {', '.join(BIEU_TUONG)}")
        s.bieu.append((_so(t, 'thời điểm'), ten, _so(to, 'to', .3, 3), None if dai is None else _so(dai, 'dai', .3, 10)))

    # ── phần máy tính
    def _bay(s, t):
        """Máy bay đang ở cao bao nhiêu mét so với mặt đường (nút bay)."""
        q = s.nut.get((s.xe.name, 'bay')) if 'bay' in s.xe else None; return 6.*(s._gia_tri(*q, t) if q else float(s.xe.get('bay', 0.)))
    def _bat_dau_hd(s): s.viec_hd, s.bieu, s.mat_doi, s._bang, s.doc, s.vet, s.lan_cham = [], [], [], None, [], [], []

    def _moc_toc(s):
        """Mốc tốc độ đã gồm các cú phanh. Tới đầu phanh xe giữ tốc độ của mốc ngay trước, mốc viết cho sau đó không kéo ngược lên."""
        m = {}
        for a, v in s.moc_toc: m[a] = v
        for w in sorted((w for w in s.viec_hd if w['loai'] == 'phanh'), key=lambda w: w['t']): t = float(w['t']); v = m[max((a for a in m if a <= t), default=min(m))]; m[t] = v; m[t+w['dai']] = min(v, w['con'])
        return sorted(m.items())

    def _toc_goc(s, t):
        m = s._moc_toc(); return float(np.interp(t, [a for a, _ in m], [v for _, v in m]))

    def _luc_dap(s, t, cao, doc):
        """Giây chạm đất của cú nhảy bắt đầu ở giây t."""
        p = s.p; u = p.gio(t); v = s._toc_goc(t)+(s._nhanh_them(u+.05)-s._nhanh_them(u-.05))*10; K = s._do()
        if doc and v >= 6: d = Doc(0, 0, 1, v, cao); het = u+(d.het+(K['sau']-K['truoc'])/2)/v
        else: het = u+.16+2*math.sqrt(2*cao/13)
        return next((x for x in np.arange(t, t+12, 1/48) if p.gio(x) >= het), t+12.)

    def _xong_toc(s):
        """Chốt tốc độ khi mọi lệnh đã ghi: đang bay thì không phanh, không chậm lại (dời tới lúc đáp), rồi mới tính phanh. Đổi làn trúng lúc quay chậm thì xong muộn hơn."""
        for i, t, trong in s.lan_cham if s.p._cham else ():
            a, lan = s.moc_lan[i]; g = s.p.gio(t)+trong; ke = min((x for j, (x, _) in enumerate(s.moc_lan) if j != i and x >= a), default=1e9); s.moc_lan[i] = min(ke, max(a, float(np.interp(g, s.p._bg[1], s.p._bg[0])))), lan
        for w in sorted((w for w in s.viec_hd if w['loai'] == 'nhay' and w['doc']), key=lambda w: w['t']):
            a, v = w['t'], s._toc_goc(w['t'])
            if v < 6: continue
            b = s._luc_dap(a, w['cao'], True)+.05
            for q in s.viec_hd:
                if q['loai'] == 'phanh' and a-.1 < q['t'] < b: q['t'] = b
            if min(s._toc_goc(x) for x in np.linspace(a, b, 12)) < .9*v: s.moc_toc = [m for m in s.moc_toc if m[0] < a]+[(a, v), (b, v), (b+.8, s._toc_goc(b+.8))]+[m for m in s.moc_toc if m[0] > b+.8]
        s.moc_toc = s._moc_toc()
        for w in s.viec_hd:
            if w['loai'] == 'phanh' and s._toc_goc(w['t']) < 4: _bao_loi(s.p, f'{s.ten} phanh ở giây {float(w["t"]):g} khi gần như đứng yên nên không thấy gì')

    def _hop_mat(s):
        """Hộp quanh mắt và miệng, hệ gốc xe: chữ, biểu tượng tránh chỗ này."""
        if 'mat' not in s._do():
            r = s.xe; I = r.matrix_world.inverted(); P = [I @ o.matrix_world @ Vector(v) for o in r.children_recursive if o.type == 'MESH' and len(o.data.vertices) and re.search(r'_mat_[PT]\b|_NHANCAU_|_mi_tren_|_MITREN_|_ham_duoi|_(HAM|MOI|RANG)', o.name) for v in o.bound_box]
            K = s._kt; lo, hi = (np.min(P, 0), np.max(P, 0)) if P else (np.array([K['lo'][0]*.7, K['lo'][1], K['hi'][2]*.35]), np.array([K['hi'][0]*.7, K['lo'][1]*.5, K['hi'][2]*.9]))
            K['mat'] = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], (lo[1]+hi[1])/2) for z in (lo[2], hi[2])])
        return s._kt['mat']

    def _do(s):
        """Kích thước xe: hộp bao và các bánh, trong hệ của gốc xe."""
        if s._kt: return s._kt
        r = s.xe; chung.cap_nhat(s.p.cot); I = r.matrix_world.inverted(); lo, hi, banh = [], [], []
        for o in r.children_recursive:
            if o.type != 'MESH' or not len(o.data.vertices) or 'co_nguoi' in o: continue
            c = np.array([I @ o.matrix_world @ Vector(v) for v in o.bound_box]); a, b = c.min(0), c.max(0); lo.append(a); hi.append(b)
            if '_banh_' in o.name.lower() and not any(abs(q[0]-(a[0]+b[0])/2) < .1 and abs(q[1]-(a[1]+b[1])/2) < .1 for q in banh): banh.append([(a[0]+b[0])/2, (a[1]+b[1])/2, (b[2]-a[2])/2, (b[0]-a[0])/2])
        lo, hi = np.min(lo, 0), np.max(hi, 0); banh = banh or [[x, y, .4, .15] for x in (-.7, .7) for y in (-1, 1)]
        s._kt = dict(lo=lo, hi=hi, banh=[[float(v) for v in b] for b in banh], truoc=min(b[1] for b in banh), sau=max(b[1] for b in banh)); return s._kt

    def _nhanh_them(s, u):
        """Mét chạy thêm nhờ bứt tốc tới giờ hạt u."""
        q = 0.
        for v in s.viec_hd:
            if v['loai'] != 'tang_toc': continue
            x = u-s.p.gio(v['t'])
            if x <= 0: continue
            T = np.array([0, .22, .6, max(.65, v['dai']), max(.65, v['dai'])+.9]); V = np.array([0, -min(.3*v['them'], .8*max(0., s._toc_goc(v['t']))), v['them'], v['them'], 0])
            k = np.minimum(T, x); V2 = np.interp(k, T, V); q += float(((V2[1:]+V2[:-1])/2*np.diff(k)).sum())
        return q

    def _quang(s, t, goc):
        """goc(t): quãng đường khi không có hiệu ứng. Chậm lại thì mọi xe đi chậm theo."""
        if not s.p._cham and not any(v['loai'] == 'tang_toc' for v in s.viec_hd): return goc
        if s.p._cham:
            khoa = (tuple(s.moc_toc), len(s.p._cham))
            if s._bang is None or s._bang[0] != khoa:
                x = np.arange(-240, int(s.p.giay*240)+480)/240; m = {}
                for a, v in s.moc_toc: m[a] = v
                m = sorted(m.items()); v = np.interp(x, [a for a, _ in m], [b for _, b in m])*s.p._nhip(x); v[x < 0] = 0
                s._bang = khoa, x, np.r_[0, np.cumsum((v[1:]+v[:-1])/480)]
            goc = float(np.interp(t, s._bang[1], s._bang[2]))
        return goc+s._nhanh_them(s.p.gio(t))

    def _ghe_ngang(s, t):
        """Lệch ngang thêm (m, dương là trái): đuôi văng, ghé vào cụng vè."""
        d = 0.; u = None
        for v in s.viec_hd:
            if v['loai'] not in ('truot', 'cham_ve', 'bi_no', 'va'): continue
            if u is None: u = s.p.gio(t)
            x = u-s.p.gio(v['t'])
            if v['loai'] == 'truot': d -= math.copysign(.45, v['goc'])*bao(x, .5, v['dai'], .6)
            elif v['loai'] == 'va': d += v['dau']*.8*v['manh']*float(muot(x/.35)) if v['truc'] == 'ngang' else 0.
            elif v['loai'] == 'bi_no': d += v['phia']*.75*v['manh']*bao(x, .2, .55, .9)
            elif -.45 < x < 1.2 and not v.get('xa'):
                if 'gap' not in v:      # khoảng hở giữa hai vè lúc chạm
                    a, b = s._do(), v['khac']._do(); c = s._chieu(v['t']) or 1; la, lb = s._lan(v['t'])*c, v['khac']._lan(v['t'])*c; h = lb-la; phia = 1 if h > 0 else -1
                    v['gap'] = phia*(abs(h)-(a['hi'][0] if phia > 0 else -a['lo'][0])-(-b['lo'][0] if phia > 0 else b['hi'][0]))/2
                    ds = abs((s.s0+s._s(v['t']))-(v['khac'].s0+v['khac']._s(v['t'])))
                    if not .02 < abs(v['gap']) < 2.2 or v['gap']*phia < 0 or ds > 3.5:
                        v['xa'] = True
                        if v['chinh']: _bao_loi(s.p, f"{s.ten} và {v['khac'].ten} không cụng vè được ở giây {v['t']:g}: phải chạy song song, hai tâm lệch dọc dưới 3 m (đang {ds:.1f} m), hở ngang dưới 4 m")
                        continue
                k = (x+.45)/.45; d += v['gap']*(k**3-1.8*k*k*(1-k)) if x < 0 else v['gap']*(1-bung(x/.8))
        return d

    def _tu_the(s, t, P, xoay, v):
        """Chồng pha hành động lên chỗ đứng của xe. Trả về (chỗ, góc Euler, co giãn xyz, cộng thêm cho nút, trên không 0..1, mét lăn thêm của bánh)."""
        u = s.p.gio(t); cao, ngua, quay, co, dai, lan, khong, lat, lat_x = 0., 0., 0., 1., 1., 0., 0., 0., 0.; nut = dict(lai=0., nhun=0., nghieng=0., chui=0.); K = s._do(); q0 = s.s0+s._s(t); rong_ = 1.
        for w in s.viec_hd:
            x = u-s.p.gio(w['t']); L = w['loai']
            if L == 'tang_toc' and x > 0:
                D = max(.65, w['dai']); ghi = math.sin(math.pi*min(1, x/.24))*(x < .24); vot = bao(x-.2, .22, .3, .7); chay = bao(x-.2, .3, D, .5)
                co *= 1-.1*ghi; dai *= 1+.07*chay+.05*vot; ngua -= .15*vot+.02*chay; nut['chui'] += .05*ghi-.03*chay+.06*float(lo_xo(x-D-.2, 1.6, 4)); lan += 5*float(muot(x/.5))
            elif L == 'phanh' and x > 0:
                t1 = w['t']; D = s.p.gio(t1+w['dai'])-s.p.gio(t1); k = bao(x, .12, D, .08); nut['chui'] += .11*k-.12*float(lo_xo(x-D, 1.9, 5)); co *= 1-.05*k+.05*float(lo_xo(x-D, 1.9, 5)); quay += .012*math.sin(x*14)*k
                lan -= .85*(s._s(min(t, t1+w['dai']))-s._s(t1)) if t > t1 else 0
            elif L == 'truot' and x > 0:
                D, g = w['dai'], w['goc']; k = bao(x-.12, .38, D-.3, .42); quay += g*k+.012*math.sin(x*17)*k-.16*g*math.sin(math.pi*min(1, x/.24))*(x < .24)-.32*g*float(lo_xo(x-D-.05, 1.5, 4.5))
                nut['nghieng'] -= math.copysign(.10, g)*k; nut['lai'] -= math.copysign(.42, g)*k; co *= 1-.03*k; lan += 4*float(muot(x/D))
            elif L == 'xoay' and x > -.0:
                D, n = w['dai'], w['vong']; k = x/D
                if k < 1.6:
                    lay = -.16*math.sin(math.pi*min(1, k/.18)) if k < .18 else 0.; e = float(muot((k-.12)/.88)); quay += math.copysign(1, n)*lay+2*math.pi*n*e+math.copysign(.22, n)*float(lo_xo(x-D, 1.6, 5))
                    cao += .28*math.sin(math.pi*min(1, max(0, (k-.12)/.88))); khong = max(khong, .6*(.15 < k < .95)); co *= 1-.12*math.sin(math.pi*min(1, k/.18))*(k < .18)-.10*float(lo_xo(x-D, 2.6, 6)); nut['nghieng'] -= math.copysign(.07, n)*bao(x, .2, D-.2, .2)
                else: quay += 2*math.pi*n
            elif L == 'nhay' and not w.get('qua_doc'):
                if 0 < x: h, c, tr = _nhay_cho(x, w['cao']); cao += h; co *= c; khong = max(khong, tr); nut['chui'] -= .05*tr
            elif L == 'giat_minh' and x > 0: h, c, tr = _nhay_cho(x, .32, .07); cao += h; co *= c; khong = max(khong, tr); nut['chui'] -= .05*tr
            elif L == 'lac_lu' and x > 0:
                k = bao(x, .35, w['dai']-.3, .4); f = x*w['nhip']/60; nut['nghieng'] += .13*k*math.sin(math.pi*f); quay += .13*k*math.sin(math.pi*f+.5); n_ = abs(math.sin(math.pi*f)); co *= 1+k*(.13*n_-.07); cao += .13*k*n_
            elif L == 'cham_ve' and not w.get('xa') and -.45 < x < 1.2:
                g = math.copysign(1, w.get('gap', 1)); nut['nghieng'] += g*(.09*math.sin(math.pi*(x+.45)/.45*1.) if x < 0 else -.11*float(lo_xo(x, 1.7, 5))); co *= 1-.07*float(lo_xo(x, 2.4, 6))
            elif L == 'va' and x > 0: k, c, h, n_, g, tr = _va_vui(x, w); cao += h; co *= c; khong = max(khong, tr); nut['chui'] += n_; quay += g; dai *= k if w['truc'] == 'dai' else 1; rong_ *= 1 if w['truc'] == 'dai' else k
            elif L == 'bi_no' and x > 0:      # nổ sát bên: bánh phía nổ nhấc bổng, xe nghiêng ra ngoài, bẹt rồi giãn, rơi xuống còn chao
                m, g = w['manh'], w['phia']; k = min(1, x/.62); lat += g*m*(.27*math.sin(math.pi*k**.6)-.05*float(lo_xo(x-.62, 2., 5))); lat_x = g; cao += .5*m*4*k*(1-k); khong = max(khong, float(k < 1)); quay -= g*.10*m*math.sin(math.pi*min(1, x/.9))
                co *= 1-.26*m*math.exp(-9*x)*math.cos(2*math.pi*2.2*x)-(.18*m*math.exp(-8*(x-.62))*math.cos(2*math.pi*2.5*(x-.62)) if x > .62 else 0)
        if 'bay' in s.xe: khong = max(khong, min(1., s._bay(t)))      # đã rời đất: hết bụi bánh, hết xóc đường
        cao0 = cao; zd = doc_a = zt_ = zs_ = 0.
        for d in s.doc if s._chieu(t) == 1 else ():      # dốc: trục trước, trục sau đi theo cùng một đường cong nên không cạ dốc
            con = float(muot(v*.15/(s.p.gio(t+.15)-u)/d.v*1.4)); zt, tt, _ = d.tai(q0-K['truoc'], con); zs, ts, x = d.tai(q0-K['sau'], con)
            if zt or zs or tt or ts:
                if (zt+zs)/2 >= zd: zd, zt_, zs_ = (zt+zs)/2, zt, zs; doc_a = -math.atan2(zt-zs, K['sau']-K['truoc'])      # hai dốc sát nhau: theo cái cao hơn, không cộng
                khong = max(khong, min(tt, ts))
            dap = (q0-K['sau']-d.het)/max(d.v, 1)
            if dap > 0: co *= 1-.24*con*math.exp(-7*dap)*math.cos(2*math.pi*2.3*dap); nut['chui'] += .05*con*float(lo_xo(dap, 2., 6))
            elif tt or ts: co *= 1+.05*min(tt, ts)
        if 'co_xe' in s.xe and K['hi'][2] > 3.4: co, dai, rong_ = (1+(x-1)*.3 for x in (co, dai, rong_))      # khổng lồ thì nặng: bẹp, giãn ít, người ngồi trên lưng không bị hất
        cao = cao0+zd; P = Vector(P); a, _, h = xoay; h += quay; R = lambda x, y, z: Vector((x*math.cos(h)-y*math.sin(h), x*math.sin(h)+y*math.cos(h), z)); b = 1/math.sqrt(max(co, .3)*dai)
        if ngua:      # chồm quanh trục bánh sau, chúi quanh trục bánh trước: bánh kia nhấc chứ không lún
            y = K['sau'] if ngua < 0 else K['truoc']; P += R(0, y-y*math.cos(ngua), 0); cao -= y*math.sin(ngua)
        if doc_a: y = (K['truoc']+K['sau'])/2; P += R(0, y-y*math.cos(doc_a), 0); cao -= y*math.sin(doc_a)
        if ngua or doc_a: q = b*dai*math.sin(ngua+doc_a); cao += max(0, zt_-cao-K['truoc']*q, zs_-cao-K['sau']*q)      # không trục nào thấp hơn mặt đường, mặt dốc
        if lat: x = lat_x*abs(K['banh'][0][0]); P += R(x-x*math.cos(lat), 0, 0); cao += abs(x*math.sin(lat))
        P.z += cao; return P, (a*math.cos(quay)+ngua+doc_a, lat-a*math.sin(quay), h), (b*rong_, b*dai, co), nut, khong, lan


def _nhay_cho(x, cao, lay=.16):
    """Nhảy tại chỗ: khuỵu xuống, bật lên, rơi, bẹp rồi nảy. Trả về (độ cao, co giãn, trên không)."""
    if x < lay: return 0., 1-.2*math.sin(math.pi/2*x/lay), 0.
    g = 13.; T = 2*math.sqrt(2*cao/g); y = x-lay
    if y < T: k = y/T; return 4*cao*k*(1-k), 1+.1*abs(1-2*k)-.2*max(0, 1-y/.05), 1.
    y -= T; return 0., 1-.22*math.exp(-8*y)*math.cos(2*math.pi*2.6*y), 0.


def _va_vui(x, w):
    """Húc nhau: thân bẹp theo hướng húc, méo một lúc rồi bật phồng lại. Trả về (bẹp dọc, cao thấp, nảy, chúi, lắc, trên không)."""
    m = w['manh']; meo = .30*m*(1-math.exp(-x*60))*(math.exp(-7*x)*.55+.45 if x < .8 else 0.)+(-.13*m*math.exp(-6*(x-.8))*math.cos(2*math.pi*2.6*(x-.8)) if x >= .8 else 0.)
    k = min(1., x/.42); h = .5*m*4*k*(1-k); y = x-.42; c = 1+.16*m*math.exp(-9*x)-(.16*m*math.exp(-8*y)*math.cos(2*math.pi*2.5*y) if y > 0 else 0.)
    return 1-meo, c, h, w['dau']*(.17 if w['truc'] == 'dai' else 0.)*m*math.exp(-5*x)*math.cos(2*math.pi*1.6*x), .11*m*float(lo_xo(x, 1.5, 3.2)), float(k < 1 and x > .04)


def cho_no(n):
    """Chỗ nổ mặc định: bên hông phía lề của xe n, hệ gốc xe."""
    K = n._do(); return (K['lo'][0]-.9 if n._lan(0)*n._chieu(0) < 0 else K['hi'][0]+.9, K['hi'][1]*.75, 1.5)


class Doc:
    """Con dốc: s mét bắt đầu, lan làn giữa. Đường cong độ cao theo mét: lên dốc, bay, nảy một cái."""
    DAI, CAO, G = 3.6, .8, 10.5
    def __init__(d, s, lan, rong, v, bay): d.s, d.lan, d.rong, d.v = s, lan, rong, v; d.vz = math.sqrt(2*d.G*bay); d.T = (d.vz+math.sqrt(d.vz**2+2*d.G*d.CAO))/d.G; d.het = s+d.DAI+v*d.T; d.nay = .34
    def tai(d, q, con=1.):
        """(độ cao, đang bay 0/1, giây sau khi đáp) của bánh ở mét q. con: phần tốc độ còn lại so với lúc nhảy, xe phanh ngay lúc đáp thì hết nảy chứ không treo."""
        x = q-d.s
        if x <= 0: return 0., 0., -1
        if x < d.DAI: return d.CAO*x/d.DAI, 0., -1
        t = (x-d.DAI)/d.v
        if t < d.T: return d.CAO+d.vz*t-d.G*t*t/2, 1., -1
        t -= d.T; k = t/d.nay; return (.16*con*4*k*(1-k), .5*con, t) if k < 1 else (0., 0., t)
    KIEU = {      # mặt, má, vạch; ván: các tấm ngang
        'pho': ((1., .32, .05), (.07, .10, .26), (1., .80, .22), None), 'go': ((.60, .33, .13), (.30, .15, .06), (.96, .86, .62), (.72, .43, .19)),
        'cat': ((.78, .47, .24), (.50, .25, .13), (.98, .84, .58), (.88, .58, .32)), 'tuyet': ((.80, .90, 1.), (.34, .52, .78), (1., .45, .12), None)}
    def dung(d, p):
        """Mặt dốc có mũi tên, chân xòe ra. Rừng: ván gỗ; sa mạc: đá cát; phố: dốc đua sọc vàng. Trả về vật để cất đi khi máy đã cắt sang chỗ khác."""
        c = chung; w = d.rong/2; r = w+.24; L, H = d.DAI, d.CAO; kieu = 'pho' if p.loai_bc == 'pho' and not p.mon_bc.get('tuyet') else 'tuyet' if p.mon_bc.get('tuyet', 0) > 30 else 'cat' if p.mon_bc.get('kieu_cay') == 'xuong_rong' else 'go' if p.loai_bc == 'rung' else 'pho'
        mat, ma, vach, van = d.KIEU[kieu]; V = [(-w, 0, 0), (w, 0, 0), (r, -L-.1, 0), (-r, -L-.1, 0), (w, -L, H), (-w, -L, H)]
        F = [(0, 1, 4, 5), (1, 2, 4), (0, 5, 3), (3, 5, 4, 2)]; k = [0, 1, 1, 1]
        def o(y, z=.012): return Vector((0, -y, H*y/L+z))
        def tam(P, m): n = len(V); V.extend(tuple(q) for q in P); F.append((n, n+1, n+2, n+3)); k.append(m)
        if van:
            for i in range(0, 8, 2): y = L*i/8+.03; tam([o(y, .006)+Vector((-w, 0, 0)), o(y, .006)+Vector((w, 0, 0)), o(y+L/8-.06, .006)+Vector((w, 0, 0)), o(y+L/8-.06, .006)+Vector((-w, 0, 0))], 3)
        for i in range(3):
            y = .5+i*1.0
            for a in (-1, 1): P = [o(y+b)+Vector((a*x, 0, 0)) for x, b in ((0, .55), (w*.6, 0), (w*.6, .36), (0, .91))]; tam(P if a < 0 else P[::-1], 2)
        if not van:
            for i in range(4): x0 = -w+.18+i*(d.rong-.36)/4; b = (d.rong-.36)/8; tam([(x0, -L-.105, .1), (x0+b, -L-.105, .1), (x0+b*1.9, -L-.03, H-.1), (x0+b*.9, -L-.03, H-.1)], 2)
        else:
            for z in (.25, .5): tam([(-w-.1, -L-.1, H*z), (w+.1, -L-.1, H*z), (w+.05, -L-.08, H*z+.07), (-w-.05, -L-.08, H*z+.07)], 3)
        for a in (-1, 1): tam([(a*w, 0, .02), (a*(w-.14), 0, .02), (a*(w-.14), -L, H+.02), (a*w, -L, H+.02)], 2)
        T = f'HU_Doc_{kieu}_'; m = c.mesh('HU_Doc', V, F, [c.vat_lieu(T+t, x, .55) for t, x in (('mat', mat), ('ma', ma), ('vach', vach), ('van', van or mat))], k, muot=False)
        P, h = p.duong(d.s); P2, _ = p.duong(d.s+L); doc = -math.atan2(P2.z-P.z, L)
        return c.vat_the('HU_Doc', m, p.cot, vi_tri=P+Vector((math.cos(h), math.sin(h), 0))*d.lan, xoay=(doc, 0, h))


# ───────────────────────── phim ─────────────────────────
class CuaPhim:
    def _bat_dau_hu(s, boi_canh, muc=None):
        s._viec_hu, s._chu, s._cham, s._mau, s._mo, s.nhac_hu, s.su_kien, s._ghi_may, s._tt_may, s._quay, s._ong, s._net = [], [], [], [], [], [], [], [], {}, {}, {}, {}
        s.muc = muc if muc in MUC else 'vua'; s._k = MUC[s.muc]
        m = s.rieng.get(boi_canh, {}) if isinstance(boi_canh, str) else {}; s.loai_bc = m.get('loai') or (boi_canh if isinstance(boi_canh, str) else 'pho'); s.mon_bc = m.get('gia_tri') or {}; s._tc, s._kho_chu, s._may_k = {}, {}, None
        s.hu = None

    # ── lệnh cho cảnh
    def hieu_ung(s, t, ten, tai=None, to=1, dai=None, lech=None, mau=None):
        """Một hiệu ứng ở giây t. tai: nhân vật hoặc tọa độ. lech=(x, y, z): lệch tính theo xe, y âm là phía trước. to: độ lớn. dai: kéo dài mấy giây."""
        t, to = _so(t, 'thời điểm'), _so(to, 'to', .2, 3); dai = None if dai is None else _so(dai, 'dai', .1, 300)
        nv = tai if tai in s.nv else None
        if ten in BIEU_TUONG:
            if nv is None: raise ValueError(f"biểu tượng '{ten}' cần tai=nhân vật")
            return nv.bieu_tuong(t, ten, to, dai)
        if ten not in NO_TAI_CHO+QUANH_MAY+MAN_HINH+TREN_TROI: raise ValueError(f"không có hiệu ứng '{ten}', chọn một trong: {', '.join(dict.fromkeys(NO_TAI_CHO+QUANH_MAY+MAN_HINH+TREN_TROI))}, {', '.join(BIEU_TUONG)}")
        if tai is None and ten in NO_TAI_CHO and ten not in QUANH_MAY: raise ValueError(f"hiệu ứng '{ten}' cần tai=nhân vật hoặc tai=(x, y, z)")
        if tai is not None and nv is None:
            try: tai = Vector([_so(v, 'tai') for v in tai])
            except TypeError: raise ValueError('tai phải là nhân vật do p.them(...) trả về, hoặc tọa độ (x, y, z)') from None
            if len(tai) != 3: raise ValueError('tai cần đủ ba số (x, y, z)')
        if lech is not None: lech = tuple(_so(v, 'lech') for v in lech)
        if mau is not None: mau = tuple(_so(v, 'mau', 0, 1) for v in mau)[:3]
        if mau is not None and len(mau) != 3: raise ValueError('mau cần đủ ba số (đỏ, lục, lam) từ 0 đến 1')
        if len(s._viec_hu) >= 60: raise ValueError('quá nhiều hiệu ứng trong một cảnh (tối đa 60)')
        if not 0 <= t < s.giay: _bao_loi(s, f"hiệu ứng '{ten}' đặt ở giây {t:g}, ngoài đoạn dài {s.giay:g} giây")
        s._viec_hu.append(dict(t=t, ten=ten, tai=tai, to=to, dai=dai, lech=lech, mau=mau))

    def chu(s, t, loi, dai=None, kieu=None, cho=None, mau=None, to=1, tai=None):
        """Chữ hoạt hình nảy vào khung. kieu: 'no' (bật tung), 'vut' (lướt ngang), 'ten' (tên phim, từng chữ rơi xuống), 'phu' (chữ nhỏ). cho: giua, tren, duoi, trai, phai, tren_trai, tren_phai, hoặc (x, y) từ -1 đến 1. tai: bám theo nhân vật."""
        t = _so(t, 'thời điểm'); loi = ' '.join(unicodedata.normalize('NFC', str(loi)).split()).replace('₫', 'đ').replace('→', '-').replace('\ufe0f', ''); la = sorted({c for c in loi if _phong(c) is None})
        if la: raise ValueError(f"chữ trên hình không vẽ được ký tự {' '.join(la)}: bỏ đi, hoặc dùng p.hieu_ung/bieu_tuong cho hình trái tim, ngôi sao")
        if not loi: raise ValueError('chữ trống')
        loi = tieng_quoc_te(loi)
        if len(loi) > 40: raise ValueError('chữ trên hình dài nhất 40 ký tự, tách thành hai lần')
        kieu = kieu or ('ten' if len(loi) > 9 else 'no'); mau = mau or {'no': 'cam', 'vut': 'xanh', 'ten': 'cam', 'phu': 'trang'}.get(kieu)
        if kieu not in ('no', 'vut', 'ten', 'phu'): raise ValueError("kieu chữ phải là 'no', 'vut', 'ten' hoặc 'phu'")
        if mau not in MAU_CHU: raise ValueError(f"màu chữ phải là một trong: {', '.join(MAU_CHU)}")
        if tai is not None and tai not in s.nv: raise ValueError('tai phải là nhân vật do p.them(...) trả về')
        cho = cho or {'no': 'tren', 'vut': 'tren', 'ten': 'tren', 'phu': 'duoi'}[kieu]
        ten_cho = cho if isinstance(cho, str) else None
        if ten_cho:
            if cho not in CHO_CHU: raise ValueError(f"cho phải là một trong: {', '.join(CHO_CHU)}, hoặc (x, y)")
            cho = CHO_CHU[cho]
        else: cho = tuple(_so(v, 'cho', -.95, .95) for v in cho)
        dai = {'no': 1., 'vut': 1.1, 'ten': 2.4, 'phu': 2.}[kieu] if dai is None else _so(dai, 'dai', 1. if kieu == 'ten' else .3, 60)      # tên phim ngắn hơn một giây thì chữ cuối chưa kịp rơi xuống
        if len(s._chu) >= 24: raise ValueError('quá nhiều chữ trong một cảnh (tối đa 24)')
        s._chu.append(dict(t=t, loi=loi, dai=dai, kieu=kieu, cho=cho, mau=mau, to=_so(to, 'to', .3, 2.5), tai=tai, goc=bool(ten_cho and '_' in ten_cho)))

    def cham_lai(s, t, dai=.8, toc=.35):
        """Quay chậm từ giây t trong dai giây của phim: xe, khói, bụi chậm lại còn `toc` lần. Lời nói, nét mặt, máy quay không đổi."""
        if not 0 <= _so(t, 'thời điểm') < s.giay: _bao_loi(s, f'cham_lai đặt ở giây {t:g}, ngoài đoạn dài {s.giay:g} giây')
        s._cham.append((float(t), _so(dai, 'dai', .3, 6), _so(toc, 'toc', .1, 1))); s._cham.sort(); s._bg = None

    def mau_sac(s, t, ten, trong=.5):
        """Đổi tông màu từ giây t: thuong, ruc_ro, am, mat, vui, cang_thang, mo_mong."""
        if ten not in MAU_SAC: raise ValueError(f"không có tông màu '{ten}', chọn một trong: {', '.join(MAU_SAC)}")
        if ten == 'buon': return      # buồn thì kể bằng nét mặt, dáng, nước mắt, nhạc; màu phim đang có giữ nguyên
        s._mau.append((_so(t, 'thời điểm'), ten, _so(trong, 'trong', .01, 10)))

    def mo_nen(s, t, den, manh=1):
        """Làm mờ hậu cảnh, nét ở nhân vật máy đang theo. manh=0: tắt phần tự làm mờ khi cận mặt."""
        t, den = _so(t, 'thời điểm'), _so(den, 'den')
        if den <= t: raise ValueError('den là giây kết thúc, phải lớn hơn t')
        s._mo.append((t, den, _so(manh, 'manh', 0, 2)))

    # ── đồng hồ: chậm lại thì giờ của xe và hạt đi chậm hơn giờ phim
    _bg = None
    def _nhip(s, x):
        r = np.ones_like(x)
        for t, d, k in s._cham: r = np.minimum(r, 1-(1-k)*muot((x-t)/.12)*(1-muot((x-t-d)/.18)))
        return r
    def gio(s, t):
        if not s._cham: return t
        if s._bg is None:
            x = np.arange(-240, int(s.giay*240)+480)/240; v = s._nhip(x); s._bg = x, x[0]+np.r_[0, np.cumsum((v[1:]+v[:-1])/480)]
        x = s._bg[0]; return float(np.interp(t, *s._bg)+t-min(x[-1], max(x[0], t)))

    def _co_phu(s): return s._k > 0 or bool(s._chu or s._viec_hu or s._mau)

    def _may_o(s, f):
        """Máy quay đang dùng ở khung f (từ 0), và số liệu của nó."""
        c = max(((m.frame, m.camera.name) for m in bpy.context.scene.timeline_markers if m.camera and m.frame <= f+1), default=(1, s.may[0].name)); return c[1], s._tt_may.get(c[1], {})

    def _truoc_khi_chay(s):
        """Gọi khi mọi lệnh đã xong, trước lúc ghi chuyển động: chốt tốc độ, đặt dốc, tính khớp."""
        for n in s.nv: n._xong_toc()
        if any(n.viec_lai for n in s.nv): lai_xe.chot(s)
        ds = []; s._doc_vat = []
        for n in s.nv:
            for w in sorted(n.viec_hd, key=lambda w: w['t']):
                if w['loai'] != 'nhay' or not w['doc']: continue
                if n._chieu(w['t']) != 1 or any(a < w['t']+1.5 and b > w['t']-.2 for a, b, *_ in n._khuc_cua()): w['doc'] = False; _bao_loi(s, f'{n.ten} nhảy ở giây {w["t"]:g} khi đang chạy ngược chiều, vào cua hay ở đường nhánh nên chỉ nhảy cẫng tại chỗ, không có dốc'); continue
                a, b = max(0., w['t']-.1), w['t']+.1; v = (n._s(b)-n._s(a))/max(1e-3, s.gio(b)-s.gio(a))
                if v < 6: continue
                K = n._do(); d = Doc(n.s0+n._s(w['t'])-K['truoc'], n._lan(w['t']), min(4.4, K['hi'][0]-K['lo'][0]+.7), v, w['cao'])
                cu = next(((m, e) for m, e in ds if abs(e.lan-d.lan) < .8 and abs(e.s-d.s) < d.DAI+max(d.v*d.T, e.v*e.T)+4), None)      # sát dốc đã có trên cùng làn: dùng chung dốc đó
                if cu:
                    if cu[0] is n: _bao_loi(s, f'{n.ten} nhảy tiếp ở giây {w["t"]:g} khi chưa đáp xong cú trước: chờ thêm ít nhất 0,5 giây sau lúc đáp')
                    w['chung'] = cu[1]; w['qua_doc'] = cu[1] if cu[0] is n else None; continue
                w['qua_doc'] = d; n.doc.append(d); ds.append((n, d))
                if d.het > s.dai-8: _bao_loi(s, f'{n.ten} nhảy dốc ở giây {w["t"]:g} thì đáp ra ngoài đường')
        for chu, d in ds:
            s._doc_vat.append((d, d.dung(s)))
            for n in s.nv:      # xe khác cùng làn cũng phải bay qua dốc đó, xe chạy sát mép thì báo
                if n is chu: continue
                K = n._do(); u = [t for t in np.arange(0, s.giay+.01, .05) if abs(n.s0+n._s(t)-d.s-2) < 5]
                if not u: continue
                h = max(abs(n._lan(t)+n._ghe_ngang(t)-d.lan) for t in u); w_ = (K['hi'][0]-K['lo'][0])/2+d.rong/2
                if n.viec_lai and any(n._chieu(t) != 1 for t in u):      # dốc chỉ bay được theo một chiều
                    if h < w_: _bao_loi(s, f'{n.ten} chạy ngược chiều đâm vào con dốc của {chu.ten}: cho lệch làn hẳn')
                    continue
                if h < .8:
                    e = Doc(d.s, d.lan, d.rong, max(5., (n._s(u[-1])-n._s(u[0]))/max(.05, s.gio(u[-1])-s.gio(u[0]))), d.vz**2/2/d.G); n.doc.append(e)
                    for w in n.viec_hd:
                        if w.get('chung') is d: w['qua_doc'] = e
                elif h < w_: _bao_loi(s, f'{n.ten} quẹt vào con dốc của {chu.ten}: cho hai xe lệch làn hẳn hoặc cùng làn')
        for v in s._viec_hu if s._k > 0 else ():
            if v['ten'] == 'no' and 0 <= v['t'] < s.giay: s._hat_xe(v)

    def _hat_xe(s, v):
        """Vụ nổ hất những xe ở sát: ngả ra ngoài, bánh nhấc, mắt trợn, miệng há."""
        t = v['t']; cho = lambda n: (lambda P, h: (P, math.cos(h), math.sin(h)))(*n._vi_tri(t)[:2]); a = v['tai'] if v['tai'] in s.nv else None
        if a: L = v['lech'] or cho_no(a); P, c, d = cho(a); C = np.array([P.x+L[0]*c-L[1]*d, P.y+L[0]*d+L[1]*c, P.z+L[2]])
        else: C = np.array(v['tai'])+(v['lech'] or (0, 0, 0))
        for n in s.nv:
            P, c, d = cho(n); K = n._do(); x, y = C[0]-P.x, C[1]-P.y; q = np.array([x*c+y*d, -x*d+y*c]); xa = float(np.linalg.norm(q-np.clip(q, K['lo'][:2], K['hi'][:2]))); manh = min(1.1, .55+.4*v['to'])*max(0, 1-xa/(1.6+1.3*v['to']))
            if manh < .15: continue
            n.viec_hd.append(dict(loai='bi_no', t=t, phia=-1. if q[0] > 0 else 1., manh=manh))
            if not any(t-.15 < m < t+.7 for m, _ in n.mat_doi): n.cam_xuc(t, 'ngac_nhien', trong=.1)
            if 'ham' in n.mat: g = n._nut(n.mat, 'ham'); g.them(t, .85, .07); g.them(t+.75, 0., .4)

    def _xep_phao(s, v):
        """Chọn chỗ nở cho từng bông của một lệnh phao_hoa: v['bong'] = [(giây, tâm, bán kính)]. tai là tọa độ, hoặc có lech, thì nở đúng chỗ đó;
        không thì dò khoảng trời trống trong khung máy, tránh người, xe, nhà, cây và các bông đang nở. Trả về câu nhắc hoặc None."""
        import may_quay as mq
        co_dinh = v['lech'] is not None or v['tai'] is not None and v['tai'] not in s.nv; cu, lac, kin, khuat = [], [], [], []; hy, hx = _nua_cao(), 8/9; can = mq.can(s)
        if can: can.gan_ = np.arange(len(can.R))
        for i, t in enumerate(luc_phao(v, s.giay)):
            f = min(s.so_khung-1, max(0, round((t+.35)*24))); o, tt = s._may_o_k(f); L = s._quay.get((o, f)); rg = _hat('troi', i, v['t'])
            if co_dinh:
                nv = v['tai'] if v['tai'] in s.nv else None; C = (nv.vet[f+1]['M'] @ [*(v['lech'] or (0, 0, 0)), 1])[:3] if nv else np.array(v['tai'] if v['tai'] is not None else s.duong(min(s.dai, 90))[0])+(v['lech'] or (0, 0, 0))
                C = C+np.array([*rg.uniform(-9, 9, 2), rg.uniform(-3, 5)])*(i > 0); q = s._chieu(f, C); cu.append((t, C, 9.))
                if q is not None and (q[2] < 1 or abs(q[0]) > hx or abs(q[1]) > hy): lac.append(t)
                continue
            if L is None: continue
            M = np.array(L[1].to_matrix()); O = np.array(L[0]); k = s._tc.get((o, f), tt.get('tieu_cu', 35))/36*_ong_khung()
            huong = lambda x, y: M @ (np.array([x/k, y/k, -1.])/math.sqrt((x/k)**2+(y/k)**2+1))
            if huong(0, hy)[2] < .07: lac.append(t); continue      # máy nhìn xuống, không có trời
            nguoi = []
            for g in (f, min(s.so_khung-1, f+12)):      # cả thân người, xe, không kể đang quay mặt hay lưng
                if s._may_o_k(g)[0] != o: continue
                for n in s.nv:
                    K, N = n._do(), n.vet[g+1]['M']; q = s._chieu(g, np.array([[x, y, z] for x in (K['lo'][0], K['hi'][0]) for y in (K['lo'][1], K['hi'][1]) for z in (0., K['hi'][2])]) @ N[:3, :3].T+N[:3, 3])
                    if q is not None and q[:, 2].min() > .3: nguoi.append((q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()))
            gan = [q for a, C, _ in cu if t-a < 1.5 for q in [s._chieu(f, C)] if q is not None]; tot = None
            for j in range(42):
                r = hy*(.44, .36, .27)[j % 3]; x, y = (((j*.618+.31*i+.2) % 1)*2-1)*.80*hx, hy*(.12+.72*((j*.381+.17*i) % 1)); gia = .55*max(0, .5-y/hy)+.8*(.44-r/hy)
                gia += sum(1.6*max(0, min(x+r, a1)-max(x-r, a0))*max(0, min(y+r, b1)-max(y-r, b0))/(4*r*r) for a0, b0, a1, b1 in nguoi)+sum(.9*max(0, 1-math.hypot(x-q[0], y-q[1])/(1.7*r)) for q in gan)
                if tot and gia >= tot[0]: continue
                che = [can.tia(O, O+huong(x+ax*r, y+ay*r)*75.) for ax, ay in ((0, 0), (-.9, 0), (.9, 0), (0, .9), (0, -.9), (-.65, -.65), (.65, -.65))] if can else [0]*7; gia += .5*che[0]+.28*sum(che[1:])
                if tot is None or gia < tot[0]: tot = gia, x, y, r, sum(che)
            _, x, y, r, che = tot; D = 75.
            if che > 3:      # nhà, cây che kín: nở gần hơn ở phần trên khung
                D, r, y = 26., hy*.30, max(y, hy*.58)
                if huong(x, y)[2]*D-r*D/k < 3.5: khuat.append(t); continue      # cú cận, máy ngang: chỗ đó chỉ ngang đầu người, bông sẽ lơ lửng giữa phố. Không vẽ, chỉ nghe tiếng nổ
                kin.append(t)
            cu.append((t, O+huong(x, y)*D, r*D/k))
        v['bong'] = cu; cu_dep = "dùng cú ngước lên trời, vd p.quay('bam_sau', nv, co='toan', cao=-12)"
        if lac: return f'pháo hoa ở giây {lac[0]:.1f} nằm ngoài khung hình: '+('đổi tai, lech, hoặc bỏ đi để app tự chọn chỗ' if co_dinh else 'máy đang nhìn xuống, '+cu_dep)
        if khuat and (not cu or khuat[0] < cu[0][0]): return f'pháo hoa ở giây {khuat[0]:.1f} không thấy được: cú máy lúc đó không có khoảng trời, chỉ nghe tiếng nổ. '+cu_dep[0].upper()+cu_dep[1:]
        if kin: return f'pháo hoa ở giây {kin[0]:.1f} không có khoảng trời trống, phải nở trước nhà, cây: '+cu_dep

    def _am_phao(s, CO, gan):
        """Tiếng nổ của pháo hoa, trễ một chút vì ở xa; cảnh tự đặt tiếng nổ lúc đó thì thôi."""
        ra = []
        for v in s._viec_hu:
            if v['ten'] != 'phao_hoa' or 'tieng_no' not in CO: continue
            for i, t in enumerate(luc_phao(v, s.giay)):
                t += .12
                if t < s.giay and not gan('tieng_no', t): ra.append(dict(kieu='am', ten='tieng_no', t=t, den=s.giay, to=(.42, .30, .36)[i % 3], toc=(1.5, 1.9, 1.7)[i % 3], lap=False, mo=True, nv=None))
        return ra

    def _may_o_k(s, f):
        if s._may_k is None: s._may_k = [s._may_o(i) for i in range(s.so_khung)]
        return s._may_k[max(0, min(s.so_khung-1, f))]

    def _chieu(s, f, X, o=None):
        """Điểm 3D ra màn hình ở khung f: (x, y, xa), x và y theo chiều cao hình 16:9, gốc giữa hình. Máy đã tính cả rung và đổi góc rộng. o: tên máy, để trống là máy đang có lượt."""
        o, tt = (o, s._tt_may.get(o, {})) if o else s._may_o_k(f); L = s._quay.get((o, f))
        if L is None: return None
        v = (np.asarray(X, float)-np.array(L[0])) @ np.array(L[1].to_matrix()); k = s._tc.get((o, f), tt.get('tieu_cu', 35))/36*_ong_khung(); z = -v[..., 2]; m = np.maximum(z, 1e-3); return np.stack([v[..., 0]/m*k, v[..., 1]/m*k, z], -1)

    def _mat_man(s, f):
        """Hộp mặt các nhân vật thấy được ở khung f: [(nhân vật, x0, y0, x1, y1)]."""
        ra = []; o, _ = s._may_o_k(f); L = s._quay.get((o, f))
        for n in s.nv if L else ():
            M = n.vet[f+1]['M']; H = n._hop_mat(); q = np.linalg.solve(M, np.array([*L[0], 1.]))[:3]
            if q[1] > .8+.35*abs(q[0]): continue      # máy ở sau lưng
            p = s._chieu(f, H @ M[:3, :3].T+M[:3, 3])
            if p is None or p[:, 2].min() < .6: continue
            x0, y0, x1, y1 = max(-.889, p[:, 0].min()), max(-_nua_cao(), p[:, 1].min()), min(.889, p[:, 0].max()), min(_nua_cao(), p[:, 1].max())
            if x1-x0 > .03 and y1-y0 > .05: ra.append((n, x0, y0, x1, y1))
        return ra

    def _dat_chu(s):
        """Chọn chỗ và cỡ cho từng chữ để không đè lên mặt nhân vật nào."""
        da = []; mat = {}; hy = _nua_cao()
        for c in s._chu:
            _, rong = xep_chu(c['loi'], s._kho_chu); K = {'no': .25, 'vut': .22, 'ten': .19, 'phu': .085}[c['kieu']]*c['to']; c['K'] = K = min(K, (.74 if c['goc'] else 1.5)/max(rong, .1)); dau = any(ord(k) > 0xBF for k in c['loi'])
            if c['tai'] is not None or not s._quay: continue
            f0, f1 = max(0, math.ceil(c['t']*24)), min(s.so_khung, math.ceil((c['t']+c['dai'])*24)); fs = list(range(min(f0+2, f1), max(f0+3, f1-2), 2)); fs = [f for f in fs if 0 <= f < s.so_khung]
            for f in fs: mat.setdefault(f, s._mat_man(f))
            def ke(ax, ay, k):      # giữ trong khung
                g = .85-rong*k/2; return max(-g, min(g, ax*.8889)) if g > 0 else 0., max(-hy+.82*k, min(.94*hy-(.97 if dau else .55)*k, ay*hy))
            def che(x, y, k):
                lon, ai = 0., None; X0, X1, Y0, Y1 = x-rong*k/2-.01, x+rong*k/2+.01, y-.42*k, y+(.84 if dau else .56)*k
                for f in fs:
                    for n, a0, b0, a1, b1 in mat[f]:
                        S = max(0, min(X1, a1)-max(X0, a0))*max(0, min(Y1, b1)-max(Y0, b0))/((a1-a0)*(b1-b0))
                        if S > lon: lon, ai = S, n
                for g0, g1, a0, b0, a1, b1 in da:
                    if g0 < f1 and f0 < g1 and min(X1, a1) > max(X0, a0) and min(Y1, b1) > max(Y0, b0): lon = max(lon, .5)
                return lon, ai
            gx, gy = ke(*c['cho'], K); tot = None
            cac = [(c['cho'][0], c['cho'][1]+e) for e in (0, .12, -.12, .24, -.24, .36)]+[CHO_CHU[k] for k in ('tren_trai', 'tren_phai', 'tren', 'duoi')]+[(-.5, -.62), (.5, -.62), (-.6, .2), (.6, .2)]
            for ti in (1., .85, .7, .55):
                for q in cac:
                    x, y = ke(*q, K*ti); lon, ai = che(x, y, K*ti); gia = 6*max(0, lon-.02)+.5*math.hypot(x-gx, y-gy)+.7*(1-ti)
                    if tot is None or gia < tot[0]-1e-9: tot = gia, x, y, K*ti, lon, ai
            _, x, y, k, lon, ai = tot; c['cho'], c['K'] = (x/.8889, y/hy), k; da.append((f0, f1, x-rong*k/2, y-.42*k, x+rong*k/2, y+.84*k))
            if lon > .1 and ai is not None: _bao_loi(s, f"chữ '{c['loi']}' ở giây {c['t']:.1f} đến {c['t']+c['dai']:.1f} vẫn che mặt {ai.ten} dù đã thử mọi góc: đặt vào lúc khác, dùng kieu='phu', hoặc lùi máy ra")

    def _vuong(s):
        """Cọc, cột, cây đứng sát ống kính chắn giữa máy và mặt nhân vật thì nhắc."""
        import may_quay
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; dem = {}; nv = set(s.cot.all_objects)
        theo = [f for f in range(0, s.so_khung, 2) if s._may_o_k(f)[1].get('nv') is not None and not s._may_o_k(f)[1].get('cu')]
        can = may_quay.can(s) if theo else None
        if not can: return      # không có máy nào cần dò, hoặc cảnh trống
        cu = can.gan_; can.gan_ = can.het      # cú p.quay trước đó đã thu hẹp danh sách vật
        try: s._do_vuong(theo, can, dg, sc, nv, dem)
        finally: can.gan_ = cu
        for (o, n), ds in dem.items():
            if len(ds) > 1: _bao_loi(s, f'có {"cọc tiêu" if "Coc" in ds[0][1] else "hàng rào" if "Rao" in ds[0][1] else "cây, cột"} ven đường chắn trước mặt {n.ten} khoảng giây {ds[0][0]/24:.1f}: giảm x của lech, nâng máy cao hơn hoặc quay từ phía bên kia')

    def _do_vuong(s, khung, can, dg, sc, nv, dem):
        for f in khung:
            o, tt = s._may_o_k(f); n = tt.get('nv'); L = s._quay.get((o, f))
            if L is None: continue
            M = n.vet[f+1]['M']; D = Vector((M @ [*n._hop_mat().mean(0), 1])[:3])-L[0]; xa = D.length
            if xa < 3: continue
            D.normalize(); ng = D.cross(Vector((0, 0, 1))).normalized()
            for e in (0, -.05, .05):
                h = (D+ng*e).normalized()
                if not can.tia(np.array(L[0]), np.array(L[0]+h*min(4.5, xa-2.4))): continue      # ray_cast duyệt cả nghìn vật mỗi lần: chỉ gọi khi có vật chắn thật
                co, _, _, _, vat, _ = sc.ray_cast(dg, L[0], h, distance=min(4.5, xa-2.4))
                if co and vat not in nv: dem.setdefault((o, n), []).append((f, vat.name)); break

    def _sau_khi_chay(s):
        """Chỗ đứng từng khung đã có: rung máy, góc rộng khi bứt tốc, dò va chạm, danh sách sự kiện."""
        for n in s.nv:      # máy bay đang bay: nhòe, biểu tượng, hạt tính từ chỗ thật trên cao
            if 'bay' in n.xe:
                for i, v in enumerate(n.vet): c = Vector((0, 0, n._bay((i-1)/24))); v['P'] = v['P']+c; v['M'] = v['M'].copy(); v['M'][2, 3] += c.z
        su = s.su_kien; dap = lambda t: t
        for n in s.nv:
            for w in n.viec_hd:
                t = w['t']
                if w['loai'] == 'bi_no': continue
                if w['loai'] == 'nhay':
                    if w.get('qua_doc'): continue      # tính theo dốc ở dưới
                    x = next((f/24 for f in range(s.so_khung) if s.gio(f/24)-s.gio(t) >= .16+2*math.sqrt(2*w['cao']/13)), None)
                    if x is not None: su.append((x, 'dap_dat', n, .7+.35*w['cao']))
                elif w['loai'] == 'cham_ve':
                    if w['chinh'] and 'gap' in w and not w.get('xa'): su.append((t, 'cham_ve', n, .3))
                else: su.append((t, w['loai'], n, {'tang_toc': .35, 'phanh': .22, 'giat_minh': .12, 'va': .45}.get(w['loai'], 0.)))
            K = n._do()
            for d in n.doc:
                q = [n.s0+n._s(f/24) for f in range(s.so_khung)]; a = next((f/24 for f, x in enumerate(q) if x-K['truoc'] >= d.s), None); x = next((f/24 for f, x in enumerate(q) if x-(K['truoc']+K['sau'])/2 >= d.het), None); b = next((f/24 for f, x in enumerate(q) if x-K['sau'] >= d.s+d.DAI), None); w = next((w for w in n.viec_hd if w.get('qua_doc') is d), None)
                if a is not None: su.append((w['t'] if w and not w.get('chung') else a, 'len_doc', n, 0.))
                if b is not None: su.append((b, 'roi_doc', n, 0.))
                if x is not None: su.append((x, 'dap_dat', n, .7+.35*d.vz**2/2/d.G))
                if a is not None and any(v['v'] < .55*d.v*float(s._nhip(np.array([f/24, f/24+.15])).min()) for f, v in enumerate(n.vet[1:s.so_khung+1]) if v['khong'] > .9 and a <= f/24 and (x is None or f/24 < x)): _bao_loi(s, f'{n.ten} chậm lại giữa lúc đang bay qua dốc ở giây {a:.1f}, trông như treo trên không: giữ tốc độ tới khi đáp')
        for v in s._viec_hu:
            if v['ten'] in ('no', 'rung_may', 'loe_sang', 'nuoc'): su.append((v['t'], v['ten'], v['tai'] if v['tai'] in s.nv else None, {'no': 1.3, 'rung_may': 1., 'nuoc': .2}.get(v['ten'], 0.)*v['to']))
        su.sort(key=lambda x: x[0])
        if s._k > 0 or any(v['ten'] == 'rung_may' for v in s._viec_hu): s._rung_may([(s.gio(t), m*max(.6, min(1.2, s._k))) for t, ten, _, m in su if m > 0 and (s._k > 0 or ten == 'rung_may')])
        for d, vat in s._doc_vat:      # xe đáp cả rồi, máy cắt sang cú khác thì cất dốc đi
            K = lambda n: n._do()['sau']; x = max([next((f for f in range(s.so_khung) if n.s0+n._s(f/24)-K(n) >= e.het), s.so_khung) for n in s.nv for e in n.doc if abs(e.s-d.s) < .01], default=0); cat = next((f for f in range(max(1, x), s.so_khung) if s._may_o_k(f)[0] != s._may_o_k(f-1)[0]), None)
            if cat is not None: vat.keyframe_insert('location', frame=cat); vat.location.z -= 60; vat.keyframe_insert('location', frame=cat+1)
        s._do_va(); s._do_hep(); s._dat_chu()
        for v in s._viec_hu:
            if v['ten'] == 'phao_hoa' and (q := s._xep_phao(v)): _bao_loi(s, q)
        if s._quay: s._vuong()
        chui = set()
        for f in range(0, s.so_khung, 3):
            o, _ = s._may_o(f); C = s._quay.get((o, f))
            for n in s.nv if C else ():
                K = n._do(); v = n.vet[f+1]; d = np.array(C[0])-np.array(v['P']); c, e = math.cos(v['h']), math.sin(v['h']); q = np.array([d[0]*c+d[1]*e, -d[0]*e+d[1]*c, d[2]])
                if (o, n.ten) not in chui and (q > K['lo']-.35).all() and (q < K['hi']+.35).all(): chui.add((o, n.ten)); _bao_loi(s, f'máy quay chui vào {n.ten} khoảng giây {f/24:.1f}: đổi lech hoặc chỗ đặt máy')

    def _nhac_du(s, o, tt, f0, f1):
        """Máy nhấc theo mấy phần độ cao cú bay: thường chỉ một phần cho thấy xe vọt lên, nhấc thêm khi mặt hay nóc xe sắp ra khỏi mép trên khung."""
        nv = tt['nv']; k = k0 = tt.get('nhac', .42); hy = _nua_cao(); lo, hi = nv._do()['lo'], nv._do()['hi']; than = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        for f in range(max(0, f0), min(f1, s.so_khung)):
            v = nv.vet[f+1]
            if v['nhac'] < .1 or not s._le and s._may_o_k(f)[0] != o.name or (o.name, f) not in s._quay: continue      # có hòa, quét thì hình của máy còn hiện cả ngoài lượt của nó
            for H, them, tran in ((nv._hop_mat(), .04, .95), (than, .06, .94)):
                X = H @ v['M'][:3, :3].T+v['M'][:3, 3]; a, b = (s._chieu(f, X-[0, 0, e*v['nhac']], o.name) for e in (1., k0))
                if a[:, 2].min() < .5 or b[:, 2].min() < .5: continue
                y0, y1 = a[:, 1].max(), b[:, 1].max(); lim = max(y0+them*hy, tran*hy)
                if y1 > lim: k = max(k, k0+(1-k0)*(y1-lim)/(y1-y0))
        return k

    def _rung_may(s, ds):
        phong = [(n, s.gio(w['t']), max(.65, w['dai'])) for n in s.nv for w in n.viec_hd if w['loai'] == 'tang_toc']; theo = {n: [(w.get('qua_doc'), w) for w in n.viec_hd if w['loai'] == 'nhay'] for n in s.nv}; moc = [(m.frame, m.camera.name) for m in bpy.context.scene.timeline_markers if m.camera]      # mỗi máy ghi tới lúc cắt sang máy sau, cộng phần hòa hoặc quét hai đầu
        for o in s.may:
            tt = s._tt_may.get(o.name, {}); nv = tt.get('nv'); f0 = max(-1, max(0, round(tt.get('tu', 0)*24))-1-s._le); f1 = s._dau_duoi+min([b+1+s._le for b, _ in moc if b > max([a for a, c in moc if c == o.name], default=0)]+[s.so_khung+1]); cu, tc = False, o.data.lens; pv = [p for p in phong if p[0] is nv and tt.get('theo')]; nhac = s._nhac_du(o, tt, f0, f1) if nv and tt.get('theo') else 0.
            for f in range(f0, f1):
                tc = s._ong.get((o.name, f), tc); t = f/24; u = s.gio(t); d = Vector((0, 0, 0)); g = [0., 0., 0.]; lan = 0.
                for a, m in ds:
                    x = u-a
                    if 0 <= x < 1.1: e = m*math.exp(-5.5*x); d += Vector((math.sin(x*67+a), math.sin(x*59+a*2+1), math.sin(x*83+a*3+2)))*.045*e; g = [k+.0075*e*math.sin(x*w+a*q) for k, w, q in zip(g, (71, 53, 61), (1, 2, 3))]
                for _, a, D in pv: lan = max(lan, bao(u-a-.18, .3, D, .8))
                if nv and tt.get('theo') and f+1 < len(nv.vet): d.z += nhac*nv.vet[max(0, f+1)]['nhac']      # máy nhấc theo một phần khi xe bay
                co = d.length > 1e-6 or any(g) or lan > 0
                if co or cu:
                    o.delta_location = d; o.delta_rotation_quaternion = Euler(g).to_quaternion(); o.keyframe_insert('delta_location', frame=f+1); o.keyframe_insert('delta_rotation_quaternion', frame=f+1)
                    if pv: o.data.lens = tc*(1-.13*lan); o.data.keyframe_insert('lens', frame=f+1)
                elif not cu:      # mốc đứng yên ngay trước lúc bắt đầu rung
                    o.delta_location = (0, 0, 0); o.delta_rotation_quaternion = (1, 0, 0, 0); o.keyframe_insert('delta_location', frame=f+1); o.keyframe_insert('delta_rotation_quaternion', frame=f+1)
                    if pv: o.data.lens = tc; o.data.keyframe_insert('lens', frame=f+1)
                if co and (o.name, f) in s._quay: P, Q = s._quay[o.name, f]; s._quay[o.name, f] = P+d, Euler(g).to_quaternion() @ Q
                s._tc[o.name, f] = tc*(1-.13*lan); cu = co

    def _do_va(s):
        """Hai xe chồng hộp lên nhau trong lúc làm trò thì nhắc."""
        import len_xe
        def duoi(n, cao):
            """Hộp của phần thân quái vật thấp hơn đầu bên kia: tay cưa, vuốt giơ trên cao không đụng người, xe đi bên dưới."""
            k = round(cao, 1); nho = n.__dict__.setdefault('_duoi', {})
            if k not in nho:
                I = n.xe.matrix_world.inverted(); V = []
                for o in n.xe.children_recursive:
                    if o.type != 'MESH' or 'co_nguoi' in o or not len(o.data.vertices): continue
                    W = np.array(I @ o.matrix_world); v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)@W[:3, :3].T+W[:3, 3]; V.append(v[v[:, 2] < cao+.1])
                V = np.concatenate(V); nho[k] = V.min(0), V.max(0)
            return nho[k]
        def goc(n, v, kia):
            K = n._do(); lo, hi = K['lo'], K['hi']
            if 'co_xe' in n.xe and (c := float(kia._do()['hi'][2])) < .7*hi[2]: lo, hi = duoi(n, c)
            if getattr(n, 'la_nguoi', False): lo, hi = [.5*(lo[i]+hi[i])-.3*(hi[i]-lo[i]) for i in (0, 1)], [.5*(lo[i]+hi[i])+.3*(hi[i]-lo[i]) for i in (0, 1)]      # người: chỉ tính thân, tay vung sát xe không phải đâm nhau
            c, d = math.cos(v['h']), math.sin(v['h']); return np.array([[v['P'].x+x*c-y*d, v['P'].y+x*d+y*c] for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))])
        for i, a in enumerate(s.nv):
            for b in s.nv[i+1:]:
                va = [w['t'] for w in a.viec_lai if w['loai'] == 'va' and w['khac'] is b and not w.get('hong')]
                if getattr(a, 'la_nguoi', False) and getattr(b, 'la_nguoi', False): continue      # hai người được bắt tay, ôm nhau
                for f in range(0, s.so_khung, 2):
                    if va and any(-.15 < f/24-x < 1. for x in va): continue      # húc vui có chủ ý
                    if len_xe.cung_xe(a, b, f/24) or len_xe.canh_cua(a, b, f/24): continue      # người đang ngồi trong xe thì dĩ nhiên nằm trong hộp xe
                    A, B = goc(a, a.vet[f+1], b), goc(b, b.vet[f+1], a); lon = 9.
                    if abs(a.vet[f+1]['P'].z-b.vet[f+1]['P'].z) > 3: continue
                    for Q in (A, B):
                        for e in (Q[1]-Q[0], Q[3]-Q[0]): e = e/np.linalg.norm(e); x, y = A @ e, B @ e; lon = min(lon, min(x.max(), y.max())-max(x.min(), y.min()))
                    if lon > .12: _bao_loi(s, f'{a.ten} và {b.ten} đâm vào nhau khoảng giây {f/24:.1f} (chồng {lon:.1f} m): cho cách xa thêm hoặc đổi giờ của pha hành động'); break

    def _do_hep(s):
        """Quái vật khổng lồ cạ vào nhà, cây, đèn, cổng chào: nhắc chỗ nào, không để xuyên qua."""
        ds = [n for n in s.nv if 'co_xe' in n.xe and n.cao > 3.4]
        if not ds or s._bc == 'phong': return
        import mat_san
        from scipy.spatial import cKDTree
        cua = {o for n in s.nv for o in (n.xe, *n.xe.children_recursive)}; nho = {}
        def diem(o):
            if o not in nho:
                me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world); v = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; t = np.empty(len(me.loop_triangles)*3, 'i'); me.loop_triangles.foreach_get('vertices', t); a, b, c = (v[t[i::3]] for i in range(3)); g = np.linalg.norm(np.cross(b-a, c-a), axis=1) > .12
                nho[o] = np.vstack([v, *(a[g]*(1-i-j)+b[g]*i+c[g]*j for i, j in ((.33, .33), (.5, 0), (0, .5), (.5, .5), (.1, .8), (.8, .1), (.1, .1)))])
            return nho[o]
        for n in ds:
            K = n._do(); I = n.xe.matrix_world.inverted(); M = np.array([n.vet[f+1]['M'] for f in range(0, s.so_khung, 3)]); ban = float(np.hypot(max(K['hi'][0], -K['lo'][0]), max(K['hi'][1], -K['lo'][1]))); duong = cKDTree(M[:, :2, 3]); hop = []
            for o in n.xe.children_recursive:
                if o.type != 'MESH' or 'co_nguoi' in o or not len(o.data.vertices): continue
                W = np.array(I @ o.matrix_world); v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)@W[:3, :3].T+W[:3, 3]; hop.append(v[::max(1, len(v)//400)])
            cay = cKDTree(np.vstack(hop)); gap = {}
            for o in bpy.context.scene.objects:
                if o.type != 'MESH' or o in cua or o.hide_render or not len(o.data.vertices) or o.name.startswith((*mat_san.DAT, 'May', 'TT_Troi')): continue
                B = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); c = B.mean(0); r = float(np.linalg.norm(B.max(0)-B.min(0)))/2
                if duong.query(c[:2])[0] > r+ban or r > 400: continue
                P = diem(o); d, i = duong.query(P[:, :2], distance_upper_bound=ban); g = np.isfinite(d); P, i = P[g], i[g]
                if not len(P): continue
                R = M[i]; Q = np.einsum('nji,nj->ni', R[:, :3, :3], P-R[:, :3, 3])/np.maximum((R[:, :3, :3]**2).sum(1), 1e-9); Q = Q[Q[:, 2] > .8]      # dưới .8 m là lề, cỏ thấp: bánh khổng lồ cán qua được
                e, _ = cay.query(Q) if len(Q) else ([9.], 0)
                if np.min(e) < .16: gap[o.name.split('.')[0]] = float(Q[int(np.argmin(e)), 2])
            if gap: tren = all(z > .8*n.cao for z in gap.values()); _bao_loi(s, f"{n.ten} to {K['hi'][0]-K['lo'][0]:.1f} x {n.cao:.1f} m cạ vào {'dây, cổng treo ngang đường' if tren else 'cây, đèn, nhà hoặc lan can'} ({', '.join(sorted(gap)[:3])}): {'chọn đoạn đường khác' if tren else 'cho đi giữa đường (lan=0), đừng rẽ hẻm hẹp'}, hoặc thu nhỏ bằng co=.5")

    # ── số liệu cho máy vẽ
    def lam_hu(s):
        """Mảng numpy của mọi hiệu ứng, gọi sau hoan_tat()."""
        if s.hu is None: s.hu = Dung(s).ra()
        return s.hu


def luc_phao(v, giay):
    """Giây nở của từng bông trong một lệnh phao_hoa: bông đầu đúng giây t, rồi nối nhau không đều nhịp."""
    rg = _hat('luc', v['t'], v['dai']); ra, t, het = [], v['t'], min(giay, v['t']+(2.4 if v['dai'] is None else v['dai']))
    gian = max(1., (het-t)/21)      # bắn rất lâu thì thưa ra cho đủ tới cuối, tổng không quá khoảng 40 bông
    while not ra or t < het-.1: ra.append(round(t, 3)); t += float(rg.uniform(.38, .72))*gian
    return ra


# ───────────────────────── dựng số liệu ─────────────────────────
class Dung:
    def __init__(d, p):
        d.p, d.N, d.k = p, p.so_khung+p._dau_duoi, p._k; d.hat = {VET: [], KHOI: [], BAY: []}; d.gio = np.array([p.gio(f/24) for f in range(d.N)]); d.o = {}      # ô hình -> chỉ số
        d.may = [p._may_o(f) for f in range(d.N)]
        den = next((o for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), None); m = np.array(den.data.color[:]) if den else np.ones(3); r = min(1., float(m @ [.3, .59, .11])*den.data.energy/2.9) if den else 1.
        toi = den and r < .8; d.anh_sang = ((.35+.65*m/m.max())*min(1., r*1.35) if toi else .8+.2*m/m.max()) if den else m      # khói, bụi theo màu nắng của cảnh; đêm trăng còn hơn nửa, ngả xanh
        d.anh_mua = d.anh_sang; tt_ = getattr(p, '_tt_troi', None) or {}
        if den and tt_.get('kieu') in ('mua', 'u_am'):      # mây che nắng nhưng ánh trời vẫn soi khói, bụi: không lấy theo nắng còn lại mà đen kịt
            km = .55+.45*min(1., tt_['manh']); d.anh_sang = np.minimum(1., np.asarray(d.anh_sang)/(1-.3*km)) if p.mon_bc.get('gio') == 'dem' else np.array((.79, .81, .84))
        d.dat_, d.duong_ = ((.93, .84, .69), (.74, .65, .52)) if p.loai_bc == 'rung' else ((.90, .90, .93), (.66, .67, .72))      # màu bụi đường, bụi lúc tan
        if toi: d.dat_, d.duong_ = (tuple(.5*x+.44 for x in q) for q in (d.dat_, d.duong_))      # ban đêm bụi nhạt màu đi, không ngả nâu
        tt = getattr(p, '_tt_troi', None) or {}
        d.xa_ = (.83, .84, .88), (.93, .94, .97)      # khói ống xả
        d.tuyet_ = p.mon_bc.get('tuyet', 0) > 30 or tt.get('kieu') == 'tuyet'; dem = p.mon_bc.get('gio') == 'dem'
        if d.tuyet_:      # đường phủ tuyết: bánh xe hất tuyết trắng, không phải bụi nâu; đêm thì trắng xanh, vẫn sáng hơn mặt đường
            g = np.maximum(np.asarray(d.anh_sang, float)*np.ones(3), .05); d.dat_, d.duong_ = (tuple(np.array(c)/g) for c in (((.66, .77, .98), (.46, .57, .84)) if dem else ((.95, .98, 1.), (.78, .87, 1.)))); d.xa_ = tuple(tuple(np.array(c)*(.8 if dem else 1.)/g) for c in ((.84, .88, .94), (.92, .95, 1.)))

    def ohinh(d, ten): return HINH_TEN.index(ten)

    def them(d, n, P, t, V=(0, 0, 0), song=1., nang=0., can=0., c0=.2, c1=.5, mau=(1, 1, 1), dam=1., mau2=None, goc=None, quay=0., kieu=KHOI, hinh=0, neo=0, san=-1e3, vien=0., rg=None, nhom=None):
        """n hạt cùng loại; mỗi tham số là một số, hoặc mảng n dòng."""
        if n <= 0: return
        A = np.zeros((n, 28)); rg = rg or _hat(len(d.hat[KHOI]), n, float(np.ravel(t)[0])); mau2 = mau if mau2 is None else mau2
        A[:, 0:3], A[:, 3], A[:, 4:7], A[:, 7], A[:, 8], A[:, 9], A[:, 10], A[:, 11], A[:, 12:15], A[:, 15] = P, t, V, song, nang, can, c0, c1, mau, dam
        A[:, 16:19], A[:, 19] = mau2, rg.uniform(0, 6.283, n) if goc is None else goc; A[:, 20], A[:, 21], A[:, 22], A[:, 23], A[:, 24], A[:, 25], A[:, 26] = quay, kieu, hinh, neo, san, rg.random(n), vien
        if np.ndim(vien) == 0 and (kieu == KHOI or kieu in (HINH, BAY) and vien == 0 and np.ndim(hinh) == 0 and hinh not in (d.ohinh('lap_lanh'), d.ohinh('giay'))): A[:, 12:15] *= d.anh_sang; A[:, 16:19] *= d.anh_sang
        elif kieu == LUA and vien: A[:, 16:19] *= d.anh_sang
        d.hat[nhom if nhom is not None else VET if kieu in (VET, VONG) else KHOI].append(A)

    # xe n ở giờ phim t: chỗ, hướng, tốc độ (nội suy giữa các khung)
    def cho(d, n, t):
        x = min(max(t*24+1, 0), len(n.vet)-1.001); i = int(x); a, b = n.vet[i], n.vet[i+1]; k = x-i
        return a['P'].lerp(b['P'], k), a['h']+(b['h']-a['h'])*k, a['v']+(b['v']-a['v'])*k, a
    def diem(d, n, t, q):
        P, h, *_ = d.cho(n, t); c, s = math.cos(h), math.sin(h); return np.array([P.x+q[0]*c-q[1]*s, P.y+q[0]*s+q[1]*c, P.z+q[2]])

    def ra(d):
        p = d.p
        if d.k > 0:
            for i, n in enumerate(p.nv): d.xe(n, i)
            d.nen_san()
        w = bpy.context.scene.world; bien = w.get('NTV_BIEN') if w else None
        if bien is not None: [d.loi_nuoc(n, i, bien) for i, n in enumerate(p.nv) if getattr(n, 'la_nguoi', False)]
        d.goi()
        if p._tt_troi: d.troi(p._tt_troi)
        H = []; nhom = np.zeros((d.N, 6), 'f4'); dau = 0
        for g, k in enumerate((VET, KHOI, BAY)):
            A = np.concatenate(d.hat[k]) if d.hat[k] else np.zeros((0, 28)); A = A[np.lexsort((A[:, 3], (k == BAY) & (A[:, 21] == BIEU)))]      # biểu tượng vẽ sau cùng, lá không đè lên
            if len(A) and k != BAY:
                het = np.maximum.accumulate((A[:, 3]+A[:, 7])[::-1])[::-1]      # từ đây về sau, hạt sống lâu nhất chết lúc nào
                hs = A[:, 3]+A[:, 7]; cuoi = np.searchsorted(A[:, 3], d.gio, 'right'); dau_ = np.array([next((i for i in np.flatnonzero(hs[:c] > u)[:1]), c) for u, c in zip(d.gio, cuoi)]); nhom[:, g*2], nhom[:, g*2+1] = dau+dau_, dau+cuoi
            else: nhom[:, g*2], nhom[:, g*2+1] = dau, dau+len(A)
            H.append(A); dau += len(A)
        man, chu = d.man(), d.chu(); neo = np.zeros((d.N, 8, 4), 'f4'); xe = []
        for i, n in enumerate(p.nv[:8]):
            M = np.array([v['M'] for v in n.vet[1:d.N+1]]); neo[:, i, :3] = M[:, :3, 3]; neo[:, i, 3] = [v['h'] for v in n.vet[1:d.N+1]]; K = n._do()
            xe.append(dict(M=M, quay=np.array([v['lan'] for v in n.vet[1:d.N+1]]), hop=[[float(x) for x in K['lo']], [float(x) for x in K['hi']]], banh=K['banh'][:4]))
        q = d.goc; nhom, neo, chu['chu_dau'] = nhom[q], neo[q], chu['chu_dau'][q]
        for x in xe: x['M'], x['quay'] = x['M'][q], x['quay'][q]
        chu.update(hat=np.concatenate(H).astype('f4'), nhom=nhom, man=man, neo=neo, xe=xe, khoi=ve_cum_khoi(), muc=p.muc); return chu

    # ── tự động theo chuyển động của xe
    def xe(d, n, i):
        p, k = d.p, d.k; K = n._do(); rg = _hat('xe', i, n.ten); r_sau = [b for b in K['banh'] if b[1] > 0] or K['banh']; to = min(2.6 if 'co_xe' in n.xe else 1.25, .55+.5*K['banh'][0][2]); dat, duong = d.dat_, d.duong_; rung = p.loai_bc == 'rung'
        viec = [(w, p.gio(w['t'])) for w in n.viec_hd]; vet = n.vet; q_cu = None; du = [0.]*4; dot = lambda x: rg.uniform(-1, 1, 3)*x
        def bui(m, C, u, tre, huong, v, manh, z):
            kh = rg.random((m, 3)); cung = manh > .15; mau = np.array((.97, .97, .99) if cung and not rung and not d.tuyet_ else dat)
            V = -huong*(.06*v+(1.3 if cung else .5))+(kh-.5)*[1.6, 1.6, .6]+[0, 0, .75 if cung else .5]
            d.them(m, C+(kh-.5)*[.35, .35, .1], u-kh[:, 0]*tre, V, .55+.45*kh[:, 1]+.45*manh, -.25, 1.6, (.20+.06*manh)*to, (.62+1.0*manh)*to, mau, (.42 if cung else .36 if rung else .24)+.25*manh, np.array(duong)*.5+.5*mau, quay=(kh[:, 2]-.5)*2.2, hinh=rg.integers(0, 4, m), san=z, rg=rg)
        day = lambda v: (1.15 if rung else .62)*min(1, max(0, (v-6)/7))*k*(.6 if k < 1 else 1)      # số hạt bụi mỗi mét
        nhip = 0; v = vet[1]['v']; co_may = 0 if p._kieu_xe(n) == 'xe_dap' else 1
        for b in r_sau[:4] if vet[1]['khong'] < .3 and not getattr(n, 'la_nguoi', False) else ():      # đầu phim xe đang chạy thì sau xe đã có bụi
            for x in rg.random(round(v*day(v))):
                c_ = n._chieu(0); q = n.s0-c_*(v*x+b[1]+b[2]*.25)
                if q > 0: P, h = p.duong(q); C = np.array(P)+np.array([math.cos(h), math.sin(h), 0])*(n._lan(0)+c_*b[0]); bui(1, C+[0, 0, .05], -x, 0, c_*np.array([math.sin(h), -math.cos(h), 0]), v, 0, C[2])
        for f in range(0 if getattr(n, 'la_nguoi', False) else d.N):      # người đi bộ không có bánh xe, khói xả
            v0, v1 = vet[f+1], vet[f+2]; t = f/24; u = d.gio[f]; v = v0['v']; a = (v1['v']-v0['v'])*24; tr = v0['khong'] > .3; huong = np.array([math.sin(v0['h0']), -math.cos(v0['h0']), 0])      # chiều chạy
            if n.viec_lai: huong, a, v = huong*(1 if v >= 0 else -1), (abs(v1['v'])-abs(v))*24, abs(v)      # đang lùi
            truot = max([bao(u-e, .15, w['dai'], .25) for w, e in viec if w['loai'] in ('truot', 'xoay')], default=0.); chay = max([bao(u-e, .1, .55, .2) for w, e in viec if w['loai'] == 'tang_toc'], default=0.)
            phanh = max([bao(u-e, .06, p.gio(w['t']+w['dai'])-e, .1) for w, e in viec if w['loai'] == 'phanh'], default=0.); du_u = d.gio[f]-d.gio[f-1] if f else 1/24
            if a < -9 and v > 2.5: phanh = max(phanh, min(1, (-a-9)/8))
            manh = max(truot, phanh, chay)*(not tr)
            for j, b in enumerate(r_sau[:4]):
                if tr: continue
                C = d.diem(n, t, (b[0], b[1]+b[2]*.25, .05)); z = v0['z0']
                # bụi khi chạy: theo quãng đường; khói lốp: theo thời gian
                du[j] += v*du_u*day(v)+manh*du_u*40*k*(.6 if k < 1 else 1)
                m = int(du[j]); du[j] -= m; m = min(m, 7)
                if m: bui(m, C, u, du_u, huong, v, manh, z)
                # vệt bánh: mỗi khung một đoạn nằm trên mặt đường
                if max(truot, phanh, chay*.8) > .25 and vet[f+2]['khong'] < .3:
                    for c in ([b] if manh < 1.1 else []):
                        A, B = d.diem(n, t, (c[0], c[1], 0)), d.diem(n, (f+1)/24, (c[0], c[1], 0)); D = B-A; A[2], B[2] = v0['z0'], v1['z0']; D[2] = 0; L = float(np.hypot(*D[:2]))
                        if .02 < L < 3: P = (A+B)/2; P[2] += .025; d.them(1, P, u, D/L*(L+.03), 7., c0=c[3]*.78, c1=c[3]*.78, mau=(.07, .06, .07) if not rung else (.26, .17, .10), dam=.5*max(truot, phanh, chay), kieu=VET, rg=rg)
            # khói xả: phì phò lúc chậm, dày khi tăng ga (xe đạp không có máy)
            nhip += du_u*(3.2+2.5*min(1, max(0, a/6)))*min(1, k+.2)*co_may
            if nhip >= 1 and v < 13+6*(a > 2):
                nhip -= 1; C = d.diem(n, t, (K['lo'][0]*.45, K['hi'][1]*.93, min(.55, .25*K['hi'][2]))); kh = rg.random(3); d.them(1, C, u, -huong*(.9-.35*v*.1)+(kh-.5)*.4+[0, 0, .55], .9, -.35, 1.5, .10*to, .42*to, d.xa_[0], .42, d.xa_[1], quay=1., hinh=int(kh[0]*4), rg=rg)
            elif nhip >= 1: nhip -= 1
            # lửa bứt tốc: gắn vào đuôi xe
            for w, e in viec:
                if w['loai'] != 'tang_toc' or not 0 < u-e-.16 < max(.65, w['dai']): continue
                m = max(2, round(5*min(1.3, .5+.5*k))); s_ = .75 if u-e > .6 else 1.25
                for x in (.32, -.32):
                    kh = rg.random((m, 4)); y0, z0 = K['sau']+K['banh'][0][2]*.9, max(.42, .24*min(3, K['hi'][2])); d.them(m, np.c_[x*K['hi'][0]*3.0+(kh[:, 0]-.5)*.12, np.full(m, y0), z0+(kh[:, 1]-.5)*.12], u-kh[:, 2]*du_u, np.c_[(kh[:, 0]-.5)*.7, 10+7*kh[:, 3], (kh[:, 1]-.3)*.9], .18+.16*kh[:, 3]*s_, 0, 3.5, .40*to*s_, .07, (1, .93, .55), 1., (1, .30, .04), kieu=LUA, neo=i+1, hinh=rg.integers(0, 4, m), rg=rg)
                if rg.random() < .5*k: kh = rg.random((2, 3)); d.them(2, d.diem(n, t, (0, K['hi'][1], .4))+(kh-.5)*.5, u, -huong*(2+3*kh[:, :1])+(kh-.5)*3+[0, 0, 1.6], .45, 7, .6, .05, .02, (1, .9, .5), 1., (1, .45, .1), kieu=SANG, san=v0['z0'], rg=rg)
        for t, ten, ai, manh in p.su_kien:
            if ai is not n: continue
            u = p.gio(t); z = float(d.cho(n, t)[0].z); sz = float(p.duong(min(p.dai, n.s0+n._s(t)))[0].z)
            if ten == 'dap_dat':
                for b in K['banh']: d.bui_vong(d.diem(n, t, (b[0], b[1], 0))*[1, 1, 0]+[0, 0, sz], u, .8*to*min(1.4, .6+manh*.5), round(9*min(1.4, k+.2)), rg, v=np.array(d.cho(n, t)[2])*.25, h=d.cho(n, t)[1])
                d.vong(d.diem(n, t, (0, 0, 0))*[1, 1, 0]+[0, 0, sz+.04], u, K['hi'][1]*1.7, .45, (1, 1, 1), .5)
            elif ten == 'len_doc': pass
            elif ten == 'roi_doc':      # rời dốc: bụi hất ra sau, tia sáng, vệt gió hai bên
                C = d.diem(n, t, (0, K['sau'], .1)); d.bui_vong(C, u, .7*to, round(12*min(1.4, k+.2)), rg, v=float(d.cho(n, t)[2])*.3, h=d.cho(n, t)[1]); d.tia(C, u, 10, .9, rg); m = round(9*min(1.4, k+.2)); kh = rg.random((m, 3)); ben = np.sign(kh[:, 0]-.5)
                d.them(m, np.c_[ben*(K['hi'][0]*(1+.25*kh[:, 1])), K['hi'][1]*(kh[:, 2]*1.6-.6), .4+kh[:, 1]*K['hi'][2]*.8], u+kh[:, 2]*.5, (0, 9, 0), .35, 0, 0, .05, .03, (1, 1, 1), .55, (.85, .95, 1), kieu=SANG, neo=i+1, rg=rg)
            elif ten == 'tang_toc': d.bui_vong(d.diem(n, t+.2, (0, K['hi'][1], 0)), p.gio(t+.2), 1.1*to, round(12*min(1.4, k+.2)), rg); d.vong(d.diem(n, t+.22, (0, K['hi'][1]+.2, .06)), p.gio(t+.22), 2.6, .3, (1, .85, .4), .8)
            elif ten == 'xoay':
                x = t+next(w['dai'] for w in n.viec_hd if w['loai'] == 'xoay' and w['t'] == t)+.05
                if not any(abs(b[0]-x) < 1.2 for b in n.bieu): n.bieu.append((x, 'sao', .8, 1.2))
            elif ten == 'cham_ve':
                w = next(w for w in n.viec_hd if w['loai'] == 'cham_ve' and w['t'] == t); C = d.diem(n, t, (K['hi'][0] if w['gap'] > 0 else K['lo'][0], -.3, K['banh'][0][2]*1.7)); d.tia(C, u, 14, 1., rg); d.manh_hinh(C, u, 'sao', 6, 1., rg)
            elif ten == 'lac_lu':
                w = next(w for w in n.viec_hd if w['loai'] == 'lac_lu' and w['t'] == t); buoc = 60/w['nhip']*4
                n.bieu += [(x, 'not_nhac', .7, 1.3) for x in np.arange(t+.2, t+w['dai'], buoc) if not any(-1.4 < b[0]-x < 1.4 for b in n.bieu)]
        # nét mặt đổi thì hiện biểu tượng, thưa thôi
        truoc = -9.
        for t, ten in sorted(n.mat_doi):
            if ten in TU_MAT and t > .35 and t-truoc > (3.5 if k < 1 else 2.4) and not any(abs(b[0]-t) < 1.6 for b in n.bieu): n.bieu.append((t+.08, TU_MAT[ten], .85, None)); truoc = t
        n.tu_dong_xong = True

    def nen_san(d):
        """Vài chiếc lá, đốm nắng trôi trong không khí cho cảnh khỏi trống."""
        g = d.p.mon_bc; cay = g.get('kieu_cay'); ten, m = ('tuyet', 70) if g.get('tuyet', 0) > 0 else ('dom_sang', 34) if g.get('gio') == 'dem' else ('cat', 30) if cay == 'xuong_rong' else ('cat', 18) if cay in ('pha_le', 'keo', 'kho') else ('la', 34) if d.p.loai_bc == 'rung' else ('canh_hoa', 22)
        if d.p._tt_troi and d.p._tt_troi['kieu'] != 'u_am': return      # đang mưa, tuyết thì không có lá, cánh hoa bay
        if not any(v['ten'] in QUANH_MAY and v['tai'] is None for v in d.p._viec_hu): d.bay(ten, round(m*d.k), -1, None, 1, 'san')      # có từ trước giây 0 để khung đầu đã đủ

    # ── món ghép sẵn
    def bui_vong(d, C, u, to, m, rg, v=0., h=0.):
        g = np.arange(m)/max(m, 1)*6.283+rg.random(); kh = rg.random((m, 3)); hu = np.c_[np.cos(g), np.sin(g), np.zeros(m)]
        d.them(m, C+hu*.25*to+[0, 0, .12], u, hu*(2.6+1.6*kh[:, :1])*to+[math.sin(h)*v, -math.cos(h)*v, 0]+np.c_[0*g, 0*g, .5+.7*kh[:, 1]], .55+.35*kh[:, 2], -.2, 3.2, .28*to, .85*to, d.dat_ if d.tuyet_ else np.array(d.dat_)*.5+.5, .62, d.dat_, quay=(kh[:, 0]-.5)*3, hinh=rg.integers(0, 4, m), san=float(C[2]), rg=rg)
    def vong(d, C, u, r, song, mau, dam): d.them(1, C, u, (1, 0, 0), song, c0=.15*r, c1=r, mau=mau, dam=dam, kieu=VONG)
    def tia(d, C, u, m, to, rg, mau=None):
        m = max(4, round(m*min(1.3, d.k+.3))); V = rg.normal(size=(m, 3)); V /= np.linalg.norm(V, axis=1)[:, None]; V[:, 2] = abs(V[:, 2])*.9+.15
        d.them(m, C, u, V*rg.uniform(3, 8, (m, 1))*to, rg.uniform(.3, .65, m), 9, 1.2, .07*to, .02, mau or (1, .95, .7), 1., mau or (1, .5, .1), kieu=SANG, san=float(C[2])-2, rg=rg)
    def phao_hoa(d, v, rg):
        """Pháo hoa: mỗi bông một vệt phóng lên rồi bung tròn, tia kéo đuôi, sa xuống. Ngày thì tia đậm màu kèm khói màu, đêm thì tia phát sáng."""
        p = d.p; ngay = p.mon_bc.get('gio') != 'dem'; vien = .3 if ngay else 0.; k = min(1.2, d.k+.3)
        for i, (t, C, R) in enumerate(v.get('bong', ())):
            u = p.gio(t); R *= v['to']*(1., .78, .9)[i % 3]; xa = R/10; a, b = (tuple(x+(1-x)*max(0., .55-max(v['mau']))*.9 for x in v['mau']),)*2 if v['mau'] else MAU_PHAO[(i*5+int(rg.integers(0, 6)))%6]
            if v['mau'] and i % 2: b = tuple(.45*x+.55 for x in a)      # một màu thì bông xen tia nhạt cho khỏi đơn điệu
            n = round(64*k); j = np.arange(n)+.5; f = np.arccos(1-2*j/n); g = j*2.39996+rg.random()*6; D = np.c_[np.sin(f)*np.cos(g), np.sin(f)*np.sin(g), np.cos(f)]*rg.uniform(.86, 1.06, (n, 1)); D[::3] *= .58      # lớp trong nhỏ hơn
            mau = np.where((np.arange(n) % 3 == 0)[:, None], b, a); song = rg.uniform(1.35, 1.95, n)
            for h in range(7):      # cùng một đường bay, mỗi hạt sinh trễ một chút: thành đuôi tia nhỏ dần
                d.them(n, C, u+.045*h, D*R*2.6, song-.03*h, .30*R/10*4, 2.6, (.60-.055*h)*xa, (.26-.025*h)*xa, mau*(1-.05*h) if ngay else mau, 1-.10*h if ngay else .62-.07*h, mau, kieu=SANG, vien=vien, rg=rg)
            d.them(1, C, u, (0, 0, 0), .30, 0, 0, *((3.2*xa, 7.5*xa, (1, .98, .88), .95, a) if ngay else (1.6*xa, 7.*xa, b, .8, a)), kieu=SANG, vien=.5 if ngay else 0., rg=rg)      # chớp lúc bung
            m = round(16*k); d.them(m, C+rg.normal(size=(m, 3))*R*.42, u+rg.uniform(.7, 1.5, m), (0, 0, -1.2*xa), .45, 0, 0, 1.1*xa, .2*xa, (1, .98, .80), 1., b, 0., 0., HINH, d.ohinh('lap_lanh'), rg=rg)      # tia lép bép cuối bông
            m = 9; d.them(m, C, u-.5+np.arange(m)*.055, (0, 0, 0), .34, 0, 0, .34*xa, .08*xa, (1, .95, .70), .9, (1, .70, .30), kieu=SANG, vien=vien, rg=rg); q = d.hat[KHOI][-1]; q[:, 2] -= (1-np.arange(m)/(m-1))*R*1.5; q[:, 0] += np.sin(np.arange(m)*.9)*.12*xa      # vệt phóng lên
            if ngay: m = round(11*k); d.them(m, C+rg.normal(size=(m, 3))*R*.18, u+.05+rg.random(m)*.1, rg.normal(size=(m, 3))*R*.55, rg.uniform(1.5, 2.3, m), .3, 2.2, 1.6*xa, 4.2*xa, np.array(a)*.55+.42, .5, np.array(a)*.25+.72, quay=rg.uniform(-.5, .5, m), hinh=rg.integers(0, 4, m), rg=rg)

    def manh_hinh(d, C, u, hinh, m, to, rg, mau=None):
        b = BIEU_TUONG.get(hinh); c0 = mau or (b[1] if b else (1, 1, 1)); V = rg.normal(size=(m, 3)); V /= np.linalg.norm(V, axis=1)[:, None]; V[:, 2] = abs(V[:, 2])
        d.them(m, C, u, V*rg.uniform(2, 4.2, (m, 1))*to+[0, 0, 1.4*to], rg.uniform(.6, .95, m), 5, 1.4, .24*to, .10*to, c0, 1., b[2] if b else c0, rg.uniform(-.5, .5, m), rg.uniform(-4, 4, m), HINH, d.ohinh(b[0] if b else hinh), vien=1., rg=rg)
    def da(d, n, t):
        if n is None: return np.zeros(3)
        _, _, v, a = d.cho(n, t); return np.array([math.sin(a['h0']), -math.cos(a['h0']), 0])*v
    def no(d, C, u, to, rg, mau=None, da=0., t=0.):
        k = min(1.3, d.k+.3); C = np.array(C, float); m = round(20*k); V = rg.normal(size=(m, 3)); V /= np.linalg.norm(V, axis=1)[:, None]; V[:, 2] = V[:, 2]*.6+.35; san = float(C[2])-1.2*to
        d.them(1, C, u, da*np.ones(3), .16, 0, 0, 2.6*to, 5.2*to, (1, .97, .8), 1., (1, .8, .3), kieu=SANG, vien=1.)
        d.them(2, C, u+np.array([0, .07]), da*np.ones(3), .42, 0, 0, .6*to, np.array([6.4, 4.4])*to, (1, .97, .8), .95, (1, .75, .25), kieu=SANG, vien=2.)      # vòng sóng quay về ống kính
        d.them(m, C+V*.45*to, u+rg.random(m)*.04, V*rg.uniform(4.8, 8, (m, 1))*to+da*rg.uniform(1.4, 2.2, (m, 1)), rg.uniform(.5, .85, m), -.7, 3.8, .8*to, 1.6*to, mau or (1, .86, .30), 1., (.35, .33, .38), quay=rg.uniform(-1.5, 1.5, m), kieu=LUA, hinh=rg.integers(0, 4, m), vien=1., san=san, rg=rg)
        d.tia(C, u, 34, 1.9*to, rg); d.vong(C*[1, 1, 0]+[0, 0, max(san, C[2]-1.)], u, 6.5*to, .45, (1, .93, .7), .85); d.manh_hinh(C, u, 'sao', round(7*k), 1.5*to, rg)
        L = d.p._quay.get((d.may[min(d.N-1, max(0, int(t*24)))][0], min(d.N-1, max(0, int(t*24)))))
        if L is not None:      # vài mảnh bay thẳng về ống kính
            m = round(7*k); D = np.array(L[0])-C; D /= max(1e-3, np.linalg.norm(D)); d.them(m, C+D*.6*to, u+.02, D*rg.uniform(9, 15, (m, 1))+rg.normal(size=(m, 3))*2.4+[0, 0, 1.2]+da, rg.uniform(.55, .8, m), 3, .5, .16*to, .24*to, np.array([(1, .82, .2), (1, .5, .1), (1, .95, .6)])[rg.integers(0, 3, m)], 1., (1, .4, .08), rg.uniform(0, 6, m), rg.uniform(-9, 9, m), HINH, d.ohinh('giay'), vien=.5, rg=rg)
    def nuoc(d, C, u, to, rg, da=0.):
        k = min(1.3, d.k+.3); m = round(34*k); g = rg.random(m)*6.283; e = rg.uniform(.35, 1, m)
        d.them(m, C+[0, 0, .1], u, np.c_[np.cos(g)*2.6*(1.2-e), np.sin(g)*2.6*(1.2-e), 3.2+3.6*e]*to+da, rg.uniform(.6, 1.05, m), 10, .3, .17*to, .07*to, (.82, .96, 1), .95, (.35, .75, 1), 0., 0., HINH, d.ohinh('giot'), vien=.5, san=float(C[2]), rg=rg)
        d.bui_mau(C, u, 9, to, (.93, .98, 1), rg, da=da); d.vong(C+[0, 0, .05], u, 2.6*to, .6, (.8, .95, 1), .8); d.vong(C+[0, 0, .05], u+.12, 1.8*to, .6, (.8, .95, 1), .6)
    def bui_mau(d, C, u, m, to, mau, rg, dai=0., len_=1., da=0.):
        kh = rg.random((m, 4)); d.them(m, C+(kh[:, :3]-.5)*.6*to, u+kh[:, 3]*dai, (kh[:, :3]-.5)*2.2*to+[0, 0, len_]+da, .8+.6*kh[:, 0], -.45, 1.4, .3*to, 1.05*to, mau, .75, np.array(mau)*.6+.38, quay=(kh[:, 1]-.5)*2, hinh=rg.integers(0, 4, m), rg=rg)
    def phao(d, C, u, to, rg, neo=0):
        m = round(70*min(1.4, d.k+.2)); mau = np.array([(1, .28, .33), (1, .78, .15), (.2, .75, 1), (.35, .85, .35), (.85, .4, 1), (1, .55, .8)])[rg.integers(0, 6, m)]; g = rg.random(m)*6.283
        r = rg.uniform(.15, 1, m); e = np.c_[np.cos(g)*r, np.sin(g)*r, rg.uniform(.1, 1.1, m)]; V = np.c_[np.cos(g)*r*7.5, np.sin(g)*r*7.5, rg.uniform(6, 15, m)]*math.sqrt(to)      # bắn ra thật nhanh rồi hãm lại, rơi lả tả
        d.them(m, np.asarray(C)+e*.75*to, u+rg.random(m)*.10, V, rg.uniform(1.7, 2.9, m), 7.5, 3.1, .15*to, .20*to, mau, 1., mau*.85, quay=rg.uniform(-9, 9, m), kieu=HINH, hinh=d.ohinh('giay'), san=-1e3 if neo else float(C[2])-1.6*to, neo=neo, rg=rg)
    BAY_KIEU = {   # hình, màu, cỡ, rơi, trôi, quay, cách vẽ
        'la': ('la', [(.98, .72, .18), (.93, .45, .13), (.55, .78, .22), (.98, .86, .3)], .20, -.75, .8, 2.2, HINH), 'canh_hoa': ('canh_hoa', [(1, .72, .82), (1, .85, .9), (1, .6, .74)], .16, -.55, .7, 1.8, HINH),
        'tuyet': ('tuyet', [(1, 1, 1)], .14, -1.0, .5, .8, HINH), 'bong_bong': ('bong', [(.7, .93, 1), (1, .8, .95), (.8, 1, .9)], .28, .45, .35, .2, HINH), 'dom_sang': ('bong', [(1, .88, .28), (.72, 1, .32), (1, .95, .5)], .34, .10, .42, 0., BAY), 'cat': ('bong', [(1, .86, .58), (1, .78, .45)], .14, -.12, 1.5, 0., BAY),
        'phao_giay': ('giay', [(1, .28, .33), (1, .78, .15), (.2, .75, 1), (.35, .85, .35), (.85, .4, 1)], .17, -1.5, .5, 7., HINH)}
    def bay(d, ten, m, t, dai, to, khoa):
        """Hạt trôi trong một hộp luôn bao quanh máy quay: ra khỏi mép này thì vào lại mép kia."""
        hinh, mau, co, roi, troi, quay, kieu = d.BAY_KIEU[ten]; rg = _hat('bay', ten, khoa); p = d.p; kh = rg.random((m, 6)); c = co*to*(.45+1.3*kh[:, 5]**2 if ten == 'dom_sang' else .75+.6*kh[:, 5]); u = p.gio(t); het = p.gio(p.giay+1) if dai is None else p.gio(t+dai); mau = np.array(mau)[rg.integers(0, len(mau), m)]
        if ten == 'tuyet': g = np.maximum(np.asarray(d.anh_sang, float)*np.ones(3), .05); mau = mau*np.array((.80, .90, 1.) if d.p.mon_bc.get('gio') == 'dem' else (.93, .97, 1.))*min(1., max(.95 if d.p.mon_bc.get('gio') == 'dem' else .66, 1.5*float(g.mean())))/g      # trời xám hay đêm thì nắng bù ngả vàng, sẫm: bông tuyết vẫn phải trắng hơn mặt đường
        d.them(m, kh[:, :3], u, np.c_[(kh[:, 3]-.3)*2*troi, (kh[:, 4]-.5)*2*troi, np.full(m, roi)*(.7+.6*kh[:, 5])], max(.3, het-u), 0, 0, c, c, mau, .95 if ten != 'cat' else .4, mau*.8, None, quay*(kh[:, 3]-.5)*2, BAY, d.ohinh(hinh), vien=-1. if ten in ('dom_sang', 'cat') else 0., rg=rg, nhom=BAY)      # vien=-1: đốm sáng mềm, nhấp nháy

    def troi(d, w):
        """Mưa: vệt nước quanh máy, vòng nước trên đường. Tuyết: bông tuyết bay quanh máy."""
        p = d.p; t0 = -6. if w['t'] <= 0 else p.gio(w['t']); het = p.gio(p.giay+1) if w['den'] is None else p.gio(w['den'])+.6; rg = _hat('troi', w['kieu'])
        if w['kieu'] == 'tuyet': d.bay('tuyet', round(620*w['manh']), w['t'] if w['t'] > 0 else -6, None if w['den'] is None else w['den']-(w['t'] if w['t'] > 0 else -6), .8, 'troi'); return
        if w['kieu'] != 'mua': return
        m = round(2200*w['manh']); kh = rg.random((m, 6)); mau = np.array((.84, .91, 1.))*(.55+.45*np.minimum(1, d.anh_mua))
        d.them(m, kh[:, :3], t0, np.c_[.7+.5*kh[:, 3], .25+.3*kh[:, 4], -(9.5+3.5*kh[:, 5])], het-t0, 0, 0, .006+.004*kh[:, 3], .34+.26*kh[:, 4], mau, .50+.22*kh[:, 5], kieu=MUA, goc=0., rg=rg, nhom=BAY)
        import thoi_tiet; a, b = thoi_tiet._vung(p); m = min(1600, round((b-a)*13*w['manh'])); q = rg.uniform(a, b, m); x = rg.uniform(-5.2, 5.2, m); C = np.empty((m, 3))
        for i in range(m): P, h = p.duong(float(q[i])); C[i] = P.x+math.cos(h)*x[i], P.y+math.sin(h)*x[i], P.z+.02-(.0025*x[i]**2 if p.loai_bc == 'rung' else 0)
        d.them(m, C, t0, 0, het-t0, 0, 0, .02, .09+.07*rg.random(m), mau, .55, kieu=VANH, goc=0., rg=rg, nhom=BAY)

    def loi_nuoc(d, n, i, bien):
        """Diễn viên lội biển: vòng nước loang quanh chân, bước nhanh hoặc nhảy thì bắn giọt."""
        p = d.p; rg = _hat('loi', i, n.ten); K = n._do(); r = min(.5, max(.16, K['hi'][0]*.55)); nho = -9.; truoc = None; L = getattr(n, 'L', .8)
        for f in range(0, d.N, 2):
            a = n.vet[f+1]; P = a['P']; sau = bien-P.z; u = d.gio[f]; v = float(np.hypot(*(np.array(n.vet[min(f+3, len(n.vet)-1)]['P'])-np.array(P))[:2]))*12; uot = .05 < sau < 1.2*L
            if uot and (truoc is False or v > 1.9*L and rg.random() < .35): to = .8 if truoc is False else .4+.25*min(2., v/L); m = round(14*to*min(1.3, .4+d.k)); g, e = rg.random(m)*6.283, rg.uniform(.3, 1, m); H = np.c_[np.cos(g), np.sin(g), 0*g]; d.them(m, np.array((P.x, P.y, bien))+H*r*.6, u, H*(.9*to)+[0, 0, 1]*(1.1+1.5*e[:, None])*to**.5, rg.uniform(.35, .6, m), 10, .3, .05*to+.012, .02, (.9, .98, 1), .95, (.6, .88, 1), 0., 0., HINH, d.ohinh('giot'), vien=.35, san=bien, rg=rg)
            if uot and u-nho > (.28 if v > .4 else .9): nho = u; d.them(1, (P.x, P.y, bien+.05), u, 0, 1.5, 0, 0, r*.7, r*(2.6 if v > .4 else 2.1), (.95, 1, 1), .75, kieu=VONG)
            truoc = uot

    def goi(d):
        """Hiệu ứng cảnh gọi thẳng, và biểu tượng trên đầu."""
        p = d.p
        for j, v in enumerate(p._viec_hu):
            ten, t, to, rg = v['ten'], v['t'], v['to'], _hat('goi', j, v['ten']); u = p.gio(t); nv = v['tai'] if v['tai'] in p.nv else None
            if ten in MAN_HINH: continue
            if ten == 'phao_hoa': d.phao_hoa(v, rg); continue
            if v['tai'] is None: d.bay(ten, round({'tuyet': 260, 'phao_giay': 150, 'la': 90, 'canh_hoa': 100, 'bong_bong': 40, 'dom_sang': 70}[ten]*to*max(.5, min(1.3, d.k))), t, v['dai'], 1, j); continue
            if nv is not None:
                K = nv._do(); phia = K['lo'][0]-.9 if nv._lan(t) < 0 else K['hi'][0]+.9; L = v['lech'] or {'no': cho_no(nv), 'nuoc': (0, K['truoc'], 0), 'bui': (0, K['sau'], .1), 'lua': (0, K['hi'][1], .5), 'phao_giay': (0, 0, K['hi'][2]+.2), 'lap_lanh': (0, 0, K['hi'][2]*.7)}.get(ten, (0, K['hi'][1]*.9, .5)); C = d.diem(nv, t, L)
            else: C = np.array(v['tai'])+(v['lech'] or (0, 0, 0))
            lan = [(t, C)]
            if v['dai'] and ten not in ('khoi', 'lua'): lan = [(t+i*b, d.diem(nv, min(t+i*b, p.giay), L) if nv else C) for b in ({'no': .35, 'nuoc': .22}.get(ten, .18),) for i in range(min(40, int(v['dai']/b)+1))]
            for t_, C_ in lan:
                u_ = p.gio(t_)
                if ten == 'no': d.no(C_, u_, to*1.25, rg, v['mau'], d.da(nv, t_), t_)
                elif ten == 'tia_lua': d.tia(C_, u_, 20, to, rg, v['mau'])
                elif ten == 'bui': d.bui_vong(C_, u_, to, 12, rg)
                elif ten == 'nuoc':
                    for x in ((K['lo'][0]-.25, K['hi'][0]+.25) if nv and not v['lech'] else (None,)): d.nuoc(C_ if x is None else d.diem(nv, t_, (x, K['truoc'], 0)), u_, to, rg, .6*d.da(nv, t_))
                elif ten == 'phao_giay': d.phao(L if nv else C_, u_, to, rg, p.nv.index(nv)+1 if nv else 0)
                elif ten == 'lap_lanh': m = 9; kh = rg.random((m, 4)); d.them(m, (np.c_[(kh[:, :2]-.5)*3, (kh[:, 2]-.3)*2]*to+(L if nv else C_)), u_+kh[:, 3]*.6, (0, 0, .3), .5, 0, 0, .34*to, .1, v['mau'] or (1, .97, .7), 1., (1, .85, .4), 0., 0., HINH, d.ohinh('lap_lanh'), p.nv.index(nv)+1 if nv else 0, rg=rg)
                else:      # khoi, lua: phun liên tục
                    D = v['dai'] or (1. if ten == 'khoi' else .8); m = round((16 if ten == 'khoi' else 46)*D*min(1.4, d.k+.3))
                    if ten == 'khoi': d.bui_mau(L if nv else C_, u_, m, to, v['mau'] or (.88, .89, .93), rg, D) if nv is None else [d.bui_mau(d.diem(nv, min(p.giay, t+x), L), p.gio(t+x), 2, to, v['mau'] or (.88, .89, .93), rg) for x in np.arange(0, D, .09)]
                    else: kh = rg.random((m, 4)); d.them(m, np.array(L if nv else C_)+(kh[:, :3]-.5)*.35*to, u_+kh[:, 3]*D, np.c_[(kh[:, :2]-.5)*.8, 1.6+1.6*kh[:, 2]]*to, .35+.25*kh[:, 0], 0, .8, .42*to, .06, (1, .92, .5), 1., (1, .28, .05), kieu=LUA, hinh=rg.integers(0, 4, m), neo=p.nv.index(nv)+1 if nv else 0, rg=rg)
        for i, n in enumerate(p.nv[:8]):
            K = n._do(); H = K['hi'][2]
            for t, ten, to, dai in n.bieu:
                hinh, a, b, D = BIEU_TUONG[ten]; c = (.17*min(H, 3.6)+.16)*to; ngang = K['hi'][0]*.42; D = dai or D; f0 = min(d.N-1, max(0, round((t+.1)*24))); cat = next((f/24-t for f in range(f0+1, d.N) if d.may[f][0] != d.may[f0][0]), 99); D = D if cat < .15 else min(D, cat);      # máy cắt sang cú khác thì thôi, khỏi rơi vào mặt ai ở cú sau
                roi = ten in ('mo_hoi', 'nuoc_mat'); so = 3 if ten in ('tim', 'ngu', 'sao') else 2 if roi else 1; nay = .5 if ten in ('tim', 'ngu', 'not_nhac') else -.25 if roi else .08
                xs = [(-1)**j*ngang*(.35+.45*j) if ten != 'ngu' else ngang*(.4+.35*j) for j in range(so)]; dx, dz, ti = d.cho_bieu(n, t, D, xs, K['lo'][1]*.35, H+c*.55, c, nay)
                for j, x in enumerate(xs):      # tim, sao, Z bay thành chùm. Chạy theo giờ thật của phim, quay chậm không làm hiện trễ
                    s_ = (1-.24*j)*ti; d.them(1, (x*ti+dx, K['lo'][1]*.35, H+c*.55+dz), t+.14*j, (0, 0, nay), D, 0, 0, c*s_, c*s_, a, 1., b, .16*(-1)**j if not roi else 0., 0., BIEU, d.ohinh(hinh), i+1, vien=1., nhom=BAY)

    def cho_bieu(d, n, t, D, xs, y, z, c, nay):
        """Dời biểu tượng sang bên, lên cao hoặc thu nhỏ khi nó rơi vào mặt nhân vật nào đó trên màn hình."""
        p = d.p; f0 = min(d.N-1, max(0, round((t+.2)*24))); fs = [f for f in {f0, *(min(d.N-1, round((t+D*k)*24)) for k in (.35, .6, .9))} if 0 <= f < d.N and d.may[f][0] == d.may[f0][0]]; mat = {f: p._mat_man(f) for f in fs}; tot = None
        if not any(mat.values()): return 0., 0., 1.
        for ti in (1., .75, .55):
            for dz in (0., .45, .9):
                for dx in (0., .7, -.7, 1.3, -1.3, 2., -2.):
                    che = 0.
                    for f in fs:
                        M = n.vet[f+1]['M']; h = n.vet[f+1]['h']; co, si = math.cos(h), math.sin(h); L = np.array([[x*ti+dx, y, z+dz+nay*max(0, f/24-t)] for x in xs]); q = p._chieu(f, np.c_[L[:, 0]*co-L[:, 1]*si, L[:, 0]*si+L[:, 1]*co, L[:, 2]]+M[:3, 3])
                        if q is None: continue
                        k = p._tc.get((d.may[f][0], f), d.may[f][1].get('tieu_cu', 35))/36*_ong_khung()
                        for j, (X, Y, Z) in enumerate(q):
                            if Z < 1: continue
                            r = min(c*(1-.24*j)*ti*k/Z, .19*.5); X, Y = max(-.889+r, min(.889-r, X)), max(-_nua_cao()+r, min(_nua_cao()-r, Y))      # như máy vẽ: luôn nằm trong khung
                            for _, a0, b0, a1, b1 in mat[f]: che = max(che, max(0, min(X+r*.8, a1)-max(X-r*.8, a0))*max(0, min(Y+r*.8, b1)-max(Y-r*.8, b0))/(2.56*r*r))
                    gia = 2*max(0, che-.04)+.12*abs(dx)+.10*dz+.5*(1-ti)
                    if tot is None or gia < tot[0]-1e-9: tot = gia, dx, dz, ti
        return tot[1:]

    # ── màn hình
    def man(d):
        p, k = d.p, d.k; M = np.zeros((d.N, SO_MAN), 'f4'); may = {}; tat = k <= 0; mm = sorted(p._mau, key=lambda x: x[0])
        def tong(t):
            c = MAU_SAC['thuong']; q = np.array([1, 1, 1, 1, 1, 0.] if tat else [*c[:2], *c[2], c[3]], float)
            for a, ten, tr in mm: c = MAU_SAC[ten]; q = q+(np.array([*c[:2], *c[2], c[3]])-q)*(1. if a <= 0 else float(muot((t-a)/tr)))      # đặt từ giây 0 thì có ngay khung đầu
            return q
        them = [(f-1, p.cu_hien()[c]['o'].name) for f, c in p.hinh_goc[p.so_khung:] if c is not None and f <= p.so_khung]      # hình thêm khi hai cú hòa vào nhau: cùng giây, máy kia
        M = np.concatenate([M, np.zeros((len(them), SO_MAN), 'f4')]); d.goc = [*range(d.N), *(f for f, _ in them)]
        for h, f in enumerate(d.goc):
            t = f/24; u = d.gio[f]; o, tt = d.may[f] if h < d.N else (them[h-d.N][1], p._tt_may.get(them[h-d.N][1], {})); nv = tt.get('nv'); m = M[h]; m[:6] = tong(t); m[6] = min(1.2, .55*k); m[15] = min(1.2, .8*k); m[14] = 0 if tat else .34 if k < 1 else .5; m[19] = u; m[20] = t; m[21] = may.setdefault(o, len(may)); L = p._quay.get((o, f))
            dich = nv.vet[f+1]['P'] if nv is not None else tt.get('nhin')
            if L is not None and dich is not None: m[12] = max(1., np.linalg.norm(np.array(L[0])-np.array(dich))-(nv._do()['hi'][1]*.2 if nv is not None else 0))      # nét ở nhân vật, ở cả cú máy đứng
            if (o, f) in p._net: m[12] = max(1., p._net[o, f])
            if nv is not None and tt.get('theo'):
                v = nv.vet[f+1]['v']; tl = max([bao(u-p.gio(w['t'])-.18, .25, max(.65, w['dai']), .5) for w in nv.viec_hd if w['loai'] == 'tang_toc'], default=0.)
                m[7] = 0 if tat else min(1, max(max(0, (v-17)/9)*.3, tl*.85))*min(1.2, k); m[18] = tl*.045*min(1, k)
                m[13] = 0 if tat else .75*max(0, min(1, (p._ong.get((o, f), tt['tieu_cu'])-34)/5))*min(1.2, k)
            for a, b, manh in p._mo:
                if a <= t < b: m[13] = manh; m[12] = m[12] or 8
            for a, ten, _, _2 in p.su_kien:
                x = t-a
                if ten == 'no' and 0 <= x < .2: m[8:12] = 1, .95, .8, max(m[11], .4*(1-x/.2)*max(.5, min(1, k)))
                if ten == 'cham_ve' and 0 <= x < .1: m[8:12] = 1, 1, 1, max(m[11], .2*(1-x/.1))
            for v in p._viec_hu:
                x = t-v['t']; D = v['dai'] or {'loe_sang': .28, 'vach_toc': 1.}.get(v['ten'], 0)
                if v['ten'] == 'loe_sang' and 0 <= x < D: m[8:12] = *(v['mau'] or (1, 1, 1)), max(m[11], min(1, .9*v['to'])*(1-x/D)**1.5)
                if v['ten'] == 'vach_toc': m[7] = max(m[7], min(1.2, .9*v['to'])*bao(x, .12, D, .2))
        return M

    # ── chữ
    def chu(d):
        p = d.p; chu = {}; ban = []; dau = np.zeros((d.N, 2), 'f4'); kieu = []; kho = p._kho_chu; hy = _nua_cao(); khung = [[] for _ in range(d.N)]
        for c in p._chu:
            ds, rong = xep_chu(c['loi'], kho); K = c['K']; mau = MAU_CHU[c['mau']]; b = len(kieu); kieu.append([*mau[0], 0, *mau[1], 0, *mau[2], .055 if c['kieu'] != 'phu' else .05, *mau[3], .11 if c['kieu'] != 'phu' else .0]); rg = _hat('chu', b, c['loi']); lac = rg.uniform(-1, 1, (len(ds), 2)); n = len(ds); dau_ = any(ord(k_) > 0xBF for k_ in c['loi'])
            for f in range(max(0, math.ceil(c['t']*24-1e-6)), min(d.N, math.ceil((c['t']+c['dai'])*24))):
                x = f/24-c['t']; con = c['dai']-x; ax, ay = c['cho']; x0 = 0.
                if c['tai'] is not None:
                    q = d.chieu(c['tai'], f)
                    if q is None: continue
                    ax = ay = 0; g = min(.80-rong*K/2, .80); ox, oy = max(-g, min(g, q[0])), max(-hy+.82*K, min(hy-(1.06 if dau_ else .6)*K, q[1]+.5*K))
                else: ox = oy = 0.; g = max(0, .84-rong*K/2)/.8889; ax = max(-g, min(g, ax)); ay = max(-1+.82*K/hy, min(.94-(.97 if dau_ else .55)*K/hy, ay))
                for i, (o, vx) in enumerate(ds):
                    if o is None: continue
                    xx, sx, sy, r, al, yy = (vx-rong/2)*K, 1., 1., 0., 1., -.32*K
                    if c['kieu'] == 'no':
                        z = bung(x/.2)*(1+.10*float(lo_xo(x-.16, 4, 9))); ra = float(muot((.14-con)/.14)); z *= 1+.25*ra; al = 1-ra; r = lac[i, 0]*.09+.03*math.sin(x*9+i); xx *= z*1.04; yy = yy*z+lac[i, 1]*.05*K+.012*math.sin(x*11+i*1.7)*K; sx = sy = z
                    elif c['kieu'] == 'vut':
                        e = bung(x/.24); ra = float(muot((.18-con)/.18)); xx += -(1-e)*1.7+ra*1.9; sx = 1+.5*(1-min(1, x/.2))+.5*ra; r = .06; yy += xx*.10; al = 1-ra**3
                    elif c['kieu'] == 'ten':
                        y = x-i*min(.045, .6/n, max(0., c['dai']-.7)/n)
                        if y <= 0: continue
                        e = bung(y/.3); q = float(lo_xo(y-.22, 2.6, 6)); ra = float(muot((.3-con+i*.008)/.22)); yy += (1-e)*.5+.010*math.sin(2.6*x+i*.55); sy = (1-.22*q)*(1-ra); sx = (1+.16*q)*(1-ra); r = .05*lac[i, 0]*(1-e)*6; al = min(1, y/.08)
                    else: e = float(muot(x/.2)); ra = float(muot((.2-con)/.2)); yy -= (1-e)*.03; al = e*(1-ra)
                    if al <= .004 or sx <= .01 or sy <= .01: continue
                    khung[f].append((ax, ay, ox+xx, oy+yy, K*sx, K*sy, r, al, o, b, x, 0))
        for f, k in enumerate(khung): dau[f] = len(ban), len(k); ban += k
        chu.update(chu=np.array(ban, 'f4').reshape(-1, 12), chu_dau=dau, kieu=kieu, sdf=np.concatenate([ve_hinh(), *[x[None] for x in kho.get('anh', [])]])); return chu

    def chieu(d, n, f):
        """Đỉnh đầu nhân vật trên màn hình, đơn vị là chiều cao hình 16:9, gốc giữa hình."""
        o, tt = d.may[f]; L = d.p._quay.get((o, f))
        if L is None: return None
        q = d.p._chieu(f, d.diem(n, f/24, (0, 0, n._do()['hi'][2]))); return None if q is None or q[2] < .5 else (float(q[0]), float(q[1]))


# ───────────────────────── hình vẽ: trường khoảng cách để phóng to mấy cũng nét ─────────────────────────
def _sdf(anh, tam):
    """anh: mảng 0..1 cỡ bội số của O_SDF. tam: khoảng cách (tính theo bề ngang ô) ứng với 0..1."""
    from scipy.ndimage import distance_transform_edt as e
    b = anh > .5; k = anh.shape[0]//O_SDF; d = (e(b)-e(~b))/anh.shape[0]; d = d.reshape(O_SDF, k, O_SDF, k).mean((1, 3)); return np.clip(np.round((.5+d/(2*tam))*255), 0, 255).astype('u1')
SDF_TAM = .1      # mép tới lòng ô 0,1 bề ngang ô


_nho = {}
def ve_hinh():
    if 'hinh' in _nho: return _nho['hinh']
    from PIL import Image, ImageDraw
    N = O_SDF*4; ra = []; q = lambda P: [((x*.5+.5)*N, (.5-y*.5)*N) for x, y in P]; t = np.linspace(0, 2*math.pi, 97)
    def ve(f): a = Image.new('L', (N, N)); f(ImageDraw.Draw(a)); ra.append(_sdf(np.asarray(a, float)/255, SDF_TAM))
    da = lambda *P: (lambda g: [g.polygon(q(p), 255) for p in P])
    tron = lambda x, y, r, r2=None: [(x+r*math.cos(a), y+(r2 or r)*math.sin(a)) for a in t]
    def sao(n, r1, r2, x=0, y=0, g0=math.pi/2): return [(x+(r1 if i % 2 == 0 else r2)*math.cos(g0+i*math.pi/n), y+(r1 if i % 2 == 0 else r2)*math.sin(g0+i*math.pi/n)) for i in range(2*n)]
    hinh = {
        'tim': da([(.044*16*math.sin(a)**3, .046*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))+.06) for a in t]), 'sao': da(sao(5, .78, .42, 0, -.04)),
        'than': da([(-.21, .74), (.21, .74), (.12, -.2), (-.12, -.2)], tron(0, .74, .21, .08), tron(0, -.2, .12, .08), tron(0, -.56, .18)),
        'hoi': lambda g: (g.arc([*q([(-.42, .76)])[0], *q([(.42, -.08)])[0]], 170, 450, 255, round(N*.13)), da([(-.10, .08), (.10, .12), (.10, -.24), (-.10, -.24)], tron(0, -.56, .16))(g)),
        'mo_hoi': da([(0, .74), *[(.44*math.cos(a), -.26+.44*math.sin(a)) for a in np.linspace(.45, -math.pi-.45, 60)]]), 'den': da(tron(0, .2, .5), [(-.27, -.2), (.27, -.2), (.22, -.42), (-.22, -.42)], [(-.22, -.5), (.22, -.5), (.15, -.72), (-.15, -.72)]),
        'not_nhac': da(tron(-.32, -.46, .26, .2), tron(.42, -.34, .26, .2), [(-.18, -.46), (-.06, -.46), (-.06, .5), (-.18, .5)], [(.56, -.34), (.68, -.34), (.68, .68), (.56, .68)], [(-.18, .32), (.68, .46), (.68, .74), (-.18, .6)]),
        'gian': lambda g: [da([(a*.16, b*.66), (a*.34, b*.66), (a*.34, b*.34), (a*.66, b*.34), (a*.66, b*.16), (a*.16, b*.16)])(g) for a in (-1, 1) for b in (-1, 1)],
        'ngu': da([(-.46, .56), (.46, .56), (.46, .32), (-.1, -.32), (.46, -.32), (.46, -.56), (-.46, -.56), (-.46, -.32), (.1, .32), (-.46, .32)]),
        'la': da([(.36*math.sin(math.pi*k)*(1-.35*k)*a, -.7+1.4*k) for a, ks in ((1, np.linspace(0, 1, 30)), (-1, np.linspace(1, 0, 30))) for k in ks]), 'canh_hoa': da([(.44*math.sin(math.pi*k**.7)*a, -.6+1.15*k-(.16 if k > .97 else 0)) for a, ks in ((1, np.linspace(0, 1, 30)), (-1, np.linspace(1, 0, 30))) for k in ks]),
        'tuyet': da(*[[(x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)) for x, y in P] for a in np.arange(6)*math.pi/3 for P in ([(-.06, 0), (.06, 0), (.06, .72), (-.06, .72)], [(0, .36), (.26, .58), (.20, .66), (0, .5), (-.20, .66), (-.26, .58)])]),
        'giay': da([(-.42, .66), (.42, .66), (.42, -.66), (-.42, -.66)]), 'bong': da(tron(0, 0, .7)), 'giot': da([(0, .7), *[(.34*math.cos(a), -.3+.34*math.sin(a)) for a in np.linspace(.4, -math.pi-.4, 50)]]), 'lap_lanh': da(sao(4, .8, .17))}
    for k in HINH_TEN: ve(hinh[k])
    _nho['hinh'] = np.stack(ra); return _nho['hinh']


# Chữ Nhật, Trung, Hàn, Nga, Hy Lạp: phông của app không có, mượn phông đậm có sẵn trên máy. Chữ cần ghép nét theo từ (Thái, Ả Rập, Hindi) thì không vẽ từng chữ được.
PHONG_MAY = dict(
    nhat=('YuGothB.ttc', 'meiryob.ttc', 'msgothic.ttc', 'ヒラギノ角ゴシック W8.ttc', 'ヒラギノ角ゴシック W6.ttc', 'NotoSansCJK-Bold.ttc', 'wqy-zenhei.ttc', 'msyhbd.ttc'),
    hoa=('msyhbd.ttc', 'msyh.ttc', 'simhei.ttf', 'PingFang.ttc', 'STHeiti Medium.ttc', 'NotoSansCJK-Bold.ttc', 'wqy-zenhei.ttc', 'YuGothB.ttc', 'malgunbd.ttf'),
    han=('malgunbd.ttf', 'malgun.ttf', 'AppleSDGothicNeo.ttc', 'NotoSansCJK-Bold.ttc', 'NanumGothicBold.ttf', 'wqy-zenhei.ttc'),
    nga=('segoeuib.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf', 'NotoSans-Bold.ttf'))
def _phong_may(c):
    n = ord(c); loai = 'nga' if 0x370 <= n < 0x530 and c.isalpha() else 'nhat' if 0x3000 <= n < 0x3100 or 0xFF01 <= n <= 0xFF9F else 'han' if 0xAC00 <= n <= 0xD7A3 else 'hoa' if 0x3400 <= n < 0xA000 else None
    if loai is None or c in '\u3099\u309a': return None
    k = 'may', c
    if k not in _nho:
        from PIL import ImageFont
        _nho[k] = None
        for ten in PHONG_MAY[loai]:
            if ('f', ten) not in _nho:
                try: _nho['f', ten] = ImageFont.truetype(ten, round(O_SDF*4/EM))
                except OSError: _nho['f', ten] = None
            f = _nho['f', ten]
            if f and (c.isspace() or bytes(f.getmask(c)) != bytes(f.getmask('\U0010ffff'))): _nho[k] = f; break      # phông không có chữ này thì ra ô vuông trống
    return _nho[k]


def _phong(c):
    n = ord(c); viet = n in (0x102, 0x103, 0x110, 0x111, 0x128, 0x129, 0x168, 0x169, 0x1A0, 0x1A1, 0x1AF, 0x1B0) or 0x1EA0 <= n <= 0x1EF9
    ten = 'vietnamese' if viet else 'latin' if n < 0x100 or 0x2000 <= n < 0x2070 or n in (0x20AC, 0x2122) else 'latin-ext' if n < 0x250 else None
    if ten is None: return _phong_may(c)
    if ten not in _nho:
        from PIL import ImageFont
        _nho[ten] = ImageFont.truetype(PHONG.format(ten), round(O_SDF*4/EM))
    return _nho[ten]
EM = 1.75      # một ô chứa 1,75 thân chữ, đủ chỗ cho dấu mũ chồng dấu sắc và phần đuôi chữ


# Phim xem ở nhiều nước: tiếng động bằng chữ trên hình luôn theo kiểu truyện tranh quốc tế. Khóa bỏ dấu, gộp chữ lặp: KÉÉÉT, KÉTTT đều là "ket".
TIENG_QT = {k: v for v, ds in {'BOOM': 'bum bung uynh doang am dung', 'BANG': 'doan pang', 'CRASH': 'ram choang xoang', 'THUD': 'bich uych huych', 'POW': 'bop binh', 'SMACK': 'chat bep', 'SCREECH': 'ket kit', 'VROOM': 'brum rum ru', 'WHOOSH': 'vut viu vu veo', 'SPLASH': 'tum um', 'HONK': 'bim bip tin', 'RING': 'reng', 'KNOCK': 'coc', 'POOF': 'phut phup', 'HAHA': 'hihi hehe hahaha hoho', 'WOW': 'oa', 'ROAR': 'gru gram', 'SNAP': 'tach rac', 'CLICK': 'cach', 'PHEW': 'phu'}.items() for k in ds.split()}
KHONG_DOI = {'am', 'dung', 'bang', 'ring', 'um', 'tin', 'tach', 'phu', 'chat', 'ru', 'vu', 'oa', 'cach', 'rum', 'tum', 'kit', 'ram'}      # bỏ dấu thì trùng chữ thường gặp ("phù", "phú", "vũ"): chỉ đổi khi gõ đúng dấu của tiếng động
DUNG_DAU = {'ầm', 'đùng', 'ùm', 'tin', 'tách', 'phù', 'chát', 'rú', 'vù', 'oà', 'òa', 'oa', 'cạch', 'rùm', 'tùm', 'kít', 'rầm'}
def tieng_quoc_te(loi):
    """Cả dòng chữ chỉ là tiếng động kiểu Việt (BÙM!, KÉÉT!, RẦM RẦM!) thì đổi sang kiểu quốc tế (BOOM!, SCREECH!, CRASH!). Có chữ nào khác thì giữ nguyên, vì đó là lời người dùng muốn ghi."""
    import re
    ra = []
    for w in re.findall(r'\w+|\W+', unicodedata.normalize('NFC', loi)):
        if not w[0].isalpha(): ra.append(w); continue
        nho = w.lower(); kho = re.sub(r'(.)\1+', r'\1', ''.join(c for c in unicodedata.normalize('NFD', nho.replace('đ', 'd')) if not unicodedata.combining(c)))
        co_dau = {unicodedata.normalize('NFC', re.sub(r'(.)\1+', r'\1', unicodedata.normalize('NFC', nho)))}
        t = TIENG_QT.get(nho if nho in TIENG_QT else kho)
        if nho.upper() in TIENG_QT.values(): ra.append(w); continue      # đã là kiểu quốc tế
        if t is None or kho in KHONG_DOI and not co_dau & DUNG_DAU: return loi
        ra.append(t)
    return ''.join(ra)


def xep_chu(loi, kho):
    """Trả về [(ô, tâm x theo thân chữ), ...] và bề rộng. kho giữ các chữ đã vẽ."""
    from PIL import Image, ImageDraw
    N = O_SDF*4; em = N/EM; x, ra = 0., []; anh = kho.setdefault('anh', [])
    for c in loi:
        f = _phong(c)
        if f is None: continue
        w = f.getlength(c)/em
        if c.isspace(): x += .26; ra.append((None, x)); continue
        if c not in kho: a = Image.new('L', (N, N)); ImageDraw.Draw(a).text((N/2-w*em/2, N*.75), c, 255, f, anchor='ls'); kho[c] = len(HINH_TEN)+len(anh); anh.append(_sdf(np.asarray(a, float)/255, SDF_TAM))
        ra.append((kho[c], x+w/2)); x += w+.045      # thưa ra một chút cho viền dày
    return ra, max(x-.045, .1)


def ve_cum_khoi():
    """Bốn cụm khói tròn trịa kiểu hoạt hình: r, g = pháp tuyến, b = độ dày, a = độ đặc."""
    if 'khoi' in _nho: return _nho['khoi']
    N = O_KHOI; y, x = np.mgrid[0:N, 0:N]/(N-1)*2-1; ra = []
    for i in range(4):
        rg = _hat('cum', i); m = 7; g = np.arange(m)/m*6.283+rg.random()*6; r = rg.uniform(.26, .40, m); cx, cy = np.r_[0, np.cos(g)*(.86-r)*rg.uniform(.85, 1, m)], np.r_[0, np.sin(g)*(.86-r)*rg.uniform(.85, 1, m)]; r = np.r_[.56, r]
        H = np.full((N, N), -1.); nx, ny, D = np.zeros((N, N)), np.zeros((N, N)), np.full((N, N), 9.)
        for a, b, c in zip(cx, cy, r):
            e = np.hypot(x-a, y+b); h = np.sqrt(np.maximum(c*c-e*e, 0))+.25*c; tr = (e < c) & (h > H); H[tr] = h[tr]; nx[tr] = ((x-a)/c)[tr]; ny[tr] = (-(y+b)/c)[tr]; D = np.minimum(D, e-c)
        from scipy.ndimage import gaussian_filter as gf
        nx, ny = gf(nx, 1.6), gf(ny, 1.6); A = np.clip(-D/.10, 0, 1); A = A*A*(3-2*A)
        ra.append(np.clip(np.stack([nx*.5+.5, ny*.5+.5, np.clip(H, 0, 1), A], -1)*255+.5, 0, 255).astype('u1'))
    _nho['khoi'] = np.stack(ra); return _nho['khoi']


# ───────────────────────── ghi cho máy vẽ nhanh ─────────────────────────
def xuat(p, g):
    """g: bộ ghi của canh.bin (xuat_nhanh.Tep). Trả về khoá hieu_ung của canh.json, None khi tắt hẳn."""
    if p._k <= 0 and not (p._viec_hu or p._chu or p._mau or p._mo or p._tt_troi): return None
    h = p.lam_hu(); by = lambda a: g.ghi(np.ascontiguousarray(a).reshape(-1), 'u1'); ghi_mt = lambda M: g.ghi(np.swapaxes(M, -1, -2))
    return dict(muc=h['muc'], hat=dict(off=g.ghi(h['hat']), n=len(h['hat'])), nhom=g.ghi(h['nhom']), man=g.ghi(h['man']), so_man=SO_MAN, neo=g.ghi(h['neo']), xe=[dict(ma_tran=ghi_mt(x['M']), quay=g.ghi(x['quay']), hop=x['hop'], banh=x['banh']) for x in h['xe']],
        chu=dict(off=g.ghi(h['chu']), n=len(h['chu']), dau=g.ghi(h['chu_dau'])), kieu=h['kieu'], sdf=dict(off=by(h['sdf']), co=O_SDF, n=len(h['sdf']), tam=SDF_TAM, em=EM), khoi=dict(off=by(h['khoi']), co=O_KHOI, n=len(h['khoi'])))


# ───────────────────────── đường Blender: chỉ dán chữ, lóe sáng, màu, viền tối lên khung đã vẽ ─────────────────────────
def bao_blender(p):
    if p._k > 0 or p._viec_hu: print('GHI CHÚ: vẽ bằng Blender thì có chuyển động, chữ, lóe sáng, chỉnh màu; không có khói bụi, lửa, biểu tượng, vệt bánh, quầng sáng, vạch tốc độ (chỉ máy vẽ nhanh có).', flush=True)
def _vien(H, W, manh):
    k = 'vien', H, W, round(manh, 3)
    if k not in _nho:
        for q in [q for q in _nho if q[0] == 'vien']: del _nho[q]
        r = np.hypot((np.arange(W)+.5)/W-.5, ((np.arange(H)+.5)/H-.5)[:, None])*2; _nho[k] = (1-manh*muot((r-.75)/.75)).astype('f4')[..., None]
    return _nho[k]
def dan_khung(p, f, vao, ra):
    """Đọc ảnh vao, thêm phần 2D của khung f (từ 0), ghi ra ra."""
    from PIL import Image
    from scipy.ndimage import map_coordinates
    h = p.lam_hu(); I = np.asarray(Image.open(vao).convert('RGB'), 'f4')/255; H, W, _ = I.shape; m = h['man'][min(f, len(h['man'])-1)]; y, x = np.arange(H, dtype='f4')[:, None], np.arange(W, dtype='f4')[None]; so = lambda v: np.asarray(v, 'f4')
    l = (I @ so([.3, .59, .11]))[..., None]; I = np.clip((l+(I-l)*m[0]-so(.5))*m[1]+so(.5), 0, 1)*m[2:5]; I *= _vien(H, W, float(m[5]))
    if m[11] > 0: I += (m[8:11]-I)*m[11]
    U = min(H, W*.5625); a0, n = (int(v) for v in h['chu_dau'][min(f, len(h['man'])-1)]); ds = h['chu'][a0:a0+n]
    def tron(o_, mau, a): o_ += (so(mau)-o_)*so(a)[..., None]
    for luot in (0, 1):      # lượt 0: khối nổi và viền của mọi chữ; lượt 1: mặt chữ
        for ax, ay, ox, oy, sx, sy, r_, al, o, b, *_ in ds:
            k = h['kieu'][int(b)]; cx, cy = W/2+ax*W/2+ox*U, H/2-ay*H/2-oy*U; R = max(sx, sy)*U*EM*.75; x0, x1, y0, y1 = max(0, int(cx-R)), min(W, int(cx+R)+1), max(0, int(cy-R)), min(H, int(cy+R)+1)
            if x1 <= x0 or y1 <= y0: continue
            A = I[y0:y1, x0:x1]; dx, dy = x[:, x0:x1]-cx, y[y0:y1]-cy; c, s = math.cos(r_), math.sin(r_); u, v = (dx*c-dy*s)/(sx*U*EM), (dx*s+dy*c)/(sy*U*EM); S = h['sdf'][int(o)].astype('f4')/255; px = 1/(min(sx, sy)*U*EM)
            lay = lambda le=0.: (map_coordinates(S, [(v-le+.75)*O_SDF-.5, (u+.5)*O_SDF-.5], order=1, mode='constant')-.5)*2*SDF_TAM
            phu = lambda d_, v_: np.clip((d_+v_)/px+.5, 0, 1)*al
            if luot == 0:
                d_ = lay(); 
                for q in range(1, 5): d_ = np.maximum(d_, lay(k[15]/EM*q/4)) if k[15] else d_
                tron(A, k[12:15], phu(d_, k[11]*1.15/EM)); tron(A, k[8:11], phu(lay(), k[11]*1.15/EM))
            else: g_ = np.clip(-v*EM/.72, 0, 1)[..., None]; e = np.array(k[4:7])+(np.array(k[0:3])-np.array(k[4:7]))*g_; tron(A, e, phu(lay(), .012))
    Image.fromarray(np.clip(I*255+.5, 0, 255).astype('u1')).save(ra+'.tam', 'PNG', compress_level=1); os.replace(ra+'.tam', ra)
