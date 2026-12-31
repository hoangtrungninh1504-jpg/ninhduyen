"""Bộ công cụ làm phim: ghép bối cảnh + nhân vật, cho chạy, cười, nói, đặt máy quay, render.

    p = Phim('rung', giay=5)                     # 'rung' | 'pho'
    ho = p.them('ho', s=40, lan=1.8, toc_do=14)  # thú trên xe bánh lớn của nó
    bu = p.them('bac_buyt', s=55, lan=-1.8)      # xe biết nói
    p.them(('soi', 'cuu_hoa'), s=70)             # sói ngồi trên xe cứu hỏa
    ho.cam_xuc(1, 'cuoi'); ho.noi(1.5, 'Đường này là của ta!')
    ho.chop(3); ho.dat(2, nhin_x=-.6)
    p.may_theo(ho, lech=(3.5, -7, 1.8), tieu_cu=32)
    p.xuat('canh_01')
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import json, unicodedata, subprocess, shutil, zlib, chung, kho_dem, hieu_ung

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


def _muc_hieu_ung():
    """Mức hiệu ứng chọn trong app: hieu_ung.json cạnh canh.py, {"muc": "tat" | "nhe" | "vua" | "ruc_ro"}."""
    for g in (os.getcwd(), THU_MUC_CANH):
        f = g and os.path.join(g, 'hieu_ung.json')
        if f and os.path.isfile(f):
            with open(f, encoding='utf-8') as t: return json.load(t).get('muc')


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


class NhanVat(hieu_ung.CuaNhanVat):
    """Thú trên xe, hoặc xe biết nói. _xe=True ở mọi hàm nét mặt: mặt của xe thay vì mặt thú ngồi trên."""
    def __init__(s, phim, xe, thu, s0, lan, toc_do):
        s.p, s.xe, s.thu, s.s0, s.lan, s.toc_do = phim, xe, thu, s0, lan, toc_do
        s.mat = thu or xe; s.xe_cam = False      # xe_cam: xe bánh lớn của thú, không có mặt
        s.moc_toc = [(0., toc_do)]; s.moc_lan = [(0., lan)]
        s.nut = {}; s.nhay_mat = {}; s.loi = {}; s._bao = False; s._kt = None; s._bat_dau_hd()      # theo root: nút, nháy mắt, lời nói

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
        o = s._mat(_xe); t = _so(t, 'thời điểm'); s.mat_doi.append((t, ten))
        for k, v in zip(('may', 'cuoi', 'nham_mat'), CAM_XUC[ten]): s._nut(o, k).them(t, v, trong)

    def chop(s, t, _xe=False):
        """Chớp mắt một cái, chồng lên cảm xúc đang có."""
        o = s._mat(_xe); s._nut(o, 'nham_mat'); s.nhay_mat.setdefault(o.name, []).append(_so(t, 'thời điểm'))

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
            for a in s.nhay_mat.get(o.name, ()):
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
        q = s._quang(t, q)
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
        q = s._s(t); d = s._lan(t)+s._ghe_ngang(t)
        P, h = s.p.duong(s.s0+q); P1, _ = s.p.duong(s.s0+q+1.5); P0, _ = s.p.duong(s.s0+q-1.5)
        ngang = Vector((math.cos(h), math.sin(h), 0))
        return P+ngang*d, h, -math.atan2(P1.z-P0.z, 3.), q

    def _chay(s, giay):
        x = s.xe; hat = zlib.crc32(x.name.encode()) % 97    # không dùng hash(): mỗi lần chạy một khác
        truoc = None; them = {k: d for o, k, d in s.nut.values() if o == x and k in CHAY}
        T = lambda k, t: them[k].tai(t) if k in them else 0.
        for f in range(-1, round(giay*24)+2):
            t = f/24; P, h, doc, q = s._vi_tri(t); P2, h2, _, q2 = s._vi_tri(t+.15)
            if truoc is not None: h += 2*math.pi*round((truoc-h)/(2*math.pi))
            truoc = h; dh = math.remainder(h2-h, 2*math.pi); v = (q2-q)/.15
            ng = s._ghe_ngang(t+.15)-s._ghe_ngang(t) if s.viec_hd else 0.; di = Vector((P2.x-P.x-math.cos(h)*ng, P2.y-P.y-math.sin(h)*ng)); lech = 0
            if di.length > .05: lech = max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h, 2*math.pi)))
            z = P.z; P, x.rotation_euler, co, hd, khong, lan = s._tu_the(t, P, (doc, 0, h+lech), v); x.location, x.scale = P, co
            s.vet.append(dict(P=P, h=x.rotation_euler.z, h0=h+lech, v=v, khong=khong, lan=q+lan, nhac=P.z-z, z0=z, M=np.array(x.matrix_basis)))
            for k in ('location', 'rotation_euler', *(['scale'] if s.viec_hd or s.doc else [])): x.keyframe_insert(k, frame=f+1)
            s._k(x, 'quang_duong', t, q+lan)
            s._k(x, 'lai', t, max(-.5, min(.5, dh/max(q2-q, .3)*3.2+lech*.6+hd['lai']))+T('lai', t))
            r = min(v/14, 1.3)*(1-khong)
            s._k(x, 'nhun', t, r*(.022*math.sin(q*1.9+hat)+.014*math.sin(q*4.3+hat*2))+.006*math.sin(t*50+hat)+T('nhun', t)+hd['nhun'])
            s._k(x, 'nghieng', t, r*(.018*math.sin(q*1.3+hat))+max(-.12, min(.12, dh/.15*v*.012))+T('nghieng', t)+hd['nghieng'])
            v3 = (s._s(t+.3)-q2)/.15
            s._k(x, 'chui', t, r*.012*math.sin(q*1.7+hat*3)+max(-.09, min(.09, -(v3-v)*.05))+T('chui', t)+hd['chui'])
            for o, k, d in s.nut.values():
                if k not in CHAY: s._k(o, k, t, s._gia_tri(o, k, d, t))


class Phim(hieu_ung.CuaPhim):
    def __init__(s, boi_canh, giay=4):
        s.giay = _so(giay, 'giay')
        if not .1 <= s.giay <= 300: raise ValueError('giay phải từ 0.1 đến 300')
        canh_moi(); s._xong = False; s.nv = []; s.may = []; s.tieng = []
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
        s._bat_dau_hu(boi_canh, _muc_hieu_ung()); s.duong, s.dai = g['duong'], float(g.get('dai', 220)); s.cot = bo_suu_tap('NHAN_VAT')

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
        o = s._may('May_theo', tieu_cu); s._tt_may[o.name] = dict(nv=nv, theo=True, tieu_cu=tieu_cu, tu=tu, den=den); den = den or s.giay
        def ghi():      # chờ tới hoan_tat(): lệnh đổi tốc độ, bứt tốc viết sau lệnh máy quay thì máy vẫn theo đúng xe
            for f in range(max(0, round(tu*24))-1, s.so_khung+2):      # giữ máy chạy tới hết phim, không đứng hình nếu hở đoạn
                t = f/24; k = muot01((t-tu)/max(den-tu, .01))
                L = Vector(lech).lerp(Vector(lech2 or lech), k); P, h, _, _ = nv._vi_tri(t)
                R = lambda v: Vector((v.x*math.cos(h)-v.y*math.sin(h), v.x*math.sin(h)+v.y*math.cos(h), v.z))
                o.location = P+R(L)+Vector((math.sin(t*23), math.sin(t*19+1), math.sin(t*27+2)))*rung
                nhin_vao(o, P+R(Vector(nhin))); s._khoa(o, f)
        s._ghi_may.append(ghi); s._cat(o, tu); return o

    def may_dung(s, vi_tri, nhin, tieu_cu=35, tu=0., den=None):
        """Máy đặt cố định. nhin: toạ độ, hoặc nhân vật thì máy lia theo."""
        o = s._may('May_dung', tieu_cu); s._tt_may[o.name] = dict(nv=nhin if isinstance(nhin, NhanVat) else None, nhin=None if isinstance(nhin, NhanVat) else nhin, tieu_cu=tieu_cu, tu=tu, den=den)
        def ghi():
            for f in range(max(0, round(tu*24))-1, s.so_khung+2):      # giữ máy chạy tới hết phim, không đứng hình nếu hở đoạn
                o.location = vi_tri; nhin_vao(o, nhin._vi_tri(f/24)[0]+Vector((0, 0, 1.6)) if isinstance(nhin, NhanVat) else nhin); s._khoa(o, f)
        s._ghi_may.append(ghi); s._cat(o, tu); return o

    def ven_duong(s, q, ngang, cao):
        """Toạ độ cạnh đường tại quãng q, lệch ngang mét, cao mét: dùng cho may_dung."""
        if not 0 <= q <= s.dai: raise ValueError(f'ven_duong: quãng {q:g} nằm ngoài đường, chọn từ 0 đến {s.dai:.0f}')
        P, h = s.duong(q); return P+Vector((math.cos(h)*ngang, math.sin(h)*ngang, cao))

    def _khoa(s, o, f):
        o.rotation_mode = 'QUATERNION'; q = o.rotation_euler.to_quaternion()
        if f and o.rotation_quaternion.dot(q) < 0: q.negate()
        o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+1); o.keyframe_insert('rotation_quaternion', frame=f+1); s._quay[o.name, f] = o.location.copy(), q; o.rotation_mode = 'QUATERNION'

    def _cat(s, o, t):
        ds = bpy.context.scene.timeline_markers; f = 1+max(0, round(t*24))
        for m in [m for m in ds if m.frame == f]: ds.remove(m)      # hai máy cùng giây: máy đặt sau thắng
        m = ds.new(o.name, frame=f); m.camera = o

    def hoan_tat(s):
        """Ghi mọi chuyển động thành keyframe. Gọi sau khi đã đặt xong diễn xuất."""
        if s._xong: return
        s._xong = True
        if not s.may: s.may_theo(s.nv[0]) if s.nv else s.may_dung(s.ven_duong(10, 2, 2), s.ven_duong(40, 0, 1))
        s._truoc_khi_chay()
        for g in s._ghi_may: g()
        for n in s.nv: n._chay(s.giay)
        s._sau_khi_chay()
        sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, s.so_khung
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
        sc.camera = s.may[0]

    def anh(s, tep, t=0., rong=1280, cao=720, mau=48):
        s.hoan_tat(); bpy.context.scene.frame_set(min(s.so_khung, 1+max(0, round(t*24)))); render(tep, rong, cao, mau); hieu_ung.bao_blender(s)
        if s._co_phu(): hieu_ung.dan_khung(s, min(s.so_khung-1, max(0, round(t*24))), tep, tep)

    def xuat(s, ten, rong=1280, cao=720, mau=32, thu_muc=None, luu_blend=False):
        """Render ra thu_muc/ten.mp4"""
        s.hoan_tat(); d = os.path.join(thu_muc or os.path.join(GOC, 'phim'), ten); os.makedirs(d, exist_ok=True)
        if luu_blend: luu(d+'.blend')
        for f in os.listdir(d):
            if f.startswith('f_') and f.endswith('.png') and not nguyen_ven(os.path.join(d, f)): os.remove(os.path.join(d, f))
        bpy.context.scene.render.use_overwrite = False     # chạy lại thì render tiếp chỗ dở
        render(os.path.join(d, 'f_'), rong, cao, mau, 1, s.so_khung)
        thieu = [i for i in range(1, s.so_khung+1) if not os.path.isfile(os.path.join(d, f'f_{i:04d}.png'))]
        if thieu: raise RuntimeError(f'render dừng giữa chừng, còn thiếu {len(thieu)} hình, hãy render lại để làm tiếp')
        hieu_ung.bao_blender(s); goc = d
        if s._co_phu():      # dán chữ, lóe sáng lên bản chép, giữ khung gốc để làm tiếp khi bị ngắt
            d = os.path.join(goc, 'dan'); os.makedirs(d, exist_ok=True)
            for i in range(s.so_khung):
                if i % 24 == 0: print(f'Đang dán chữ, màu lên hình {i+1}/{s.so_khung}', flush=True)
                a, b = os.path.join(goc, f'f_{i+1:04d}.png'), os.path.join(d, f'f_{i+1:04d}.png')
                if not (os.path.isfile(b) and os.path.getmtime(b) >= os.path.getmtime(a) and nguyen_ven(b)): hieu_ung.dan_khung(s, i, a, b)
        ghep(d, goc+'_tam.mp4', s.tieng, s.so_khung/KHUNG_GIAY); os.replace(goc+'_tam.mp4', goc+'.mp4')
        if d != goc: shutil.rmtree(d, ignore_errors=True)
        return goc+'.mp4'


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
    c += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']+(['-t', str(giay)] if giay else [])+[os.path.abspath(mp4)]
    r = subprocess.run(c, cwd=thu_muc, capture_output=True, stdin=subprocess.DEVNULL, **_an())
    if r.returncode: raise RuntimeError('ghép phim thất bại: '+r.stderr.decode('utf8', 'replace').strip()[-300:])
