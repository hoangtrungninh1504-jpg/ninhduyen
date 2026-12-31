"""Bộ công cụ làm phim: ghép bối cảnh + nhân vật, cho chạy, cười, nói, đặt máy quay, render.

    p = Phim('rung', giay=5)                     # 'rung' | 'pho'
    ho = p.them('ho', s=40, lan=1.8, toc_do=14)  # thú trên xe bánh lớn của nó
    bu = p.them('bac_buyt', s=55, lan=-1.8)      # xe biết nói
    p.them(('soi', 'cuu_hoa'), s=70)             # sói ngồi trên xe cứu hỏa
    ho.cam_xuc(1, 'cuoi'); ho.noi(1.5, 'Đường này là của ta!')
    ho.chop(3); ho.dat(2, nhin_x=-.6)
    p.am('coi_xe', 2, nv=bu); p.nhac('nhac_vui')      # tiếng động, nhạc: xem phần ÂM THANH cuối tệp
    p.may_theo(ho, lech=(3.5, -7, 1.8), tieu_cu=32)
    p.xuat('canh_01')
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import json, unicodedata, subprocess, shutil, zlib, hashlib, re, chung, kho_dem, do_vat as dv      # kho đồ vật, hình ảnh của người dùng
import hieu_ung, may_quay as mq      # hàm may_quay của chung vẫn giữ tên cũ

THU_TEN = ('ho', 'soi', 'te', 'sau')
CAM_XUC = {   # may, cuoi, nham_mat
    'thuong': (-.15, .3, 0), 'cuoi': (.2, 1, .12), 'nham_hiem': (-1, .8, .08), 'gian': (-1, -.7, .0),
    'buon': (.55, -1, .3), 'ngac_nhien': (1, .1, 0), 'so': (.9, -.7, 0), 'ngu': (.2, .1, .85)}
# khẩu hình theo nguyên âm: (há hàm, tròn môi)
NGUYEN_AM = dict(a=(.75, 0), e=(.45, 0), i=(.22, 0), y=(.22, 0), o=(.50, .75), u=(.25, 1.))


KHUNG_GIAY = 24
TI_LE = 16/9             # rộng chia cao của khung phim (dọc 9/16, vuông 1): chay_canh.py đặt trước khi chạy tao()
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


def _doc_am_thanh():
    """Bật tắt giọng đọc, tiếng tự động và các tệp lấy từ kho: app chép vào cạnh canh.py. Không có tệp này thì phim như trước."""
    for g in (os.getcwd(), THU_MUC_CANH):
        f = g and os.path.join(g, 'am_thanh.json')
        if f and os.path.isfile(f):
            with open(f, encoding='utf-8') as t: d = json.load(t)
            return d if isinstance(d, dict) else {}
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


def _do_mieng(x):
    """Độ há miệng 0..1 cho mỗi khung hình, từ tiếng nói mono 24 kHz thang 16 bit."""
    n = 24000//KHUNG_GIAY; e = np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1))
    e = np.convolve(np.pad(e, 1), [.25, .5, .25], 'valid'); return np.clip(e/max(np.percentile(e, 95), 200), 0, 1)**.7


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
        if trong: s.moc_lan += [(t, s._lan(t)), (t+trong, lan)]; s.lan_cham.append((len(s.moc_lan)-1, t, trong))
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
        """Khớp miệng theo từng tiếng của lời thoại tiếng Việt; giọng đọc bật thì nói ra tiếng. Trả về thời điểm nói xong."""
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
        x = s.p._noi_ra_tieng(s, o, t0, str(loi), t-t0, luc, T) if t > t0 and s.p._co_giong() else None
        return x if x else t

    def noi_theo_tieng(s, t, tep_wav, luc=1., _xe=False):
        """Khớp hàm theo âm lượng file tiếng (WAV, MP3...) và đưa tiếng vào phim. Trả về thời điểm hết tiếng."""
        o = s._mat(_xe); t = _so(t, 'thời điểm'); tep = _tim_tep(tep_wav)
        r = subprocess.run([tim_ffmpeg(), '-v', 'error', '-i', tep, '-vn', '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True, stdin=subprocess.DEVNULL, **_an())
        x = np.frombuffer(r.stdout[:len(r.stdout)//2*2], '<i2').astype(float); n = 24000//KHUNG_GIAY
        if r.returncode or len(x) < n: raise ValueError(f'không đọc được file tiếng {tep_wav}')
        e = _do_mieng(x); dai = len(x)/24000
        s._them_loi(o, t, t+dai+.05, [(t+i/KHUNG_GIAY, v*.8*luc) for i, v in enumerate(e)]+[(t+dai+.05, 0)], [(t, 0.), (t+dai+.05, 0.)])
        s.p.tieng.append((max(0., t), tep)); s.p._loi.append(dict(nv=s, t=t, dai=dai, tep=tep))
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
        m = _moc(s.moc_lan); tr = m[0]; g = s.p.gio      # quay chậm thì sang làn cũng chậm theo
        for q in m:
            if q[0] > t: return tr[1]+(q[1]-tr[1])*muot01((g(t)-g(tr[0]))/(g(q[0])-g(tr[0]))) if q[0] > tr[0] else q[1]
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
            if di.length > .05 and q2 > q: lech = max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h, 2*math.pi)))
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


# ───────────────────────── ÂM THANH: lệnh cho cảnh, ghi lại thành kế hoạch rồi mới trộn ─────────────────────────
NHANH_NHAT = 1.4        # giọng đọc được phép nhanh hơn bình thường tới mức này
MAY_XE = dict(dom_dom='xe_may', lam_lam='xe_may', gio='xe_con')      # còn lại là xe to, máy trầm
MAY_CHON = dict(dong_co=None, dong_co_to='xe_to', xe_may='xe_may')      # tên âm -> kiểu máy; None: theo loại xe của nhân vật


def _am_thanh():
    try: import am_thanh
    except ImportError as e: raise RuntimeError(f'thiếu bộ tạo âm thanh ({e}), hãy bấm Cài đặt trong app')
    return am_thanh


class _AmThanh:
    """Phần âm thanh của Phim. Cảnh gọi am, nen, nhac, tao_am, tu_dong; app gọi khop_loi, ke_hoach_am, lam_tieng."""
    def _bat_dau_am(s, boi_canh):
        d = s._cd = _doc_am_thanh(); m = d.get('mon')
        s._mon = {str(k): v for k, v in m.items() if isinstance(v, dict)} if isinstance(m, dict) else {}
        s._lop, s._tao, s._loi, s._may_q, s._cat_may = [], {}, [], {}, []
        s._tu = dict.fromkeys(('dong_co', 'phanh', 'vut', 'nen'), d.get('tu_dong') is True)
        s._bc = boi_canh; s._giong = None; s._da_tron = False; s.nhac_am = []
        s.thieu_tieng = False; s._am_hong = set()      # thieu_tieng: máy trục trặc nên phim thiếu tiếng, lần dựng sau phải thử lại

    def _nhac_loi(s, loi, chi_tiet=None):
        """loi: câu cho người dùng và Claude; chi_tiet: lỗi kỹ thuật, chỉ vào nhật ký."""
        if chi_tiet is not None: print('CHI TIẾT ÂM THANH:', loi, '|', ' '.join(str(chi_tiet).split())[:600], file=sys.stderr, flush=True)
        if loi not in s.nhac_am: s.nhac_am.append(loi); canh_bao(loi)

    def am_kho(s):
        """Mã các âm lấy từ kho đang thật sự có trong phim; gọi trước khi trộn thì là các âm cảnh đã đặt."""
        tep = {os.path.basename(str(v.get('tep') or k+'.wav')): k for k, v in s._mon.items()}
        ds = {l['ten'] for l in s._lop}-s._am_hong | {tep.get(os.path.basename(str(w))) for w in [*(v.get('tep') for v in s._loi), *(w for _, w in s.tieng)]}-{tep.get(x) for x in s._am_hong}
        return sorted(ds & set(s._mon))

    # ── lệnh cho cảnh
    def _ten_am(s, ten):
        if isinstance(ten, str) and (ten in s._tao or ten in s._mon or ten in _am_thanh().CO_SAN): return ten
        import difflib
        co = [*s._tao, *s._mon, *_am_thanh().CO_SAN]; gan = difflib.get_close_matches(str(ten), co, 6, .4)
        raise ValueError(f"không có âm thanh {ten!r}; " + ('gần giống: ' if gan else 'có sẵn: ')+', '.join(gan or co) + '. Âm chưa có thì tạo bằng p.tao_am(...)')

    def _dat_am(s, kieu, ten, tu, den, to, nv=None, **k):
        ten, tu, to = s._ten_am(ten), _so(tu, 'thời điểm'), _so(to, 'to'); den = s.giay if den is None else _so(den, 'den')
        if nv is not None and nv not in s.nv: raise ValueError('nv phải là nhân vật do p.them(...) trả về')
        if len(s._lop) >= 150: raise ValueError('quá nhiều âm thanh trong một cảnh (tối đa 150)')
        if not 0 <= tu < s.giay or den <= tu: s._nhac_loi(f"âm '{ten}' đặt ở giây {tu:g} nằm ngoài phim nên không nghe thấy"); return
        s._lop.append(dict(kieu=kieu, ten=ten, t=tu, den=min(den, s.giay), to=min(2., max(0., to)), nv=nv, **k))

    def am(s, ten, t, to=1, dai=None, toc=1, nv=None):
        """Một tiếng bắt đầu ở giây t. nv: to nhỏ, trái phải theo chỗ nhân vật đó trong hình. dai: chỉ kêu ngần ấy giây. toc: nhanh và cao hơn."""
        if dai is not None and _so(dai, 'dai') <= 0: raise ValueError('dai phải lớn hơn 0')
        if nv is not None and ten in MAY_CHON: s._dat_am('dong_co', ten, t, _so(t, 'thời điểm')+(dai or 4), to, nv); return      # tiếng máy của xe thì theo tốc độ xe
        s._dat_am('am', ten, t, None if dai is None else _so(t, 'thời điểm')+dai, to, nv, toc=min(4., max(.25, _so(toc, 'toc'))), lap=dai is not None)

    def nen(s, ten, tu=0, den=None, to=.35, nv=None, theo_toc=False):
        """Tiếng nền lặp liền mạch. nv: phát ra từ nhân vật đó. 'dong_co', 'dong_co_to', 'xe_may' kèm nv thì rú theo tốc độ xe;
        âm động cơ khác (trong kho, tự tạo) muốn rú theo thì thêm theo_toc=True."""
        if theo_toc and nv is None: raise ValueError('theo_toc cần nv=nhân vật')
        s._dat_am('dong_co' if nv is not None and (theo_toc or ten in MAY_CHON) else 'nen', ten, tu, den, to, nv)

    def nhac(s, ten, tu=0, den=None, to=.3):
        """Nhạc nền, tự nhỏ lại khi có người nói."""
        s._dat_am('nhac', ten, tu, den, to)

    def tao_am(s, ten, cong_thuc):
        """Tạo âm mới từ công thức rồi gọi bằng tên đó trong am, nen, nhac."""
        if not isinstance(ten, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,39}', ten): raise ValueError('tên âm chỉ gồm chữ thường không dấu, số và gạch dưới, vd còi tàu là "coi_tau"')
        if ten in s._mon or ten in _am_thanh().CO_SAN: raise ValueError(f"tên '{ten}' đã có sẵn, dùng luôn hoặc đặt tên khác")
        if not isinstance(cong_thuc, dict): raise ValueError('công thức âm phải là {"loai": ..., "gia_tri": {...}}')
        ct = {'nhom': 'am_thanh', 'ten': ten, **cong_thuc}
        try: b = json.dumps(ct, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError): raise ValueError(f"công thức âm '{ten}' chỉ được chứa chữ, số, danh sách") from None
        if len(b) > 40000 or len(s._tao) >= 40: raise ValueError('công thức âm quá dài hoặc tạo quá 40 âm trong một cảnh')
        ct = json.loads(b); _am_thanh().du(ct); s._tao[ten] = ct; return ten      # sai công thức thì báo ngay tại dòng này

    def tu_dong(s, bat=True, **rieng):
        """Tiếng tự thêm theo hình: dong_co, phanh, vut (xe vụt qua máy), nen. tu_dong(False) tắt hết; tu_dong(dong_co=False) tắt một thứ."""
        la = [k for k in rieng if k not in s._tu]
        if la: raise ValueError(f"tu_dong không có '{la[0]}', chọn trong: {', '.join(s._tu)}")
        if not rieng: rieng = dict.fromkeys(s._tu, bat)
        s._tu.update({k: bool(v) for k, v in rieng.items()})

    # ── lời thoại ra tiếng
    def _co_giong(s):
        if s._giong is None:
            s._giong = False
            if s._cd.get('giong') is True:
                try: import giong_noi; s._giong = giong_noi if giong_noi.co_giong() else False
                except ImportError: pass
                if not s._giong: s._nhac_loi('chưa có bộ giọng đọc trên máy nên lời thoại chỉ mấp máy miệng, không ra tiếng')
        return s._giong

    def _doc_cau(s, v):
        """Đọc câu v với tốc độ v['toc'], cất cạnh canh.py, cập nhật độ dài và khẩu hình."""
        d = os.path.join(os.getcwd(), 'giong_doc'); os.makedirs(d, exist_ok=True)
        khoa = hashlib.sha256(json.dumps([v['chu'], v['giong'], round(v['toc'], 3)], ensure_ascii=False).encode()).hexdigest()[:16]
        tep = os.path.join(d, f'noi_{khoa}.wav')
        s._giong.noi(v['chu'], giong=v['giong'], toc=round(v['toc'], 3), ra=tep)
        a = _doc_tep(tep).mean(1); e = np.abs(a); co = np.flatnonzero(e > max(e.max()*.02, 1e-4))
        if not len(co): raise ValueError('giọng đọc không ra tiếng')
        # bỏ khoảng lặng hai đầu để miệng mở đúng giây t và câu sau không phải chờ
        v['bo'] = max(0., co[0]/HZ-.02); v['dai'] = min(len(a)/HZ, co[-1]/HZ+.06)-v['bo']; v['tep'] = tep
        b = a[int(v['bo']*HZ):int((v['bo']+v['dai'])*HZ)]; b = b[:len(b)//2*2].reshape(-1, 2).mean(1)*32767
        t, dai = v['t'], v['dai']; H = [(t+i/KHUNG_GIAY, x*.8*v['luc']) for i, x in enumerate(_do_mieng(b))] if len(b) >= 1000 else [(t, 0.)]
        k = dai/v['uoc']; T = [(t+(x-t)*k, y) for x, y in v['tron'] if x-t <= v['uoc']]
        v['o_loi'][v['i_loi']] = (t, t+dai+.05, *(tuple(np.array(_moc(q)).T) for q in (H+[(t+dai+.05, 0.)], T+[(t+dai+.05, 0.)])))

    def _noi_ra_tieng(s, nv, o, t, chu, uoc, luc, tron):
        if not s._giong.chuan_chu(chu): return None      # "..." hay dấu câu trơ trọi: nhân vật im lặng, không có gì để đọc
        ma = nv.ma[1] if o is nv.xe or not nv.ma[0] else nv.ma[0]
        giong = s.rieng.get(ma, ma)          # nhân vật tự tạo: đưa cả công thức, bộ giọng tự chọn giọng hợp
        ds = nv.loi[o.name]
        v = dict(nv=nv, t=t, chu=chu, giong=giong, toc=1., uoc=uoc, luc=luc, tron=list(tron), o_loi=ds, i_loi=len(ds)-1)
        try:
            s._doc_cau(v); v['toc1'] = v['dai']; k = v['dai']/uoc
            # cảnh được viết theo thời lượng ước tính: chỉnh nhẹ tốc độ đọc cho gần đúng
            if abs(k-1) > .06: v['toc'] = min(1.2, max(.85, k)); s._doc_cau(v)
        except Exception as e:
            s.thieu_tieng = True; s._nhac_loi(f'không đọc được câu "{chu[:40]}", câu này chỉ mấp máy miệng', repr(e)); return None
        s._loi.append(v); return t+v['dai']

    def khop_loi(s):
        """Câu nào đọc thật lại dài hơn chỗ dành cho nó thì đọc nhanh hơn trong mức cho phép, và luôn nói ra."""
        ds = sorted(s._loi, key=lambda v: v['t'])
        for v in ds:
            if 'chu' not in v: continue
            sau = [x['t'] for x in ds if x is not v and x['t'] > v['t']+.35]; het = min([x-.08 for x in sau]+[s.giay-.12]); t = v['t']; cau = f'câu "{v["chu"][:40]}" (giây {t:g})'
            qua_cuoi = het >= s.giay-.2
            if t+v['dai'] > het+.03 and v['toc'] < NHANH_NHAT-.005:
                cu = v['dai'], v['toc']; v['toc'] = min(NHANH_NHAT, v['toc']*min(3., v['dai']/max(.1, het-t))*1.02)
                try: s._doc_cau(v)
                except Exception as e: v['toc'] = cu[1]; canh_bao(str(e))
                if t+v['dai'] <= het+.12: s._nhac_loi(f'{cau} đã được đọc nhanh hơn {round((cu[0]/v["dai"]-1)*100)}% cho kịp {"hết phim" if qua_cuoi else "trước câu sau"}; nên bớt chữ hoặc lùi câu sau')
            du = t+v['dai']-het
            if du > .12: s._nhac_loi(f'{cau} đã đọc nhanh hết mức mà vẫn {f"quá phim {du:.1f} giây, sẽ bị cắt cuối" if qua_cuoi else f"chồng lên câu sau {du:.1f} giây"}: bớt chữ, nói sớm hơn hoặc lùi câu sau')
        for a, b in zip(ds, ds[1:]):
            if ('chu' in a or 'chu' in b) and b['t'] <= a['t']+.35: s._nhac_loi(f'hai người cùng nói ở giây {b["t"]:g}, nghe sẽ rối')

    # ── vị trí máy quay và xe
    def _nho_may(s, o, f, q): s._may_q.setdefault(o.name, {})[f] = (o.location.copy(), q @ Vector((1, 0, 0)))

    def _may_theo_khung(s):
        """Mỗi khung: (tên máy, chỗ đặt, hướng phải)."""
        cat = {}; ra = []
        for f, ten in s._cat_may: cat[f] = ten
        cat = sorted(cat.items()); i = 0
        for f in range(s.so_khung+1):
            while i+1 < len(cat) and cat[i+1][0] <= f: i += 1
            q = s._may_q[cat[i][1]]; ra.append((cat[i][1], *q[min(max(f, min(q)), max(q))]))
        return ra

    def _nghe(s, nv, may):
        """Từng khung: khoảng cách tới máy, lệch trái phải -1..1, tốc độ xe, tốc độ lại gần máy (m/giây)."""
        P = [nv._vi_tri(f/KHUNG_GIAY)[0]+Vector((0, 0, 1.2)) for f in range(len(may))]
        d = np.array([(p-m[1]).length for p, m in zip(P, may)]); lech = np.array([(p-m[1]).dot(m[2])/max((p-m[1]).length, .1) for p, m in zip(P, may)])
        q = np.array([nv._s(f/KHUNG_GIAY) for f in range(-1, len(may)+1)]); v = np.abs(q[2:]-q[:-2])*KHUNG_GIAY/2; v[0] = abs(q[2]-q[1])*KHUNG_GIAY      # trước giây 0 xe chưa chạy
        gan = np.zeros(len(d)); cung = np.array([a[0] == b[0] for a, b in zip(may, may[1:])]); gan[1:] = np.where(cung, d[1:]-d[:-1], 0)*KHUNG_GIAY
        return d, lech, v, gan

    # ── kế hoạch âm: chỉ là số liệu, trộn lúc nào cũng được mà không phải dựng lại cảnh
    def ke_hoach_am(s):
        """None: cảnh không dùng gì mới, giữ nguyên p.tieng như trước."""
        loi = [v for v in s._loi if 'chu' in v]
        if not (s._lop or loi or any(s._tu.values())): return None
        may = s._may_theo_khung(); nghe = {}; ra = []; tron = lambda a: [round(float(x), 3) for x in a]
        def cho(nv):
            if id(nv) not in nghe: nghe[id(nv)] = s._nghe(nv, may)
            return nghe[id(nv)]
        def vi_tri(l, nv, noi=False):
            d, lech, _, _ = cho(nv)
            if noi: l.update(g=tron(np.clip((9/np.maximum(d, 5))**.4, .65, 1.15)), p=tron(lech*.45))      # lời thoại luôn phải nghe rõ
            else: l.update(g=tron(np.clip((9/np.maximum(d, 4))**.9, .05, 1.3)), p=tron(lech*.85))
        def may_no(l, nv):
            _, _, v, gan = cho(nv); r = 1-np.clip(gan, -40, 40)/343      # lại gần thì cao, ra xa thì trầm
            if l['ten'] in MAY_CHON: l.update(v=tron(v), may=MAY_CHON[l['ten']] or MAY_XE.get(s._kieu_xe(nv), 'xe_to'))
            else: l['g'] = tron(np.array(l['g'])*np.clip(.4+.045*v, .4, 1.2)); r = r*np.clip(.75+.036*v, .7, 1.8)
            l['r'] = tron(r)
        for l in [*s._lop, *s._them_tu_dong(may, cho)]:
            l = dict(l); nv = l.pop('nv', None)
            if nv is not None: vi_tri(l, nv)
            if l['kieu'] == 'dong_co': may_no(l, nv)
            ra.append(l)
        for t, w in s.tieng:
            v = next((x for x in s._loi if x.get('tep') == w and 'chu' not in x and max(0., x['t']) == t), None); l = dict(kieu='noi', tep=w, t=t, to=1.)
            if v: vi_tri(l, v['nv'], True); l['den'] = t+v['dai']
            ra.append(l)
        for v in loi:
            l = dict(kieu='noi', t=v['t'], den=v['t']+v['dai'], bo=v['bo'], to=min(1.3, max(.6, .4+.6*v['luc'])), tep=v['tep']); vi_tri(l, v['nv'], True); ra.append(l)
        return dict(phien_ban=1, giay=s.so_khung/KHUNG_GIAY, lop=ra, tao=s._tao, mon={k: os.path.basename(str(v.get('tep') or k+'.wav')) for k, v in s._mon.items()}, ten={k: str(v.get('ten') or k) for k, v in s._mon.items()})

    def _kieu_xe(s, nv):
        x = nv.ma[1]; ct = s.rieng.get(x); return ct.get('gia_tri', {}).get('kieu', x) if ct else x

    def _them_tu_dong(s, may, cho):
        """Động cơ theo tốc độ, phanh, xe vụt qua máy, nền hợp bối cảnh. Cảnh đã tự đặt thứ nào thì thôi thứ đó."""
        CO = _am_thanh().CO_SAN if any(s._tu.values()) else {}; ra = []
        gan = lambda dau, t: any(l['ten'].startswith(dau) and abs(l['t']-t) < 1.2 for l in s._lop)
        if s._tu['nen'] and not any(l['kieu'] == 'nen' and l['nv'] is None for l in s._lop):
            bc = s.rieng.get(s._bc, {}).get('loai', s._bc) if isinstance(s._bc, str) else None
            ten = {'rung': 'rung_chim', 'pho': 'pho_xa'}.get(bc)
            if ten in CO: ra.append(dict(kieu='nen', ten=ten, t=0., den=s.giay, to=.4))
        for nv in s.nv:
            d, _, v, g = cho(nv)
            if s._tu['dong_co'] and v.max() > .3 and not any(l['nv'] is nv and l['kieu'] == 'dong_co' for l in s._lop):
                ra.append(dict(kieu='dong_co', ten='dong_co', t=0., den=s.giay, to=.7/max(1, len(s.nv))**.5, nv=nv))
            if s._tu['phanh'] and 'phanh_gap' in CO and len(v) > 6:
                a = -np.gradient(v)*KHUNG_GIAY; f = 0
                while f < len(v):
                    if a[f] > 6 and v[f] > 3:
                        e = f
                        while e+1 < len(v) and a[e+1] > 4: e += 1
                        if e-f >= 5 and not gan('phanh', f/KHUNG_GIAY): ra.append(dict(kieu='am', ten='phanh_gap', t=f/KHUNG_GIAY, den=min(s.giay, e/KHUNG_GIAY+.25), to=float(min(.8, .3+(v[f]-v[e])*.035)), toc=dict(xe_may=1.18, xe_con=1.).get(MAY_XE.get(s._kieu_xe(nv)), .86), lap=False, nv=nv))
                        f = e+1
                    else: f += 1
            if s._tu['vut'] and 'vut_qua' in CO:
                for f in range(4, len(d)-4):       # gần máy nhất, trong cùng một cú máy, và đang lướt qua chứ không chạy cùng máy
                    if d[f] < 10 and d[f] == d[f-4:f+5].min() and d[f] < d[f-4] and d[f] < d[f+4] and may[f-4][0] == may[f+4][0] and max(-g[f-4:f+1].min(), g[f:f+5].max()) > 5 and not gan('vut', f/KHUNG_GIAY):
                        ra.append(dict(kieu='am', ten='vut_qua', t=f/KHUNG_GIAY, den=s.giay, to=float(min(1., .35+v[f]*.03)), toc=1., lap=False, dinh=True, nv=nv)); break
        return ra

    def lam_tieng(s, thu_muc=None, kh=0):
        """Trộn mọi âm thành tieng_phim.wav cạnh canh.py rồi đặt p.tieng. Cảnh không dùng gì mới thì không đụng tới."""
        if s._da_tron: return s.tieng
        if kh == 0: kh = s.ke_hoach_am()
        def hong(l, loi, e):
            s._am_hong.add(os.path.basename(l['tep']) if 'tep' in l else l.get('ten')); s.thieu_tieng |= not isinstance(e, ValueError); s._nhac_loi(loi, repr(e))
        try:
            if kh: s._da_tron = True; s.tieng = [(0., tron_tieng(kh, os.path.join(os.path.abspath(thu_muc or os.getcwd()), 'tieng_phim.wav'), hong))]
        except Exception as e: s.thieu_tieng = True; s._am_hong |= {l['ten'] for l in s._lop}; s._nhac_loi('không ghép được âm thanh vào phim', repr(e))      # hỏng tiếng thì vẫn có hình
        return s.tieng


class Phim(_AmThanh, mq.MayQuay, hieu_ung.CuaPhim):
    def __init__(s, boi_canh, giay=4):
        s.giay = _so(giay, 'giay')
        if not .1 <= s.giay <= 300: raise ValueError('giay phải từ 0.1 đến 300')
        canh_moi(); s._xong = False; s.nv = []; s.may = []; s.tieng = []; s._bat_dau_am(boi_canh); s._bat_dau_may()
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
        s._bat_dau_hu(boi_canh, _muc_hieu_ung())
        s.duong, s.dai = g['duong'], float(g.get('dai', 220)); s.cot = bo_suu_tap('NHAN_VAT'); s.kho_tn = dv.Kho(s, (os.getcwd(), THU_MUC_CANH))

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
        n = NhanVat(self, x, t, s, lan, toc_do); n.ten = ' trên '.join(ten) if cuoi else ten; n.ma = (cuoi, xe); n.xe_cam = la_thu(xe); self.nv.append(n); return n

    def do_vat(self, ma, s, ngang, cao=0., co=1., xoay=0., theo=None):
        """Đặt đồ vật trong kho người dùng, mã dv_... Trả về toạ độ giữa vật, dùng làm nhin cho máy quay.
        Bên đường: s mét dọc đường, ngang mét lệch tim đường (cùng chiều với lan), cao mét trên mặt đất, xoay độ (0: mặt trước quay theo chiều chạy).
        theo=nhân vật: gắn vào xe; s mét về phía trước, ngang, cao tính từ tâm xe trên mặt đường."""
        if theo is not None and theo not in self.nv: raise ValueError('theo phải là nhân vật đã thêm bằng p.them(...)')
        s, ngang = self._cho(s, ngang, theo); cao, co, xoay = _so(cao, 'cao'), _so(co, 'co'), _so(xoay, 'xoay')
        if not .01 <= co <= 100: raise ValueError('co phải từ 0.01 đến 100')
        return self.kho_tn.do_vat(ma, s, ngang, cao, co, math.radians(xoay), theo)

    def tam_anh(self, ma, s, ngang, rong=4., cao=None, xoay=0.):
        """Dựng ảnh trong kho người dùng, mã ha_..., rộng rong mét. Bên đường là biển có cột, hai mặt đều có ảnh;
        vắt ngang đường (ngang=0) thì thành băng rôn treo cao, xe chui qua được. cao: mép dưới tấm ảnh cách đất mấy mét."""
        s, ngang = self._cho(s, ngang); rong = _so(rong, 'rong')
        if not .3 <= rong <= 30: raise ValueError('rong phải từ 0.3 đến 30 mét')
        return self.kho_tn.tam_anh(ma, s, ngang, rong, None if cao is None else _so(cao, 'cao'), math.radians(_so(xoay, 'xoay')))

    def _cho(self, s, ngang, theo=None):
        s, ngang = _so(s, 's'), _so(ngang, 'ngang')
        if theo is None and not 0 <= s <= self.dai: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {self.dai:.0f}')
        if abs(ngang) > (15 if theo else 120) or theo and abs(s) > 15: raise ValueError('s, ngang quá xa')
        return s, ngang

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
        s._nho_may(o, f, q); s._quay[o.name, f] = o.location.copy(), q
        o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+1); o.keyframe_insert('rotation_quaternion', frame=f+1); o.rotation_mode = 'QUATERNION'

    def _cat(s, o, t):
        ds = bpy.context.scene.timeline_markers; f = 1+max(0, round(t*24))
        for m in [m for m in ds if m.frame == f]: ds.remove(m)      # hai máy cùng giây: máy đặt sau thắng
        m = ds.new(o.name, frame=f); m.camera = o; s._cat_may.append((f-1, o.name))

    def hoan_tat(s):
        """Ghi mọi chuyển động thành keyframe. Gọi sau khi đã đặt xong diễn xuất."""
        if s._xong: return
        s._xong = True; s.khop_loi(); s._truoc_khi_chay()      # chốt tốc độ, dốc nhảy trước, để máy quay theo đúng xe
        if not s.may: s.dao_dien() if s.nv else s.may_dung(s.ven_duong(10, 2, 2), s.ven_duong(40, 0, 1))
        for g in s._ghi_may: g()
        s._may_xong()
        for n in s.nv: n._chay(s.giay)
        s.kho_tn.don_cho(); s._sau_khi_chay()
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
        s.lam_tieng(thu_muc)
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


# ───────────────────────── bộ trộn âm: không cần cảnh, chỉ cần kế hoạch ─────────────────────────
HZ = 48000
DICH = dict(noi=-16., am=-17., nen=-19., nhac=-12., dong_co=-15.)       # độ to (LUFS) khi to=1; nhạc mặc định to=.3 nên nằm dưới lời nói khoảng 8 dB
TO_HAN = {'tieng_no', 'va_cham', 'sam'}      # tiếng phải nổi hẳn lên: to hơn, và mọi tiếng nền lùi lại nửa giây quanh nó
NHUONG = dict(am=.4, nen=.45, nhac=.6, dong_co=.55)                    # bớt đi bao nhiêu khi có người nói


def _doc_tep(tep):
    """Tệp tiếng bất kỳ -> (n, 2) float32, 48 kHz."""
    try:
        a, hz = _am_thanh().doc_wav(tep)
        if hz != HZ:
            from scipy.signal import resample_poly
            g = math.gcd(hz, HZ); a = resample_poly(a, HZ//g, hz//g, axis=0).astype('f4')
    except ValueError:
        r = subprocess.run([tim_ffmpeg(), '-v', 'error', '-i', os.path.abspath(tep), '-vn', '-ac', '2', '-ar', str(HZ), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL, **_an())
        a = np.frombuffer(r.stdout[:len(r.stdout)//8*8], '<f4').reshape(-1, 2).copy()
    if len(a) < 100: raise ValueError(f'tệp âm thanh {os.path.basename(tep)} trống hoặc hỏng')
    return a


def _doi_toc(a, toc):
    if abs(toc-1) < .01: return a
    from fractions import Fraction
    from scipy.signal import resample_poly
    f = Fraction(toc).limit_denominator(40); return resample_poly(a, f.denominator, f.numerator, axis=0).astype('f4')


def _theo_mau(k, i0, n):
    """Đường theo khung hình -> từng mẫu; làm êm để chuyển máy quay không giật tiếng."""
    from scipy.ndimage import gaussian_filter1d
    k = gaussian_filter1d(np.asarray(k, 'f8'), 2.5, mode='nearest'); return np.interp(np.arange(i0, i0+n)*(KHUNG_GIAY/HZ), np.arange(len(k)), k).astype('f4')


def tron_tieng(kh, tep, hong=lambda l, loi, e: canh_bao(f'{loi}: {e}')):
    """Trộn kế hoạch âm thành một WAV 48 kHz stereo dài đúng bằng phim. Trả về đường dẫn."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d, uniform_filter1d
    A = _am_thanh(); N = round(kh['giay']*HZ); ra = np.zeros((N, 2), 'f4'); d = os.path.dirname(os.path.abspath(tep)); nho, san = {}, set()
    vong = lambda l, a, x: a if l['ten'] in san else A.lap_muot(a, HZ, x)
    def to_han(l): ct = kh['tao'].get(l.get('ten')) or A.CO_SAN.get(l.get('ten')) or {}; return l['kieu'] == 'am' and ct.get('loai') == 'tieng_dong' and (ct.get('gia_tri') or {}).get('kieu') in TO_HAN
    ten_am = lambda l: kh.get('ten', {}).get(l['ten']) or A.CO_SAN.get(l['ten'], {}).get('ten') or l['ten']

    def nguon(l):
        ten = l.get('ten')
        if l['kieu'] == 'nhac' and ten not in kh['mon']:      # nhạc app soạn: soạn vừa khít đoạn cần, có đầu có cuối
            ct = kh['tao'][ten] if ten in kh['tao'] else A.CO_SAN[ten]; dai = l['den']-l['t']
            if ct['loai'] == 'nhac' and not A.lap_duoc(ct) and 6 <= dai <= 60: l['gon'] = True; return A.tao({**ct, 'gia_tri': {**ct.get('gia_tri', {}), 'dai': dai}}, HZ)
        if l['kieu'] == 'noi':
            return _doc_tep(l['tep'])[int(l.get('bo', 0)*HZ):]
        if ten not in nho:
            if ten in kh['mon']:
                f = os.path.join(d, kh['mon'][ten])
                if not os.path.isfile(f): raise ValueError('không thấy tệp của âm này')
                nho[ten] = _doc_tep(f)
            else:
                ct = kh['tao'][ten] if ten in kh['tao'] else A.CO_SAN[ten]; nho[ten] = np.asarray(A.tao(ct, HZ), 'f4')
                if A.lap_duoc(ct): san.add(ten)      # đã khép vòng sẵn
            if nho[ten].ndim != 2 or len(nho[ten]) < 100 or not np.isfinite(nho[ten]).all(): raise ValueError('âm tạo ra bị hỏng')
        return nho[ten]

    # có người nói: gộp các câu sát nhau để nhạc không nhấp nhô
    noi = np.zeros(int(kh['giay']*100)+2); q = sorted((l['t'], l.get('den', l['t']+1)) for l in kh['lop'] if l['kieu'] == 'noi'); gop = []
    for a, b in q:
        if gop and a-gop[-1][1] < .9: gop[-1][1] = max(b, gop[-1][1])
        else: gop.append([a, b])
    for a, b in gop: noi[max(0, int((a-.12)*100)):int((b+.15)*100)+1] = 1
    noi = np.interp(np.arange(N)*100/HZ, np.arange(len(noi)), gaussian_filter1d(noi, 14)).astype('f4')
    lui = np.zeros(int(kh['giay']*100)+2)
    for l in kh['lop']:
        if to_han(l): i = int(l['t']*100); lui[max(0, i-6):i+55] = max(lui[min(i, len(lui)-1)], .5*min(1., l['to']))
    lui = np.interp(np.arange(N)*100/HZ, np.arange(len(lui)), gaussian_filter1d(lui, 5)).astype('f4') if lui.any() else None

    for l in kh['lop']:
        kieu = l['kieu']
        try: a = A.dong_co_theo(l['v'], 1/KHUNG_GIAY, HZ, l['may']) if 'v' in l else nguon(l)
        except Exception as e: hong(l, f"không phát được {'lời nói' if kieu == 'noi' else 'âm “'+ten_am(l)+'”'} ở giây {l['t']:g}", e); continue
        den = min(kh['giay'], l.get('den') or kh['giay']); i0 = max(0, round(l['t']*HZ)); n = min(N, round(den*HZ))-i0
        he_so = min(16., 10**((DICH[kieu]-A.do_to(a[:n] if kieu in ('noi', 'nhac') else a, HZ))/20))*l['to']      # tệp ngoài to nhỏ thế nào cũng về cùng một cỡ
        if kieu == 'dong_co':
            r = _theo_mau(l['r'], i0, n); x = np.cumsum(r, dtype='f8')
            if 'v' in l: v = a; x = np.minimum(x+i0, len(a)-2); he_so = 10**(3/20)*l['to']      # đã to nhỏ theo tốc độ sẵn
            else: v = vong(l, a, .35); x %= len(v)
            j = x.astype('i8'); k = (x-j).astype('f4')[:, None]
            b = v[j]*(1-k)+v[(j+1) % len(v)]*k; vao = ra_ = .25
        elif kieu in ('nen', 'nhac'):
            if len(a) < n: a = np.resize(vong(l, a, .8 if kieu == 'nen' else .03), (n, 2))
            b = a[:n].copy(); vao, ra_ = (.6, .9) if kieu == 'nen' else (.05 if l['t'] < .05 or 'gon' in l else .3, .3 if 'gon' in l else 1.2)
        else:
            a = _doi_toc(a, l.get('toc', 1.))
            if l.get('dinh'):                      # chỗ to nhất của tiếng rơi đúng giây t
                e = uniform_filter1d(np.abs(a).max(1), 960); dau = i0-int(e.argmax()); a = a[max(0, -dau):]; i0 = max(0, dau); n = N-i0
            if l.get('lap') and len(a) < n: a = np.resize(vong(l, a, .08), (n, 2))
            b = a[:n].copy(); vao, ra_ = .002, .01 if len(b) == len(a) else .08
        if not len(b): continue
        n = len(b); g = np.full(n, he_so, 'f4')
        x = min(n//2, int(vao*HZ)); y = min(n//2, int(ra_*HZ))
        if x: g[:x] *= np.linspace(0, 1, x)
        if y: g[-y:] *= np.linspace(1, 0, y)
        if 'g' in l: g *= _theo_mau(l['g'], i0, n)
        if kieu in NHUONG: g *= 1-NHUONG[kieu]*noi[i0:i0+n]
        if to_han(l): g *= 10**(5.5/20)
        elif lui is not None and kieu in ('nhac', 'nen', 'dong_co'): g *= 1-lui[i0:i0+n]
        b *= g[:, None]
        if 'p' in l: c = (_theo_mau(l['p'], i0, n)+1)*(math.pi/4); b[:, 0] *= np.cos(c)*2**.5; b[:, 1] *= np.sin(c)*2**.5
        ra[i0:i0+n] += b
    m = min(N, int(.12*HZ)); ra[N-m:] *= np.linspace(1, 0, m, dtype='f4')[:, None]
    # chống vỡ: nhìn trước, hạ êm quanh chỗ quá to
    TRAN = .89; g = TRAN/np.maximum(np.abs(ra).max(1), TRAN)
    if g.min() < 1: w = int(.06*HZ); ra *= uniform_filter1d(minimum_filter1d(g, w+1), w+1)[:, None].astype('f4')
    A.ghi_wav(tep, np.clip(ra, -TRAN, TRAN), HZ); return tep
