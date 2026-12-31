"""Bộ công cụ làm phim: ghép bối cảnh + nhân vật, cho chạy, cười, nói, đặt máy quay, render.

    p = Phim('rung', giay=5)                     # 'rung' | 'pho'
    ho = p.them('ho', s=40, lan=1.8, toc_do=14)  # thú trên xe bánh lớn của nó
    bu = p.them('bac_buyt', s=55, lan=-1.8)      # xe biết nói
    p.them(('soi', 'cuu_hoa'), s=70)             # sói ngồi trên xe cứu hỏa
    ho.cam_xuc(1, 'cuoi'); ho.noi(1.5, 'Đường này là của ta!')
    ho.chop(3); ho.dat(2, nhin_x=-.6)
    p.may_theo(ho, lech=(3.5, -7, 1.8), tieu_cu=32)
    p.chuyen(3, 'tron')                          # chỗ cắt máy ở giây 3 đổi bằng hiệu ứng, xem chuyen_canh.py
    p.xuat('canh_01')
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import inspect, json, re, unicodedata, subprocess, shutil, zlib, chung, kho_dem, chuyen_canh

THU_TEN = ('ho', 'soi', 'te', 'sau')
CAM_XUC = {   # may, cuoi, nham_mat
    'thuong': (-.15, .3, 0), 'cuoi': (.2, 1, .12), 'nham_hiem': (-1, .8, .08), 'gian': (-1, -.7, .0),
    'buon': (.55, -1, .3), 'ngac_nhien': (1, .1, 0), 'so': (.9, -.7, 0), 'ngu': (.2, .1, .85)}
# khẩu hình theo nguyên âm: (há hàm, tròn môi)
NGUYEN_AM = dict(a=(.75, 0), e=(.45, 0), i=(.22, 0), y=(.22, 0), o=(.50, .75), u=(.25, 1.))


KHUNG_GIAY = 24
THU_MUC_CANH = None      # ve.py đặt: thư mục chứa canh.py, để tìm file tiếng theo đường dẫn tương đối
CHAY = ('quang_duong', 'lai', 'nhun', 'nghieng', 'chui')   # nút do máy tự tính khi xe chạy


def render(tep, *a, **k):
    """Blender coi { } trong đường dẫn là biến, nên nhân đôi để thư mục nào cũng ghi được."""
    chung.render(str(tep).replace('{', '{{').replace('}', '}}'), *a, **k)


def canh_bao(loi): print('CẢNH BÁO:', loi, file=sys.stderr, flush=True)
def muot01(k): k = min(1., max(0., k)); return k*k*(3-2*k)


def _so(x, ten):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return float(x)


def _moc(ds):
    """Sắp theo thời gian; hai mốc cùng giây thì mốc ghi sau thắng."""
    d = {}
    for t, v in ds: d[t] = v
    return sorted(d.items())


def _mon_rieng():
    """Nhân vật, bối cảnh người dùng tự tạo: app chép công thức vào tu_tao.json cạnh canh.py."""
    for g in (os.getcwd(), THU_MUC_CANH):
        f = g and os.path.join(g, 'tu_tao.json')
        if f and os.path.isfile(f):
            with open(f, encoding='utf-8') as t: return json.load(t)
    return {}


def _tim_tep(tep):
    for g in (os.getcwd(), THU_MUC_CANH, GOC):
        if g and os.path.isfile(os.path.join(g, tep)): return os.path.abspath(os.path.join(g, tep))
    raise ValueError(f'không tìm thấy file tiếng {tep}')


def tim_ffmpeg():
    f = os.environ.get('PHIM_FFMPEG')          # file ffmpeg, hoặc thư mục chứa nó
    if f and os.path.isdir(f): f = shutil.which('ffmpeg', path=f)
    f = os.path.abspath(f) if f and os.path.isfile(f) else shutil.which('ffmpeg')
    if not f:
        try: import imageio_ffmpeg; f = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception: raise RuntimeError('không tìm thấy ffmpeg, hãy bấm Cài đặt trong app')
    return f


def _an():
    """Trên Windows không bật cửa sổ đen khi gọi ffmpeg."""
    return {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}


class Duong_nut:
    """Giá trị một nút theo thời gian. Ghi theo thứ tự nào cũng được, mốc chồng nhau không giật."""
    def __init__(s, dau): s.dau, s.viec, s.k = dau, [], None

    def them(s, t, v, trong): s.viec.append((t, v, trong)); s.k = None

    def _dung(s):
        s.k = [(-1., s.dau)]
        for t, v, trong in sorted(s.viec, key=lambda x: x[0]):
            if trong is None:           # mốc: đúng giây t đạt v, đi dần từ mốc trước
                tc, vc = s.k[-1]
                if tc >= t: vc = s._tai(t); s.k = [q for q in s.k if q[0] < t]
                elif tc < 0: s.k.append((max(-.5, t-.3) if t > 0 else -.5, vc))
                s.k.append((t, v))
            else:                       # chuyển: giữ giá trị cũ tới t, đạt v lúc t+trong
                g = s._tai(t); s.k = [q for q in s.k if q[0] < t]+[(t, g), (t+max(trong, .001), v)]

    def _tai(s, t):
        tr = s.k[0]
        for q in s.k:
            if q[0] > t: return tr[1]+(q[1]-tr[1])*muot01((t-tr[0])/(q[0]-tr[0]))
            tr = q
        return tr[1]

    def tai(s, t):
        if s.k is None: s._dung()
        return s._tai(t)


class NhanVat:
    """Thú trên xe, hoặc xe biết nói. _xe=True ở mọi hàm nét mặt: mặt của xe thay vì mặt thú ngồi trên."""
    def __init__(s, phim, xe, thu, s0, lan, toc_do):
        s.p, s.xe, s.thu, s.s0, s.lan, s.toc_do = phim, xe, thu, s0, lan, toc_do
        s.mat = thu or xe; s.xe_cam = False      # xe_cam: xe bánh lớn của thú, không có mặt
        s.moc_toc = [(0., toc_do)]; s.moc_lan = [(0., lan)]
        s.nut = {}; s.nhay = {}; s.loi = {}; s._bao = False      # theo root: nút, nháy mắt, lời nói

    def _k(s, o, tt, t, v):
        o[tt] = float(v); o.keyframe_insert(f'["{tt}"]', frame=1+t*KHUNG_GIAY)

    def _mat(s, _xe):
        o = s.xe if _xe else s.mat
        if o is s.xe and s.thu and s.xe_cam: raise ValueError('xe của thú không có mặt, bỏ _xe=True')
        return o

    def _nut(s, o, k):
        q = (o.name, k)
        if q not in s.nut: s.nut[q] = (o, k, Duong_nut(float(o[k]) if k not in CHAY else 0.))
        return s.nut[q][2]

    def dat(s, t, _xe=False, trong=None, **tt):
        """Đặt nút bất kỳ, vd dat(1, ham=.5, nhin_x=-1). Đúng giây t đạt giá trị đó, giữa hai mốc đi dần.
        trong=.4: giữ nguyên tới giây t rồi chuyển trong 0,4 giây. nhun, nghieng, chui, lai: cộng thêm vào chuyển động xe."""
        t = _so(t, 'thời điểm')
        for k, v in tt.items():
            o = s.xe if (_xe and k in s.xe) or k not in s.mat or k in CHAY else s.mat
            if k == 'quang_duong' or k not in o or not isinstance(o[k], (int, float)): raise ValueError(f"nhân vật này không có nút '{k}'")
            s._nut(o, k).them(t, _so(v, k), trong)

    def toc(s, t, v):
        """Đúng giây t đạt v m/giây, tăng giảm đều từ mốc trước."""
        s.moc_toc.append((_so(t, 'thời điểm'), _so(v, 'tốc độ')))

    def doi_lan(s, t, lan, trong=None):
        """Đúng giây t ở làn lan (đi dần từ mốc trước); có trong: bắt đầu ở giây t, xong sau trong giây."""
        t, lan = _so(t, 'thời điểm'), s.p._lan(lan)
        if trong: s.moc_lan += [(t, s._lan(t)), (t+trong, lan)]
        else: s.moc_lan.append((t, lan))

    def cam_xuc(s, t, ten, trong=.3, _xe=False):
        if ten not in CAM_XUC: raise ValueError(f"không có cảm xúc '{ten}', chọn một trong: {', '.join(CAM_XUC)}")
        o = s._mat(_xe); t = _so(t, 'thời điểm')
        for k, v in zip(('may', 'cuoi', 'nham_mat'), CAM_XUC[ten]): s._nut(o, k).them(t, v, trong)

    def chop(s, t, _xe=False):
        """Chớp mắt một cái, chồng lên cảm xúc đang có."""
        o = s._mat(_xe); s._nut(o, 'nham_mat'); s.nhay.setdefault(o.name, []).append(_so(t, 'thời điểm'))

    def _them_loi(s, o, t, den, ham, tron):
        s._nut(o, 'ham'); s._nut(o, 'tron')
        s.loi.setdefault(o.name, []).append((t, den, *(tuple(np.array(_moc(q)).T) for q in (ham, tron))))

    def noi(s, t, loi, toc=4.6, luc=1., _xe=False):
        """Khớp miệng theo từng tiếng của lời thoại tiếng Việt. Trả về thời điểm nói xong."""
        o = s._mat(_xe); t = t0 = _so(t, 'thời điểm'); H, T = [(t, 0.)], [(t, 0.)]
        for tu in str(loi).split():
            goc = ''.join(c for c in unicodedata.normalize('NFD', tu.lower()) if not unicodedata.combining(c))
            if any(c.isalnum() for c in goc):
                na = [c for c in goc if c in NGUYEN_AM] or ['i']; d = 1/toc
                mo = goc.strip('.,!?…:;"”')[-1:] in tuple('mpb')
                for i, c in enumerate(na[:2]):
                    h, tr = NGUYEN_AM[c]; x = t+d*(.38+.3*i); H.append((x, h*luc)); T.append((x, tr))
                t += d; H.append((t, 0 if mo else .10*luc))
            if tu[-1] in ',.!?…:;': H.append((t+.05, 0)); T.append((t+.05, 0)); t += .28
        H.append((t+.1, 0)); T.append((t+.1, 0)); s._them_loi(o, t0, t+.1, H, T)
        return t

    def noi_theo_tieng(s, t, tep_wav, luc=1., _xe=False):
        """Khớp hàm theo âm lượng file tiếng (WAV, MP3...) và đưa tiếng vào phim. Trả về thời điểm hết tiếng."""
        o = s._mat(_xe); t = _so(t, 'thời điểm'); tep = _tim_tep(tep_wav)
        r = subprocess.run([tim_ffmpeg(), '-v', 'error', '-i', tep, '-vn', '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True, stdin=subprocess.DEVNULL, **_an())
        x = np.frombuffer(r.stdout[:len(r.stdout)//2*2], '<i2').astype(float); n = 24000//KHUNG_GIAY
        if r.returncode or len(x) < n: raise ValueError(f'không đọc được file tiếng {tep_wav}')
        e = np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)); dai = len(x)/24000
        e = np.convolve(np.pad(e, 1), [.25, .5, .25], 'valid'); e = np.clip(e/max(np.percentile(e, 95), 200), 0, 1)**.7
        s._them_loi(o, t, t+dai+.05, [(t+i/KHUNG_GIAY, v*.8*luc) for i, v in enumerate(e)]+[(t+dai+.05, 0)], [(t, 0.), (t+dai+.05, 0.)])
        s.p.tieng.append((max(0., t), tep))
        return t+dai

    def _gia_tri(s, o, k, d, t):
        v = d.tai(t)
        if k == 'nham_mat':
            for a in s.nhay.get(o.name, ()):
                x = t-a
                if 0 <= x <= .21: v = max(v, v+(1-v)*(x/.08 if x < .08 else (.21-x)/.13))
        if k in ('ham', 'tron'):       # đang nói thì miệng theo lời; hai câu chồng nhau thì câu bắt đầu sau thắng
            q = [l for l in s.loi.get(o.name, ()) if l[0] <= t < l[1]]
            if q: q = max(q, key=lambda l: l[0]); v = float(np.interp(t, *q[2 if k == 'ham' else 3]))
        if k not in CHAY:
            u = o.id_properties_ui(k).as_dict(); v = min(u.get('max', 1), max(u.get('min', -1), v))
        return v

    def _s(s, t):
        """Quãng đường tại giây t: tích phân đúng của tốc độ nội suy tuyến tính; gần hết đường thì hãm êm."""
        q = 0.; m = _moc(s.moc_toc)+[(1e9, None)]
        for (a, va), (b, vb) in zip(m, m[1:]):
            if b <= 0: continue
            vb = va if vb is None else vb; g = (vb-va)/(b-a); c, e = max(a, 0), min(b, t)
            if e <= c: break
            q += (e-c)*(va+g*((c+e)/2-a))
        for dau, het in ((1, s.p.dai-4-s.s0), (-1, s.s0)):
            E = min(25., max(het/2, .01)); du = q*dau-(het-E)      # E: quãng hãm
            if q*dau > 0 and du > 0:
                q = dau*(het-E*math.exp(-du/E))
                if not s._bao: s._bao = True; canh_bao(f'{s.ten} đi hết đường ở khoảng giây {t:.1f}, xe tự dừng lại (đường dài {s.p.dai:.0f} m)')
        return q

    def _lan(s, t):
        m = _moc(s.moc_lan); tr = m[0]
        for q in m:
            if q[0] > t: return tr[1]+(q[1]-tr[1])*muot01((t-tr[0])/(q[0]-tr[0])) if q[0] > tr[0] else q[1]
            tr = q
        return tr[1]

    def _vi_tri(s, t):
        q = s._s(t); d = s._lan(t)
        P, h = s.p.duong(s.s0+q); P1, _ = s.p.duong(s.s0+q+1.5); P0, _ = s.p.duong(s.s0+q-1.5)
        ngang = Vector((math.cos(h), math.sin(h), 0))
        return P+ngang*d, h, -math.atan2(P1.z-P0.z, 3.), q

    @property
    def cao(s):
        """Bề cao từ mặt đường tới đỉnh, đo từ lưới thật; cùng lúc đo khuôn mặt nhô ra trước bao xa."""
        if not hasattr(s, '_cao'):
            bpy.context.view_layer.update(); goc = s.xe.matrix_world.inverted()
            hop = lambda ds: [goc @ o.matrix_world @ Vector(c) for o in ds if o.type == 'MESH' and len(o.data.vertices) for c in o.bound_box]
            s._cao = max((v.z for v in hop(s.xe.children_recursive)), default=2.); s._truoc = -.75*min((v.y for v in hop([s.mat, *s.mat.children_recursive])), default=-1.5)
        return s._cao

    def diem_mat(s, t):
        """Giữa khuôn mặt (mắt và miệng) ở giây t, đủ đúng để ngắm máy."""
        q = [P for P, _ in s.khuon_mat(t)]; return Vector([(min(c)+max(c))/2 for c in zip(*q)])

    def khuon_mat(s, t):
        """Các chỗ phải thấy của khuôn mặt ở giây t: [(điểm, bán kính)], hai mắt trước rồi tới các điểm rải trên miệng."""
        if not hasattr(s, '_mat_goc'):
            bpy.context.view_layer.update(); goc = s.xe.matrix_world.inverted(); mat, mieng = [], []
            for o in [s.mat, *s.mat.children_recursive]:
                if o.type != 'MESH' or not len(o.data.vertices): continue
                k = o.name.split('.')[0]; hop = [goc @ o.matrix_world @ Vector(c) for c in o.bound_box]; giua = sum(hop, Vector())/8
                if re.search(r'((?<!_dom)_mat|_NHANCAU)_[TP]$', k): mat.append((giua, max((c-giua).length for c in hop)/3**.5))
                elif re.search(r'_(MIENG|rang_tren|rang_duoi)$', k): ds = o.data.vertices; G = goc @ o.matrix_world; mieng += [(G @ ds[i].co, 0.) for i in range(0, len(ds), len(ds)//40+1)]
            if len(mat) < 2: c = s.cao; mat = [(Vector((0, -s._truoc, c*(.66 if s.thu else .42))), c*.2)]      # mặt lạ: ước lượng theo cỡ người
            s._mat_goc = mat+mieng
        P, h, _, _ = s._vi_tri(t); c, n = math.cos(h), math.sin(h)
        return [(P+Vector((v.x*c-v.y*n, v.x*n+v.y*c, v.z)), r) for v, r in s._mat_goc]

    def _chay(s, giay):
        x = s.xe; hat = zlib.crc32(x.name.encode()) % 97    # không dùng hash(): mỗi lần chạy một khác
        truoc = None; them = {k: d for o, k, d in s.nut.values() if o == x and k in CHAY}
        T = lambda k, t: them[k].tai(t) if k in them else 0.
        for f in range(-1, round(giay*24)+2):
            t = f/24; P, h, doc, q = s._vi_tri(t); P2, h2, _, q2 = s._vi_tri(t+.15)
            if truoc is not None: h += 2*math.pi*round((truoc-h)/(2*math.pi))
            truoc = h; dh = math.remainder(h2-h, 2*math.pi); v = (q2-q)/.15
            di = Vector((P2.x-P.x, P2.y-P.y)); lech = 0
            if di.length > .05: lech = max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h, 2*math.pi)))
            x.location, x.rotation_euler = P, (doc, 0, h+lech)
            x.keyframe_insert('location', frame=f+1); x.keyframe_insert('rotation_euler', frame=f+1)
            s._k(x, 'quang_duong', t, q)
            s._k(x, 'lai', t, max(-.5, min(.5, dh/max(q2-q, .3)*3.2+lech*.6))+T('lai', t))
            r = min(v/14, 1.3)
            s._k(x, 'nhun', t, r*(.022*math.sin(q*1.9+hat)+.014*math.sin(q*4.3+hat*2))+.006*math.sin(t*50+hat)+T('nhun', t))
            s._k(x, 'nghieng', t, r*(.018*math.sin(q*1.3+hat))+max(-.12, min(.12, dh/.15*v*.012))+T('nghieng', t))
            v3 = (s._s(t+.3)-q2)/.15
            s._k(x, 'chui', t, r*.012*math.sin(q*1.7+hat*3)+max(-.09, min(.09, -(v3-v)*.05))+T('chui', t))
            for o, k, d in s.nut.values():
                if k not in CHAY: s._k(o, k, t, s._gia_tri(o, k, d, t))


class Phim:
    def __init__(s, boi_canh, giay=4):
        s.giay = _so(giay, 'giay')
        if not .1 <= s.giay <= 300: raise ValueError('giay phải từ 0.1 đến 300')
        canh_moi(); s._xong = False; s.nv = []; s.may = []; s.tieng = []; s.cu = []; s.ct = []; s.ke = None; s._dau_duoi = 0
        c = bo_suu_tap('BOI_CANH'); s.rieng = _mon_rieng(); bc = s.rieng.get(boi_canh) if isinstance(boi_canh, str) else None
        if bc and bc.get('nhom') == 'boi_canh': b = None
        elif boi_canh == 'phong': import phong as b      # nền trơn để chụp ảnh nhân vật
        elif boi_canh == 'rung': import duong_rung as b
        elif boi_canh == 'pho': import thanh_pho as b
        elif hasattr(boi_canh, 'dung'): b = boi_canh
        else: raise ValueError("bối cảnh phải là 'rung' hoặc 'pho'")
        if b is None:
            import tu_tao_bc; g = tu_tao_bc.dung(bc, c)
        else: g = kho_dem.boi_canh(b, c)
        s.loai = bc['loai'] if b is None else boi_canh if boi_canh in ('rung', 'pho') else 'rung'
        s.duong, s.dai = g['duong'], float(g.get('dai', 220)); s.cot = bo_suu_tap('NHAN_VAT')

    def _lan(s, lan):
        lan = _so(lan, 'lan')
        if abs(lan) > 3: canh_bao(f'làn {lan:g} ra ngoài mặt đường, đưa về {math.copysign(3, lan):g}')
        return max(-3., min(3., lan))

    @property
    def so_khung(s): return max(1, round(s.giay*KHUNG_GIAY))

    def them(self, ten, s=40, lan=0., toc_do=12., mat_do=1.):
        """ten: 'ho' (thú trên xe của nó) | 'bac_buyt' (xe sống) | ('soi', 'cuu_hoa') (thú ngồi trên xe sống)."""
        import thu, xe_song
        s, lan, toc_do = _so(s, 's'), self._lan(lan), _so(toc_do, 'toc_do')
        if not 0 <= s <= self.dai-5: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {self.dai-5:.0f}')
        cuoi, xe = ten if isinstance(ten, tuple) else (None, ten); t = None
        rg = {k: m for k, m in self.rieng.items() if m.get('nhom') == 'nhan_vat'}; r_xe, r_cuoi = rg.get(xe), rg.get(cuoi)
        la_thu = lambda k: k in THU_TEN or (k in rg and rg[k]['loai'] == 'thu')
        if (xe not in xe_song.XE and not (r_xe and r_xe['loai'] == 'xe') and (cuoi or not la_thu(xe))) or (cuoi and not la_thu(cuoi)):
            raise ValueError(f"không có nhân vật {ten!r}; thú: {', '.join(THU_TEN)}; xe biết nói: {', '.join(xe_song.XE)}" + (f"; tự tạo: {', '.join(rg)}" if rg else ''))
        if rg: import tu_tao_nv
        if la_thu(xe): x, t = tu_tao_nv.xe_thu(r_xe, self.cot, mat_do) if r_xe else kho_dem.xe_thu(xe, self.cot, mat_do)
        else:
            x = tu_tao_nv.xe(r_xe, self.cot) if r_xe else kho_dem.xe(xe, self.cot)
            if cuoi: t = tu_tao_nv.thu(r_cuoi, self.cot, mat_do) if r_cuoi else kho_dem.thu(cuoi, self.cot, mat_do); thu.gan_ngoi(t, x, next(o for o in x.children_recursive if '_GHE' in o.name))
        n = NhanVat(self, x, t, s, lan, toc_do); n.ten = ' trên '.join(ten) if cuoi else ten; n.xe_cam = la_thu(xe); self.nv.append(n); return n

    def _may(s, ten, tieu_cu):
        o = may_quay((0, 0, 0), (0, 1, 0), tieu_cu, ten); s.may.append(o); return o

    def may_theo(s, nv, lech=(3.5, -7, 1.8), nhin=(0, -.3, 1.9), tieu_cu=32, tu=0., den=None, lech2=None, rung=.012):
        """Máy chạy cùng nhân vật. lech tính theo xe (-Y là phía trước); lech2 = lệch lúc kết thúc để máy trượt dần."""
        o = s._may('May_theo', tieu_cu); het = den or s.giay
        def dat(t, het=het):
            k = muot01((t-tu)/max(het-tu, .01))
            L = Vector(lech).lerp(Vector(lech2 or lech), k); P, h, _, _ = nv._vi_tri(t)
            R = lambda v: Vector((v.x*math.cos(h)-v.y*math.sin(h), v.x*math.sin(h)+v.y*math.cos(h), v.z))
            o.location = P+R(L)+Vector((math.sin(t*23), math.sin(t*19+1), math.sin(t*27+2)))*rung
            nhin_vao(o, P+R(Vector(nhin)))
        return s._quay(o, tu, den, dat, nv, bool(lech2))

    def may_dung(s, vi_tri, nhin, tieu_cu=35, tu=0., den=None):
        """Máy đặt cố định. nhin: toạ độ, hoặc nhân vật thì máy lia theo."""
        o = s._may('May_dung', tieu_cu); nv = nhin if isinstance(nhin, NhanVat) else None
        def dat(t, het=None): o.location = vi_tri; nhin_vao(o, nv._vi_tri(t)[0]+Vector((0, 0, 1.6)) if nv else nhin)
        return s._quay(o, tu, den, dat, nv, False)

    def _quay(s, o, tu, den, dat, nv, truot):
        for f in range(max(0, round(tu*24))-1, s.so_khung+2): dat(f/24); s._khoa(o, f)      # giữ máy chạy tới hết phim, không đứng hình nếu hở đoạn
        s._cat(o, tu); s.cu.append(dict(o=o, tu=tu, den=den, dat=dat, nv=nv, truot=truot, khung=max(0, round(tu*24)))); return o

    def chuyen(s, t, kieu, trong=None, mau=None, huong=None, tam=None):
        """Đổi chỗ cắt máy ở giây t thành hiệu ứng: 'hoa', 'quet', 'den', 'trang', 'tron', 'lia', 'sao', 'soc', 'son'.
        t = 0 là mở phim, t = giay là kết phim. tam: nhân vật ở tâm lỗ tròn hoặc sao."""
        t = _so(t, 'thời điểm')
        if not 0 <= t <= s.giay: raise ValueError(f'chuyển cảnh ở giây {t:g} nằm ngoài phim dài {s.giay:g} giây')
        if tam is not None and not isinstance(tam, NhanVat): raise ValueError('tam phải là một nhân vật')
        s.ct.append((t, chuyen_canh.Chuyen(kieu, trong, mau, huong, tam)))

    def ven_duong(s, q, ngang, cao):
        """Toạ độ cạnh đường tại quãng q, lệch ngang mét, cao mét: dùng cho may_dung."""
        if not 0 <= q <= s.dai: raise ValueError(f'ven_duong: quãng {q:g} nằm ngoài đường, chọn từ 0 đến {s.dai:.0f}')
        P, h = s.duong(q); return P+Vector((math.cos(h)*ngang, math.sin(h)*ngang, cao))

    def _khoa(s, o, f):
        o.rotation_mode = 'QUATERNION'; q = o.rotation_euler.to_quaternion()
        if f and o.rotation_quaternion.dot(q) < 0: q.negate()
        o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+1); o.keyframe_insert('rotation_quaternion', frame=f+1); o.rotation_mode = 'QUATERNION'

    def _cat(s, o, t):
        ds = bpy.context.scene.timeline_markers; f = 1+max(0, round(t*24))
        for m in [m for m in ds if m.frame == f]: ds.remove(m)      # hai máy cùng giây: máy đặt sau thắng
        m = ds.new(o.name, frame=f); m.camera = o

    # ── kế hoạch hình: chỉ dùng khi phim có hiệu ứng chuyển cảnh hoặc nhiều đoạn ──
    def cu_hien(s):
        """Các cú máy thật sự lên hình, theo thứ tự; hai cú cùng khung thì cú đặt sau thắng."""
        d = {c['khung']: c for c in s.cu if c['khung'] < s.so_khung}
        return [d[k] for k in sorted(d)]

    def may_luc(s, f, cu=None):
        ds = s.cu_hien()
        return ds[cu]['o'] if cu is not None else next((c['o'] for c in reversed(ds) if c['khung'] < f), ds[0]['o'])

    @property
    def hinh_goc(s):
        """[(khung Blender, thứ tự cú máy hoặc None)]: các hình phải vẽ. Bình thường là 1..so_khung."""
        return [(f+1, None) for f in range(s.so_khung)]+(s._them if s.ke else [])

    def lap_ke(s, i=0, vao=None, ra=None, K_truoc=0, mau_sau=None, duoi=0):
        """Lập kế hoạch từng khung cho đoạn i. Gọi trước hoan_tat. Trả về ghi chú cho người viết cảnh."""
        ds, K = s.cu_hien(), s.so_khung
        if not ds: raise ValueError(f"đoạn này chỉ dài {s.giay:g} giây mà không cú máy nào bắt đầu trong khoảng đó: tu, den tính theo giờ của đoạn, cú đầu phải có tu=0")
        cat = [c['khung'] for c in ds]; cat[0] = 0; d = {}
        for t, ct in s.ct:
            f = round(t*KHUNG_GIAY); gan = min([0, *cat[1:], K], key=lambda c: abs(c-f))
            if abs(gan-f) > 8: raise ValueError(f"p.chuyen({t:g}, ...): không có chỗ cắt máy nào ở giây {t:g}. Đặt đúng 'tu' của một cú máy ({', '.join(f'{c/KHUNG_GIAY:g}' for c in cat[1:]) or 'chưa có cú thứ hai'}), 0 hoặc {s.giay:g}")
            if gan == 0 and i: raise ValueError("đoạn sau mở bằng hiệu ứng thì ghi vao='...' trong Doan, không gọi p.chuyen(0, ...)")
            if gan == K and ra is not None: raise ValueError("chuyển sang đoạn sau thì ghi vao='...' trong Doan của đoạn sau, không gọi p.chuyen ở cuối đoạn này")
            d[gan] = ct
        s._dau_duoi = duoi
        for a, b in zip(ds, [*ds[1:], None]):      # cú trượt không ghi den thì trượt êm tới đúng chỗ cắt, không bị cắt giữa đà
            if a['truot'] and a['den'] is None and b: a['het'] = b['tu']
        s.ke, them, ghi = chuyen_canh.lap_ke_hoach(K, cat, d, s.loai, lambda fs, c, ct, phu: s.tam_nua(ds[c], fs, ct.tam, phu), i, vao, ra, K_truoc, duoi, mau_sau)
        s._them = [(f+1, c) for f, c in them]; le = max([0, *(round(ct.trong*KHUNG_GIAY) for ct in d.values() if ct.k)])
        for c in ds:      # máy phải sống trước và sau lượt của nó, đủ cho hai hình hòa vào nhau
            o = c['o']; o.animation_data_clear()
            for f in range(max(-1, c['khung']-1-le), K+2+duoi): c['dat'](f/24, **({'het': c['het']} if 'het' in c else {})); s._khoa(o, f)
        return ghi

    def chieu(s, cu, t, P):
        """Điểm P hiện ở đâu trong hình của cú máy ở giây t: (x, y) từ 0 tới 1, y lên trên, và độ sâu."""
        o = cu['o']; cu['dat'](t, **({'het': cu['het']} if 'het' in cu else {})); q = o.rotation_euler.to_matrix(); v = q.transposed() @ (Vector(P)-o.location); z = -v.z
        if z < .05: return -9., -9., z
        k = o.data.lens/36; return .5+v.x/z*k, .5+v.y/z*k*chuyen_canh.TI_LE, z

    def tam_nua(s, cu, khung, nv=None, phu=True):
        """Tâm lỗ tròn hoặc sao cho nửa hiệu ứng gồm các khung này của một cú: [(x, y, bán kính vừa cả mặt, bán kính vừa hai mắt)], bán kính
        tính theo bề cao hình. Nhân vật chỉ chọn một lần, ở lúc lỗ nhỏ (phu: khung cuối, mở ra: khung đầu); ra khỏi hình thì giữ tâm gần nhất."""
        import cat_may
        def do(n, f):
            q = [(*s.chieu(cu, f/KHUNG_GIAY, P), r) for P, r in n.khuon_mat(f/KHUNG_GIAY)]; k = cu['o'].data.lens/36*chuyen_canh.TI_LE
            if min(z for *_, z, _ in q) < .3: return None
            q = [((x-.5)*chuyen_canh.TI_LE, y-.5, r*k/z) for x, y, z, r in q]
            cx, cy = ((min(p[i]-p[2] for p in q)+max(p[i]+p[2] for p in q))/2 for i in (0, 1))
            if abs(cx) > .55*chuyen_canh.TI_LE or abs(cy) > .55: return None
            cx, cy = min(.48*chuyen_canh.TI_LE, max(-.48*chuyen_canh.TI_LE, cx)), min(.46, max(-.46, cy))
            xa = [math.hypot(x-cx, y-cy)+r for x, y, r in q]; return cx/chuyen_canh.TI_LE+.5, cy+.5, max(xa)*1.1, max([e for e, p in zip(xa, q) if p[2]])*1.06
        ds, chon = None, [nv] if nv else []
        for f in reversed(khung) if phu else khung:      # thường xong ngay ở khung đầu tiên được hỏi
            chinh = cat_may._chinh(cu, {n: d for n, d in cat_may._nhin(s, cu, f/KHUNG_GIAY).items() if d['trong']})
            if chinh and chinh not in chon: chon.append(chinh)
            if chon and any(ds := [do(chon[0], g) for g in khung]): break
            chon = chon[1:]      # người này không hiện ra lúc nào trong nửa này
        if not ds or not any(ds): return [(.5, .5, .22, .15)]*len(khung)
        for i in [*range(1, len(ds)), *range(len(ds)-2, -1, -1)]:      # chỗ khuyết lấy theo khung liền trước, đầu dãy thì lấy khung liền sau
            if ds[i] is None: ds[i] = ds[i-1] if i and ds[i-1] else ds[i+1] if i+1 < len(ds) else None
        return ds

    def hoan_tat(s):
        """Ghi mọi chuyển động thành keyframe. Gọi sau khi đã đặt xong diễn xuất."""
        if s._xong: return
        s._xong = True
        if not s.may: s.may_theo(s.nv[0]) if s.nv else s.may_dung(s.ven_duong(10, 2, 2), s.ven_duong(40, 0, 1))
        for n in s.nv: n._chay(s.giay+s._dau_duoi/KHUNG_GIAY)
        sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, s.so_khung
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
        sc.camera = s.may[0]

    def anh(s, tep, t=0., rong=1280, cao=720, mau=48):
        s.hoan_tat(); bpy.context.scene.frame_set(min(s.so_khung, 1+max(0, round(t*24)))); render(tep, rong, cao, mau)

    def xuat(s, ten, rong=1280, cao=720, mau=32, thu_muc=None, luu_blend=False):
        """Render ra thu_muc/ten.mp4"""
        if s.ct and s.ke is None: s.lap_ke()
        s.hoan_tat(); d = os.path.join(thu_muc or os.path.join(GOC, 'phim'), ten); os.makedirs(d, exist_ok=True)
        if luu_blend: luu(d+'.blend')
        for f in os.listdir(d):
            if f.startswith('f_') and f.endswith('.png') and not nguyen_ven(os.path.join(d, f)): os.remove(os.path.join(d, f))
        if s.ke: tieng = chuyen_canh.Xuong([s.so_khung], [0], lambda i: s, d, rong, cao, mau).xuat(nguyen_ven); ghep(d, d+'_tam.mp4', tieng, s.so_khung/KHUNG_GIAY); os.replace(d+'_tam.mp4', d+'.mp4'); return d+'.mp4'
        bpy.context.scene.render.use_overwrite = False     # chạy lại thì render tiếp chỗ dở
        render(os.path.join(d, 'f_'), rong, cao, mau, 1, s.so_khung)
        thieu = [i for i in range(1, s.so_khung+1) if not os.path.isfile(os.path.join(d, f'f_{i:04d}.png'))]
        if thieu: raise RuntimeError(f'render dừng giữa chừng, còn thiếu {len(thieu)} hình, hãy render lại để làm tiếp')
        ghep(d, d+'_tam.mp4', s.tieng, s.so_khung/KHUNG_GIAY); os.replace(d+'_tam.mp4', d+'.mp4'); return d+'.mp4'


class Doan:
    """Một đoạn của phim nhiều đoạn: bối cảnh riêng, giờ riêng (mỗi đoạn bắt đầu từ giây 0).
        def tao(): return [Doan('rung', 4, trong_rung), Doan('pho', 5, ra_pho, vao='son')]
    ham(p) nhận Phim đã mở sẵn và đặt nhân vật, máy quay vào đó. vao: hiệu ứng khi bước vào đoạn, như kieu của p.chuyen."""
    def __init__(s, boi_canh, giay, ham, vao=None, trong=None, mau=None, huong=None):
        s.boi_canh, s.giay, s.ham = boi_canh, _so(giay, 'giay'), ham
        if not callable(ham): raise ValueError("Doan(boi_canh, giay, ham): ham phải là tên một hàm nhận p, ví dụ Doan('rung', 4, trong_rung)")
        if s.giay < .5: raise ValueError('mỗi đoạn phải dài ít nhất 0.5 giây')
        try: inspect.signature(ham).bind(None)
        except TypeError: raise ValueError(f"hàm {getattr(ham, '__name__', 'của đoạn')} phải nhận đúng một tham số: def {getattr(ham, '__name__', 'ten_doan')}(p):") from None
        if boi_canh not in ('rung', 'pho', 'phong') and not hasattr(boi_canh, 'dung') and not (isinstance(boi_canh, str) and _mon_rieng().get(boi_canh, {}).get('nhom') == 'boi_canh'): raise ValueError(f"bối cảnh của đoạn phải là 'rung' hoặc 'pho', đang là {boi_canh!r}")
        s.vao = chuyen_canh.Chuyen(vao, trong, mau, huong)

    @property
    def so_khung(s): return max(1, round(s.giay*KHUNG_GIAY))

    @property
    def loai(s): return _mon_rieng().get(s.boi_canh, {}).get('loai') or (s.boi_canh if s.boi_canh in ('rung', 'pho') else 'rung')


def nguyen_ven(f):
    """PNG ghi dở (tắt máy giữa chừng) thì thiếu khối IEND ở cuối."""
    with open(f, 'rb') as t: d = t.read()
    return d[:8] == b'\x89PNG\r\n\x1a\n' and d[-12:] == b'\0\0\0\0IEND\xaeB`\x82'


def ghep(thu_muc, mp4, tieng=(), giay=None):
    """Ghép f_0001.png... thành mp4 24 hình/giây; tieng = [(giây bắt đầu, file), ...]"""
    # chạy ngay trong thư mục hình: đường dẫn có dấu % sẽ làm ffmpeg hiểu nhầm mẫu f_%04d
    c = [os.path.abspath(tim_ffmpeg()), '-y', '-nostdin', '-loglevel', 'error', '-framerate', '24', '-i', 'f_%04d.png']
    for _, w in tieng: c += ['-i', os.path.abspath(w)]
    if tieng:
        loc = ''.join(f'[{i+1}:a]adelay={int(t*1000)}:all=1[a{i}];' for i, (t, _) in enumerate(tieng))
        c += ['-filter_complex', loc+''.join(f'[a{i}]' for i in range(len(tieng)))+f'amix=inputs={len(tieng)}:normalize=0[a]', '-map', '0:v', '-map', '[a]']
    # ghi màu theo BT.709 và ghi nhãn, giống app/ve_nhanh.mjs: không nhãn thì mỗi trình phát đoán một kiểu
    c += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    c += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']+(['-t', str(giay)] if giay else [])+[os.path.abspath(mp4)]
    r = subprocess.run(c, cwd=thu_muc, capture_output=True, stdin=subprocess.DEVNULL, **_an())
    if r.returncode: raise RuntimeError('ghép phim thất bại: '+r.stderr.decode('utf8', 'replace').strip()[-300:])
