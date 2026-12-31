"""Hiệu ứng chuyển cảnh và phim nhiều đoạn. Python tính sẵn mọi con số của từng khung (kế hoạch), hai máy vẽ chỉ việc tô:
app/web3d/ve.js tô bằng card, ghep_hinh() ở đây tô bằng numpy cho đường Blender. Sửa một bên phải sửa bên kia
(app/test/chuyen_canh.test.mjs so hai bên từng điểm ảnh).

Mỗi khung phim ra là [đoạn, khung] hoặc [đoạn, khung, hiệu ứng]; "khung" đếm từ 0 trong danh sách hình của đoạn: so_khung hình
thường, rồi các hình thêm (cùng giây nhưng máy khác, hoặc phần chạy lố để hòa sang đoạn sau).
Hiệu ứng: {k, v:[số], mau:[ba màu], a:[đoạn, khung]}; a là hình cũ, chỉ có ở kiểu cần hai hình cùng lúc.
    pha   v = [phần màu 0..1]                               phủ màu lên hình
    hoa   v = [phần hình mới 0..1]
    quet  v = [mép 0..1, dx, dy, bề rộng dải màu]            hình mới lấn hình cũ theo hướng (dx, dy)
    nhoe  v = [lệch, dài vệt, dx, dy]                        hình trượt và nhòe theo hướng, đơn vị bề ngang hoặc bề cao hình
    hinh  v = [cx, cy, R0, R1, R2, sao?, góc xoay]           lỗ tròn hoặc sao; ngoài lỗ là ba lớp màu
    dai   v = [dx, dy, e0, e1, e2, đang phủ?, vệt sơn?]      ba lớp màu quét qua hình
Toạ độ: x sang phải, y lên trên, đơn vị là bề cao hình.
"""
import json, math, os
import numpy as np

FPS, TI_LE = 24, 16 / 9
# tên: (dài mặc định, cần hai hình cùng lúc)
KIEU = {'hoa': (.6, True), 'quet': (.6, True), 'den': (.8, False), 'trang': (.6, False), 'tron': (1., False),
        'lia': (.5, False), 'sao': (.9, False), 'soc': (.8, False), 'son': (.9, False)}
TEN_KHAC = {'mo': 'hoa', 'hoa_mo': 'hoa', 'mo_den': 'den', 'mo_trang': 'trang', 'vong_tron': 'tron'}
HUONG = {'trai': (-1., 0.), 'phai': (1., 0.), 'len': (0., 1.), 'xuong': (0., -1.)}
BANG_MAU = {'rung': ('#ffd43b', '#8fd14f', '#1f8f55'), 'pho': ('#ffd43b', '#ff9250', '#e84a6f')}      # viền sáng, lớp giữa, lớp phủ kín
NEN_TRON = {'rung': '#123c2f', 'pho': '#1d2456'}
SON = (.10, .02, .15, .06, .12, .0, .08, .17)      # độ dài từng ngón của vệt sơn
SO_NGON, NHO_NGON = 6., .06
SAO_TRONG = .52


def mau_so(s):
    if not (isinstance(s, str) and len(s) == 7 and s[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in s[1:])): raise ValueError(f"màu phải viết như '#ffcc00', đang là {s!r}")
    return [round(int(s[i:i+2], 16)/255, 4) for i in (1, 3, 5)]


def kieu_dung(kieu):
    k = TEN_KHAC.get(kieu, kieu) if isinstance(kieu, str) else kieu
    if k in (None, 'cat'): return None
    if k not in KIEU: raise ValueError(f"không có kiểu chuyển cảnh {kieu!r}, chọn một trong: cat, {', '.join(KIEU)}")
    return k


class Chuyen:
    """Một lần chuyển cảnh, đã kiểm tra tham số."""
    def __init__(s, kieu, trong=None, mau=None, huong=None, tam=None):
        s.k = kieu_dung(kieu); s.hai_hinh = False
        if s.k is None: s.trong = 0; return
        s.trong = KIEU[s.k][0] if trong is None else trong; s.tu_ghi = trong is not None; s.hai_hinh = KIEU[s.k][1]; s.tam = tam
        if isinstance(s.trong, bool) or not isinstance(s.trong, (int, float)) or not .2 <= s.trong <= 2: raise ValueError(f'trong phải từ 0.2 đến 2 giây, đang là {trong!r}')
        huong = huong or 'trai'
        if huong not in HUONG: raise ValueError(f"huong phải là một trong: {', '.join(HUONG)}")
        s.huong = HUONG[huong]
        if s.k in ('soc', 'son'): dx, dy = s.huong; g = .38 if s.k == 'soc' else .14; n = math.hypot(1, g); s.huong = ((dx-dy*g)/n, (dy+dx*g)/n)      # nghiêng cho có đà
        ds = [mau] if isinstance(mau, str) else list(mau or ()); s.mau = [mau_so(m) for m in ds[:3]]

    def bang_mau(s, loai):
        if s.k in ('den', 'trang'): c = (s.mau or [[float(s.k == 'trang')]*3])[0]; return [c]*3
        if s.k == 'quet': return [(s.mau or [[1., 1., 1.]])[0]]*3      # dải màu chỉ có một màu
        if s.mau: chinh = s.mau[-1]; nhat = lambda k: [round(v+(1-v)*k, 4) for v in chinh]; return {1: [nhat(.75), nhat(.4), chinh], 2: [s.mau[0], nhat(.4), chinh], 3: s.mau}[len(s.mau)]
        m = [mau_so(x) for x in BANG_MAU.get(loai, BANG_MAU['rung'])]
        return [m[0], *[mau_so(NEN_TRON.get(loai, NEN_TRON['rung']))]*2] if s.k == 'tron' else m


# ───────────────────────── chuyển động: 0 → 1, có gia tốc ─────────────────────────
def _kep(x): return min(1., max(0., x))
def _muot(x): x = _kep(x); return x*x*(3-2*x)
def _lon(dx, dy): return abs(dx)*TI_LE/2+abs(dy)/2      # nửa bề dài hình chiếu lên hướng quét


def _nua(ct, u, phu, mau, tam):
    """Hiệu ứng một hình. phu: đang che hình cũ (u 0→1), không thì đang mở hình mới (u 0→1)."""
    k = ct.k
    if k in ('den', 'trang'): return dict(k='pha', v=[_muot(u if phu else 1-u)], mau=mau)
    if k == 'lia':
        g = lambda x: 1.15*max(0., x)**2.6; dai = ct.n; x = u if phu else 1-u
        lech = g(x); vet = min(.42, abs(g(x+.45/dai)-g(x-.45/dai)))
        return dict(k='nhoe', v=[lech if phu else -lech, vet, *ct.huong], mau=mau)
    if k in ('tron', 'sao'):
        cx, cy, mat, *q = tam; mat2 = q[0] if q else mat*.6; xa = max(math.hypot((x-cx)*TI_LE, y-cy) for x in (0, 1) for y in (0, 1)); sao = k == 'sao'; R = xa/(SAO_TRONG*.93 if sao else 1)*1.03
        giu = max(.17, mat) if not sao else max(.36, mat*1.25, mat2/SAO_TRONG); x = u if phu else 1-u      # x: 0 thấy hết, 1 kín
        if ct.n >= 9:      # đủ dài thì lỗ dừng lại quanh mặt nhân vật một nhịp rồi mới khép hẳn
            giu = min(giu, .85*R); r = R+(giu-R)*(1-(1-_kep(x/.62))**2.4) if x < .72 else giu*(1-((x-.72)/.28)**1.6)
        else: r = R*(1-x**.75)
        r = max(0., r) if x < 1 else 0.; day = (.022, .022) if not sao else (.10+.10*r, .20+.22*r)
        if x >= 1: day = (0., 0.)
        xoay = 0. if not sao else (.9*x if phu else -.9*x)
        return dict(k='hinh', v=[cx, cy, r, r+day[0], r+day[1], float(sao), xoay], mau=mau)
    dau = -(max(SON)+NHO_NGON) if k == 'son' else -.03; tre = .15
    e = [dau+(1.03-dau)*_kep(((u-tre*i)/(1-2*tre)))**1.7 if phu else dau+(1.03-dau)*(1-(1-_kep((u-tre*(2-i))/(1-2*tre)))**1.7) for i in range(3)]
    return dict(k='dai', v=[*ct.huong, *e, float(phu), float(k == 'son')], mau=mau)


def _doi(ct, u, mau, a):
    if ct.k == 'hoa': return dict(k='hoa', v=[_muot(u)], mau=mau, a=a)
    x = _kep(u); e = 4*x**3 if x < .5 else 1-(2-2*x)**3/2
    return dict(k='quet', v=[-.05+1.1*e, *ct.huong, .035], mau=mau, a=a)


def nua_khung(ct, toi_da=10**9):
    """Số khung mỗi bên chỗ cắt."""
    return max(0, min(max(2, round(ct.trong*FPS/2)), toi_da)) if ct.k else 0


def so_duoi(vao, giay):
    """Đoạn trước phải chạy lố bao nhiêu khung để hòa vào đoạn này."""
    return 2*nua_khung(vao, round(giay*FPS)//3) if vao and vao.k and vao.hai_hinh else 0


def lap_ke_hoach(K, cat, ds, loai, tam, i=0, vao=None, ra=None, K_truoc=0, duoi=0, mau_sau=None):
    """Kế hoạch của một đoạn. cat: khung bắt đầu từng cú (cat[0] = 0); ds: {khung cắt: Chuyen}, khung 0 là mở phim, K là kết phim;
    vao: hiệu ứng từ đoạn trước sang (Chuyen); ra: hiệu ứng sang đoạn sau, mau_sau: bối cảnh đoạn sau; tam(các khung của một nửa, cú, ct, phủ?) -> mỗi khung một (x, y, bán kính vừa khuôn mặt, bán kính vừa hai mắt).
    Trả về (danh sách K khung, hình thêm [(khung, cú)], ghi chú)."""
    ds = {c: ct for c, ct in ds.items() if ct.k}
    vao, ra = (x if x and x.k else None for x in (vao, ra))
    if vao and not i: ds = {0: vao, **ds}; vao = None      # đoạn đầu không có hình trước: coi như mở phim
    ke, them, ghi = [[i, f] for f in range(K)], [(K+j, len(cat)-1) for j in range(duoi)], []
    cu = lambda f: max(j for j, c in enumerate(cat) if c <= f)
    moc = sorted({*cat, K})
    dat = lambda f, h: ke[f].append(h) if len(ke[f]) == 2 else None
    def phu(ct, c, n, loai):      # n khung cuối trước c
        ct.n = n; m = ct.bang_mau(loai); fs = range(c-n, c)
        for j, (f, q) in enumerate(zip(fs, tam(fs, cu(c-1), ct, True))): dat(f, _nua(ct, (j+1)/n, True, m, q))
    def mo(ct, c, n, loai):
        ct.n = n; m = ct.bang_mau(loai); fs = range(c, c+n)
        for j, (f, q) in enumerate(zip(fs, tam(fs, cu(c), ct, False))): dat(f, _nua(ct, j/n, False, m, q))
    dau = 2*nua_khung(vao, K//3) if vao and vao.hai_hinh else 0      # khung đầu đoạn đã dành cho hòa, quét từ đoạn trước
    def cho(c, truoc):      # khoảng trống tới mốc kế bên; mốc đó cũng có chuyển thì chia đôi
        q = [m for m in moc if (m < c if truoc else m > c)]
        if not q: return 0
        k = q[-1] if truoc else q[0]; co = k in ds or (k == 0 and vao and not vao.hai_hinh) or (k == K and ra and not ra.hai_hinh); n = abs(c-k)//(2 if co else 1)
        return max(0, min(n, c-dau)) if truoc else n if c >= dau else 0
    def bao(ct, n, can, ten, ben=2):
        if n < 2: ghi.append(f'chuyển cảnh {ct.k} {ten} bị bỏ vì không còn chỗ: cú máy bên cạnh quá ngắn hoặc hiệu ứng vào đoạn quá dài')
        elif n < can*(.98 if ct.tu_ghi else .6): ghi.append(f'chuyển cảnh {ct.k} {ten} bị rút còn {n/FPS*ben:.2f} giây vì cú máy bên cạnh quá ngắn')
    if vao:
        n = nua_khung(vao, K//3)
        if vao.hai_hinh:
            m = vao.bang_mau(loai)
            if len(cat) > 1 and 2*n > cat[1]: ghi.append(f'chuyển cảnh {vao.k} vào đoạn dài {2*n/FPS:.2f} giây, lấn qua cú máy đầu chỉ {cat[1]/FPS:.2f} giây: kéo dài cú đầu hoặc giảm trong')
            for j in range(2*n): dat(j, _doi(vao, (j+1)/(2*n+1), m, [i-1, K_truoc+j]))
        else: can = nua_khung(vao); n = min(can, cho(0, False)); bao(vao, n, can, 'ở đầu đoạn'); n > 1 and mo(vao, 0, n, loai)
    if ra and not ra.hai_hinh: can = nua_khung(ra); n = min(can, cho(K, True)); bao(ra, n, can, 'ở cuối đoạn'); n > 1 and phu(ra, K, n, mau_sau or loai)
    for c, ct in sorted(ds.items()):
        if c in (0, K):      # mở phim, kết phim: chỉ có một nửa; hòa và quét thì không có hình bên kia nên thành mờ đen
            if ct.hai_hinh: q = Chuyen('den', ct.trong); q.tam, q.tu_ghi = ct.tam, ct.tu_ghi; ct = q
            can = max(2, round(ct.trong*FPS)); n = min(can, cho(c, c == K)); bao(ct, n, can, 'ở đầu phim' if c == 0 else 'ở cuối phim', 1)
            n > 1 and (mo if c == 0 else phu)(ct, c, n, loai); continue
        can = nua_khung(ct); n = min(can, cho(c, True), cho(c, False)); bao(ct, n, can, f'ở giây {c/FPS:.1f}')
        if n < 2: continue
        if not ct.hai_hinh: phu(ct, c, n, loai); mo(ct, c, n, loai); continue
        m = ct.bang_mau(loai); j2 = cu(c)
        for j in range(2*n):      # hai máy cùng quay một giây: hình thường là của máy đang có lượt, hình thêm là của máy kia
            f = c-n+j; k = K+len(them); u = (j+1)/(2*n+1)
            if f < c: them.append((f, j2)); ke[f] = [i, k, _doi(ct, u, m, [i, f])]
            else: them.append((f, j2-1)); ke[f] = [i, f, _doi(ct, u, m, [i, k])]
    for x in ke:
        if len(x) == 3: x[2]['v'] = [round(float(v), 5) for v in x[2]['v']]
    return ke, them, ghi


# ───────────────────────── tô bằng numpy, giống FS_HIEU trong ve.js ─────────────────────────
def _buoc(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def _lop(e, W, H):
    """Trọng số của hình và ba lớp màu tại từng điểm ảnh, trung bình bốn mẫu."""
    asp = W/H; tong = [0., 0., 0., 0.]; v = e['v']
    for ox, oy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):
        X = ((np.arange(W)+ox)/W-.5)[None]*asp; Y = (.5-(np.arange(H)+oy)/H)[:, None]; r = .5/H
        if e['k'] == 'hinh':
            cx, cy, *R = v[:5]; x, y = X-(cx-.5)*asp, Y-(cy-.5); D = np.hypot(x, y)
            if v[5] > .5:
                g = np.arctan2(x, y)+v[6]; t = 2*math.pi/5; g = np.abs((g/t+.5) % 1-.5)*t      # gấp về một nửa cánh sao
                qx, qy = SAO_TRONG*math.sin(t/2), SAO_TRONG*math.cos(t/2); nx, ny = 1-qy, qx; D = D*(np.sin(g)*nx+np.cos(g)*ny)/ny
            t = [_buoc(-r, r, D-k) if k > 0 else np.ones_like(D) for k in R]      # phần nằm ngoài từng lớp
            w = [1-t[0], t[0]*(1-t[1]), t[1]*(1-t[2]), t[2]]
        else:
            dx, dy = v[:2]; L = 2*(abs(dx)*asp/2+abs(dy)/2); s = (X*dx+Y*dy)/L+.5; q = -X*dy+Y*dx; r /= L; t = []
            for i, k in enumerate(v[2:5]):
                n = 0.
                if v[6] > .5: o = q*SO_NGON+i*.37+20; c = np.floor(o); n = np.array(SON)[(c.astype(int)+i*3) % 8]+NHO_NGON*np.sqrt(np.maximum(0, 1-(2*(o-c)-1)**2))
                t.append(_buoc(-r, r, k+n-s))      # phần mép i đã đi qua
            if v[5] > .5: w = [(1-t[0])*(1-t[1])*(1-t[2]), t[0]*(1-t[1])*(1-t[2]), t[1]*(1-t[2]), t[2]]
            else: a, b, c = (1-x for x in t); w = [(1-a)*(1-b)*(1-c), a*(1-b)*(1-c), b*(1-c), c]
        tong = [a+b/4 for a, b in zip(tong, w)]
    return tong


def ghep_hinh(moi, e, cu=None):
    """moi, cu: ảnh uint8 (cao, rộng, 3), hàng đầu ở trên. Trả về ảnh uint8 cùng cỡ."""
    M = moi[..., :3].astype(np.float32)/255; H, W = M.shape[:2]; k, v = e['k'], e['v']; mau = [np.array(c, np.float32) for c in e['mau']]
    if k == 'pha': ra = M+(mau[0]-M)*v[0]
    elif k == 'hoa': A = cu[..., :3].astype(np.float32)/255; ra = A+(M-A)*v[0]
    elif k == 'quet':
        A = cu[..., :3].astype(np.float32)/255; e0, dx, dy, day = v; asp = W/H; L = abs(dx)*asp+abs(dy); r = .75/H/L
        s = ((((np.arange(W)+.5)/W-.5)[None]*asp*dx+(.5-(np.arange(H)+.5)/H)[:, None]*dy)/L+.5)[..., None]
        a, b = _buoc(-r, r, e0-s), _buoc(-r, r, e0+day-s); bong = 1-.35*np.clip(1-(s-e0-day)/.07, 0, 1); A = A*bong      # dải màu đổ bóng lên hình cũ
        ra = M*a+(mau[0]*b+A*(1-b))*(1-a)
    elif k == 'nhoe':
        lech, vet, dx, dy = v; N = 96; ra = np.zeros_like(M); guong = lambda i, n: np.where((q := np.mod(i, 2*n)) < n, q, 2*n-1-q)
        for j in range(N):
            d = lech+((j+.5)/N-.5)*vet; x = guong(np.floor(np.arange(W)+.5-d*dx*W).astype(int), W); y = guong(np.floor(np.arange(H)+.5+d*dy*H).astype(int), H)
            ra += M[y][:, x] if dy else M[:, x]
        ra /= N
    else: w = _lop(e, W, H); ra = M*w[0][..., None]+sum(c*x[..., None] for c, x in zip(mau, w[1:]))
    return (np.clip(ra, 0, 1)*255+.5).astype(np.uint8)


# ───────────────────────── đường Blender ─────────────────────────
def doc_anh(f):
    from PIL import Image
    with Image.open(f) as a: return np.asarray(a.convert('RGB'))


def ghi_anh(f, a):
    from PIL import Image
    Image.fromarray(a).save(f+'.tam', 'PNG', compress_level=3); os.replace(f+'.tam', f)


def khung_bia(dai):
    """Khung không bị hiệu ứng che, gần giữa phim nhất. dai: số phần tử mỗi khung trong kế hoạch. Cùng công thức với khungBia trong viec.mjs."""
    g = len(dai)//2; return min((f for f, n in enumerate(dai) if n == 2), key=lambda f: abs(f-g), default=g)


class Xuong:
    """Dựng phim có hiệu ứng hoặc nhiều đoạn bằng Blender. phim_doan(i) dựng đoạn i, trả về Phim đã hoan_tat và lập kế hoạch.
    Mỗi lúc Blender chỉ giữ một đoạn, nên đoạn nào còn thiếu hình mới phải dựng."""
    def __init__(s, so_khung, duoi, phim_doan, kho, rong, cao, mau):
        s.K, s.duoi, s.mo, s.kho, s.co, s.p, s.dang, s.bia = so_khung, duoi, phim_doan, kho, (rong, cao, mau), None, -1, None

    def doan(s, i):
        if s.dang != i: s.p = s.mo(i); s.dang = i
        return s.p

    def _tep_duoi(s, i, j): return os.path.join(s.kho, f'duoi_{i}_{j:03d}.png')

    def nguon(s, i, w):
        """Hình thứ w của đoạn i, dạng mảng."""
        if w >= s.K[i] and w-s.K[i] < s.duoi[i]:
            f = s._tep_duoi(i, w-s.K[i])
            if not os.path.isfile(f): s.ve(i, w, f)
        else: f = os.path.join(s.kho, 'tam_nguon.png'); s.ve(i, w, f)
        return doc_anh(f)

    def ve(s, i, w, ra):
        import bpy, phim
        p = s.doan(i); f, cu = p.hinh_goc[w]; sc = bpy.context.scene; tam = os.path.join(s.kho, 'tam_ve.png'); goc = []
        ds = sc.timeline_markers; nho = [(m.name, m.frame, m.camera) for m in ds]
        try:
            for m in list(ds): ds.remove(m)      # dấu mốc máy quay sẽ giành lại máy khi render, nên gỡ ra lúc chọn máy bằng tay
            sc.frame_set(f); sc.camera = p.may_luc(f, cu); phim.render(tam, *s.co)
        finally:
            for n, k, c in nho: ds.new(n, frame=k).camera = c
        if p._co_phu(): import hieu_ung; hieu_ung.dan_khung(p, f-1, tam, tam)      # chữ, màu nằm trong hình nên chuyển cảnh che lên trên
        os.replace(tam, ra)

    def khung(s, i, f, ke, ra):
        """Khung f của đoạn i, đã ghép hiệu ứng, ghi vào tệp ra."""
        x = ke[f]
        if len(x) == 2: return s.ve(x[0], x[1], ra)
        a = x[2].get('a'); cu = s.nguon(*a) if a else None      # đoạn trước đã để sẵn phần chạy lố, không phải dựng lại
        ghi_anh(ra, ghep_hinh(s.nguon(x[0], x[1]), x[2], cu))

    def xuat(s, nguyen_ven):
        """Ghi f_0001.png... Chạy lại thì làm tiếp chỗ dở. Trả về số liệu đã ghi của từng đoạn."""
        os.makedirs(s.kho, exist_ok=True); tin, ke, dau = [], [], 0
        ten = lambda n: os.path.join(s.kho, f'f_{n+1:04d}.png'); co = lambda f: os.path.isfile(f) and nguyen_ven(f)
        for i, K in enumerate(s.K):
            sau = dau+K; tep = os.path.join(s.kho, f'doan_{i}.json')
            thieu = [f for f in range(K) if not co(ten(dau+f))]
            duoi = [j for j in range(s.duoi[i]) if not co(s._tep_duoi(i, j)) and not co(ten(sau+j))]
            if thieu or duoi or not os.path.isfile(tep):
                p = s.doan(i)
                for f in thieu: s.khung(i, f, p.ke, ten(dau+f))
                for j in duoi: s.ve(i, K+j, s._tep_duoi(i, j))
                with open(tep+'.tam', 'w', encoding='utf-8') as t: json.dump(dict(getattr(p, 'tin', None) or {}, ke=[len(x) for x in p.ke]), t, ensure_ascii=False)
                os.replace(tep+'.tam', tep)
            with open(tep, encoding='utf-8') as t: d = json.load(t); tin.append(d); ke += d['ke']
            dau = sau
        s.bia = khung_bia(ke); return tin
