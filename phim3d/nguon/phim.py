"""Bộ công cụ làm phim: ghép bối cảnh + nhân vật, cho chạy, cười, nói, đặt máy quay, render.

    p = Phim('rung', giay=5)                     # 'rung' | 'pho'
    ho = p.them('ho', s=40, lan=1.8, toc_do=14)  # thú trên xe bánh lớn của nó
    bu = p.them('bac_buyt', s=55, lan=-1.8)      # xe biết nói
    p.them(('soi', 'cuu_hoa'), s=70)             # sói ngồi trên xe cứu hỏa
    ho.cam_xuc(1, 'cuoi'); ho.noi(1.5, 'Đường này là của ta!')
    ho.chop(3); ho.dat(2, nhin_x=-.6)
    p.am('coi_xe', 2, nv=bu); p.nhac('nhac_vui')      # tiếng động, nhạc: xem phần ÂM THANH cuối tệp
    p.may_theo(ho, lech=(3.5, -7, 1.8), tieu_cu=32)
    p.chuyen(3, 'tron')                          # chỗ cắt máy ở giây 3 đổi bằng hiệu ứng, xem chuyen_canh.py
    p.xuat('canh_01')
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import inspect, json, random, unicodedata, subprocess, shutil, zlib, hashlib, re, chung, kho_dem, do_vat as dv      # kho đồ vật, hình ảnh của người dùng
import bu_sang, chuyen_canh, hieu_ung, lai_xe, thoi_tiet, may_quay as mq      # hàm may_quay của chung vẫn giữ tên cũ

THU_TEN = ('ho', 'soi', 'te', 'sau')
CAM_XUC = {   # may, cuoi, nham_mat
    'thuong': (-.15, .3, 0), 'cuoi': (.2, 1, .12), 'nham_hiem': (-1, .8, .08), 'gian': (-1, -.7, .0),
    'buon': (.55, -1, .3), 'ngac_nhien': (1, .1, 0), 'so': (.9, -.7, 0), 'ngu': (.2, .1, .85)}
MIENG_PHU = {'ngac_nhien': dict(tron=1., ham=.4, cuoi=-.5)}      # nét mặt kèm miệng há một lát rồi khép, chỉ khi không đang nói; cuoi: cộng thêm cho thú, thu khoé miệng lại
# khẩu hình theo nguyên âm: (há hàm, tròn môi)
NGUYEN_AM = dict(a=(.75, 0), e=(.45, 0), i=(.22, 0), y=(.22, 0), o=(.50, .75), u=(.25, 1.))


KHUNG_GIAY = 24
TI_LE = 16/9             # rộng chia cao của khung phim (dọc 9/16, vuông 1): chay_canh.py đặt trước khi chạy tao()
THU_MUC_CANH = None      # ve.py đặt: thư mục chứa canh.py, để tìm file tiếng theo đường dẫn tương đối
CHAY = ('quang_duong', 'lai', 'nhun', 'nghieng', 'chui')   # nút do máy tự tính khi xe chạy


def render(tep, *a, **k):
    """Blender coi { } trong đường dẫn là biến, nên nhân đôi để thư mục nào cũng ghi được."""
    with bu_sang.bat(len(a) > 3 or k.get('tu') is not None): chung.render(str(tep).replace('{', '{{').replace('}', '}}'), *a, **k)


DA_NHAC = []      # mọi câu đã nhắc; chay_canh gom vào lời nhắc của cảnh để người viết cảnh đọc được
def canh_bao(loi): DA_NHAC.append(str(loi)); print('CẢNH BÁO:', loi, file=sys.stderr, flush=True)
def muot01(k): k = min(1., max(0., k)); return k*k*(3-2*k)


_DAU = ',.!?…:;、。！？'
def _tieng_cua(loi):
    """Lời -> từng tiếng để khớp miệng. Chữ Latinh thì mỗi từ một tiếng như cũ. Nhật, Trung, Hàn mỗi chữ một tiếng; Thái, Lào, Khmer, Nga, Ả Rập, Hindi... chừng ba chữ cái một tiếng, vì nhiều thứ viết liền không dấu cách. Sửa thì sửa cả giayNoi trong app/kho.mjs."""
    la = lambda c: unicodedata.category(c)[0] == 'L' and ord(c) >= 0x370 and not 0x1E00 <= ord(c) < 0x1F00; ra = []
    for tu in loi.split():
        if not any(map(la, tu)): ra.append(tu); continue
        for m in re.findall(f'[^{_DAU}]+[{_DAU}]*|[{_DAU}]+', tu):
            chu = [c for c in m if la(c)]
            if not chu: ra.append(m); continue
            ra += [('ma', 'mo', 'me')[i % 3] for i in range(len(chu) if 0x3040 <= ord(chu[0]) < 0xE000 else -(-len(chu)//3))]
            if m[-1] in _DAU: ra[-1] += '.'
    return ra


def _so(x, ten):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return float(x)


def _moc(ds):
    """Sắp theo thời gian; hai mốc cùng giây thì mốc ghi sau thắng."""
    d = {}
    for t, v in ds: d[t] = v
    return sorted(d.items())


_MAU = {}


def _mau_san():
    """Bối cảnh, nhân vật mẫu trong tuy_chon_*.json, mã mau_..., cùng dạng với món tự tạo."""
    if not _MAU:
        for nhom, tep in (('nhan_vat', 'tuy_chon_nv.json'), ('boi_canh', 'tuy_chon_bc.json')):
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), tep), encoding='utf-8') as f: bang = json.load(f)
            _MAU.update({m['ma']: dict(m, nhom=nhom, loai=loai) for loai, l in bang['loai'].items() for m in l['mau_san']})
    return _MAU


def _mon_rieng():
    """Món mẫu và món người dùng tự tạo. App chép công thức các món phim dùng vào tu_tao.json cạnh canh.py; bản chép đó thắng mẫu hiện tại."""
    for g in (os.getcwd(), THU_MUC_CANH):
        f = g and os.path.join(g, 'tu_tao.json')
        if f and os.path.isfile(f):
            with open(f, encoding='utf-8') as t: return {**_mau_san(), **json.load(t)}
    return _mau_san()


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
        except Exception: raise RuntimeError('không tìm thấy ffmpeg, hãy mở Cài đặt trong app rồi bấm Cài phần còn thiếu')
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


class NhanVat(hieu_ung.CuaNhanVat, lai_xe.CuaXe):
    """Thú trên xe, hoặc xe biết nói. _xe=True ở mọi hàm nét mặt: mặt của xe thay vì mặt thú ngồi trên."""
    lan_max = None      # quái vật rộng: chỉ được lệch tim đường chừng này để không đâm cây, đèn hai bên
    def __init__(s, phim, xe, thu, s0, lan, toc_do):
        s.p, s.xe, s.thu, s.s0, s.lan, s.toc_do = phim, xe, thu, s0, lan, toc_do
        s.mat = thu or xe; s.xe_cam = False      # xe_cam: xe bánh lớn của thú, không có mặt
        s.moc_toc = [(0., toc_do)]; s.moc_lan = [(0., lan)]
        s.nut = {}; s.mieng_phu = {}; s.nhay_mat, s.tu_chop = {}, {}; s.loi = {}; s._bao = False; s._kt = None; s._bat_dau_hd()      # theo root: nút, nháy mắt, lời nói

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

    def _ep_lan(s, lan):
        """Quái vật to choán gần hết lòng đường: đưa về gần tim đường cho vừa."""
        m = s.lan_max
        if m is None or abs(lan) <= m+.01: return lan
        if abs(lan) > m+.3:
            K = s._do(); ben = f'Xe thường muốn đứng cạnh hoặc đi qua thì để quái vật làn {-m:.1f}, xe kia làn 3' if m > 1.6 else 'Không xe nào đứng cạnh được: cho xe khác đứng trước hoặc sau quái vật'
            canh_bao(f"{s.ten} rộng {K['hi'][0]-K['lo'][0]:.1f} m, ở làn {lan:g} thì đâm vào cây, đèn bên đường nên app đưa về làn {math.copysign(m, lan):.1f}. {ben}, hoặc thu nhỏ bằng co=.5")
        return math.copysign(m, lan)

    def doi_lan(s, t, lan, trong=None):
        """Đúng giây t ở làn lan (đi dần từ mốc trước); có trong: bắt đầu ở giây t, xong sau trong giây."""
        t, lan = _so(t, 'thời điểm'), s._ep_lan(s.p._lan(lan))
        if trong: s.moc_lan += [(t, s._lan(t)), (t+trong, lan)]; s.lan_cham.append((len(s.moc_lan)-1, t, trong))
        else: s.moc_lan.append((t, lan))

    def cam_xuc(s, t, ten, trong=.3, _xe=False):
        if ten not in CAM_XUC: raise ValueError(f"không có cảm xúc '{ten}', chọn một trong: {', '.join(CAM_XUC)}")
        o = s._mat(_xe); t = _so(t, 'thời điểm'); s.mat_doi.append((t, ten))
        for k, v in zip(('may', 'cuoi', 'nham_mat'), CAM_XUC[ten]): s._nut(o, k).them(t, v, trong)
        s.mieng_phu.setdefault(o.name, []).append((t, ten, trong))
        for k in MIENG_PHU.get(ten, ()): s._nut(o, k)

    def chop(s, t, _xe=False):
        """Chớp mắt một cái, chồng lên cảm xúc đang có."""
        o = s._mat(_xe); s._nut(o, 'nham_mat'); s.nhay_mat.setdefault(o.name, []).append(_so(t, 'thời điểm'))

    def _them_loi(s, o, t, den, ham, tron):
        s._nut(o, 'ham'); s._nut(o, 'tron')
        s.loi.setdefault(o.name, []).append((t, den, *(tuple(np.array(_moc(q)).T) for q in (ham, tron))))

    def noi(s, t, loi, toc=4.6, luc=1., _xe=False):
        """Khớp miệng theo từng tiếng của lời thoại tiếng Việt, hoặc tiếng Anh khi phim nói tiếng Anh; giọng đọc bật thì nói ra tiếng. Trả về thời điểm nói xong."""
        o = s._mat(_xe); t = t0 = _so(t, 'thời điểm'); H, T = [(t, 0.)], [(t, 0.)]
        for tu in s.p._tieng_cau(str(loi)):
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

    def _mieng_phu(s, o, k, t):
        """Phần miệng của nét mặt lúc t: há ra, giữ khoảng một giây rồi khép, sớm hơn nếu đổi nét; nhường lời đang nói."""
        ds, v = sorted(s.mieng_phu.get(o.name, ()), key=lambda x: x[0]), 0.
        for i, (a, ten, trong) in enumerate(ds):
            if ten not in MIENG_PHU or t < a: continue
            het = min([a+trong+1., *(b for b, sau, _ in ds[i+1:] if sau not in MIENG_PHU)])
            v = max(v, muot01((t-a)/max(trong, .001))*muot01((het+.45-t)/.45))
        return v and v*MIENG_PHU['ngac_nhien'][k]*max(0., min([1., *(max((l[0]-t)/.12, (t-l[1])/.2) for l in s.loi.get(o.name, ()))]))

    def _gia_tri(s, o, k, d, t):
        v = d.tai(t)
        if k == 'nham_mat':
            for a in (*s.nhay_mat.get(o.name, ()), *s.tu_chop.get(o.name, ())):
                x = t-a
                if 0 <= x <= .21: v = max(v, v+(1-v)*(x/.08 if x < .08 else (.21-x)/.13))
        if k in ('ham', 'tron'):       # đang nói thì miệng theo lời; hai câu chồng nhau thì câu bắt đầu sau thắng
            q = [l for l in s.loi.get(o.name, ()) if l[0] <= t < l[1]]
            if q: q = max(q, key=lambda l: l[0]); v = float(np.interp(t, *q[2 if k == 'ham' else 3]))
            elif not d.viec: v = max(v, s._mieng_phu(o, k, t))      # người viết cảnh tự đặt miệng thì theo họ
        if k == 'cuoi' and o is s.thu: v += s._mieng_phu(o, k, t)
        if k not in CHAY:
            u = o.id_properties_ui(k).as_dict(); v = min(u.get('max', 1), max(u.get('min', -1), v))
        return v

    def _tien(s, t):
        """Mét bánh xe lăn tới giây t: tích phân đúng của tốc độ nội suy tuyến tính, chưa kể hãm lúc hết đường."""
        q = 0.; m = _moc(s.moc_toc)+[(1e9, None)]
        for (a, va), (b, vb) in zip(m, m[1:]):
            if b <= 0: continue
            vb = va if vb is None else vb; g = (vb-va)/(b-a); c, e = max(a, 0), min(b, t)
            if e <= c: break
            q += (e-c)*(va+g*((c+e)/2-a))
        return s._quang(t, q)

    def _s(s, t):
        """Quãng đường dọc đường chính tại giây t; gần hết đường thì hãm êm."""
        if s.viec_lai: return s._s_lai(t)
        q = s._tien(t)
        for dau, het in ((1, s.p.dai-4-s.s0), (-1, s.s0)):
            E = min(25., max(het/2, .01)); du = q*dau-(het-E)      # E: quãng hãm
            if q*dau > 0 and du > 0:
                q = dau*(het-E*math.exp(-du/E))
                if not s._bao: s._bao = True; canh_bao(f'{s.ten} đi hết đường ở khoảng giây {t:.1f}, xe tự dừng lại (đường dài {s.p.dai:.0f} m)')
        return q

    def _lan(s, t):
        if s.viec_lai: return s._lan_lai(t) if s.lan_max is None else max(-s.lan_max, min(s.lan_max, s._lan_lai(t)))
        m = _moc(s.moc_lan); tr = m[0]; g = s.p.gio      # quay chậm thì sang làn cũng chậm theo
        for q in m:
            if q[0] > t: return tr[1]+(q[1]-tr[1])*muot01((g(t)-g(tr[0]))/(g(q[0])-g(tr[0]))) if q[0] > tr[0] else q[1]
            tr = q
        return tr[1]

    def _vi_tri(s, t):
        if s.viec_lai: return s._cho_dung(t)
        q = s._s(t); d = s._lan(t)+s._ghe_ngang(t)
        P, h = s.p.duong(s.s0+q); P1, _ = s.p.duong(s.s0+q+1.5); P0, _ = s.p.duong(s.s0+q-1.5)
        ngang = Vector((math.cos(h), math.sin(h), 0))
        return P+ngang*d, h, -math.atan2(P1.z-P0.z, 3.), q

    @property
    def cao(s):
        """Bề cao từ mặt đường tới đỉnh, đo từ lưới thật; cùng lúc đo khuôn mặt nhô ra trước bao xa."""
        if not hasattr(s, '_cao'):
            chung.cap_nhat(s.p.cot); goc = s.xe.matrix_world.inverted()
            hop = lambda ds: [goc @ o.matrix_world @ Vector(c) for o in ds if o.type == 'MESH' and len(o.data.vertices) and 'co_nguoi' not in o for c in o.bound_box]
            s._cao = max((v.z for v in hop(s.xe.children_recursive)), default=2.); s._truoc = -.75*min((v.y for v in hop([s.mat, *s.mat.children_recursive])), default=-1.5)
        return s._cao

    def diem_mat(s, t):
        """Giữa khuôn mặt (mắt và miệng) ở giây t, đủ đúng để ngắm máy."""
        q = [P for P, _ in s.khuon_mat(t)]; return Vector([(min(c)+max(c))/2 for c in zip(*q)])

    def khuon_mat(s, t):
        """Các chỗ phải thấy của khuôn mặt ở giây t: [(điểm, bán kính)], hai mắt trước rồi tới các điểm rải trên miệng."""
        if not hasattr(s, '_mat_goc'):
            chung.cap_nhat(s.p.cot); goc = s.xe.matrix_world.inverted(); mat, mieng = [], []
            for o in [s.mat, *s.mat.children_recursive]:
                if o.type != 'MESH' or not len(o.data.vertices): continue
                k = o.name.split('.')[0]; hop = [goc @ o.matrix_world @ Vector(c) for c in o.bound_box]; giua = sum(hop, Vector())/8
                if re.search(r'((?<!_dom)_mat|_NHANCAU)_[TP]$', k): mat.append((giua, max((c-giua).length for c in hop)/3**.5))
                elif re.search(r'_(MIENG|rang_tren|rang_duoi)$', k): ds = o.data.vertices; G = goc @ o.matrix_world; mieng += [(G @ ds[i].co, 0.) for i in range(0, len(ds), len(ds)//40+1)]
            if len(mat) < 2: c = s.cao; mat = [(Vector((0, -s._truoc, c*(.66 if s.thu else .42))), c*.2)]      # mặt lạ: ước lượng theo cỡ người
            s._mat_goc = mat+mieng
        P, h, _, _ = s._vi_tri(t); c, n = math.cos(h), math.sin(h); P = P+Vector((0, 0, s._bay(t)))
        return [(P+Vector((v.x*c-v.y*n, v.x*n+v.y*c, v.z)), r) for v, r in s._mat_goc]

    def _huong_toi(s, m, t):
        """Góc từ trước mặt mình tới nhân vật m lúc t, dương là bên phải như nút nhin_x; None khi quá xa."""
        P, h, _, _ = s._vi_tri(t); D = m._vi_tri(t)[0]-P; x, y = D.x*math.cos(h)+D.y*math.sin(h), D.x*math.sin(h)-D.y*math.cos(h)
        return None if D.length > 30 else math.atan2(x, y)

    def _tu_song(s, o, n):
        """Cho khuôn mặt o tự sống ở n khung kể từ khung -1: chớp mắt, liếc, đầu gật theo lời nói và quán tính, đuôi vẫy khi vui.
        Nút nào cảnh đã đặt thì để nguyên theo cảnh. Trả về [(nút, giá trị từng khung)]; chớp mắt ghi vào tu_chop."""
        q = random.Random(zlib.crc32(o.name.encode())); pha = q.uniform(0, 6); T = np.arange(-1, n-1)/KHUNG_GIAY; het = T[-1]
        viet = {k for (ten, k), (_, _, d) in s.nut.items() if ten == o.name and d.viec}
        def em(x, k): w = np.hanning(2*k+3)[1:-1]; return np.convolve(np.pad(x, k, 'edge'), w/w.sum(), 'valid')
        def da_dat(k): return np.array([s.nut[o.name, k][2].tai(t) for t in T]) if k in viet else np.full(n, float(o[k]))
        nham = da_dat('nham_mat'); ngu = em((nham > .6).astype(float), 6)
        # chớp mắt: vài giây một cái, đôi khi hai cái liền; tránh lúc cảnh đã cho chớp, lúc vừa đổi nét mặt
        s._nut(o, 'nham_mat'); ds = s.tu_chop[o.name] = []; ban = [(a-.6, a+.8) for a in s.nhay_mat.get(o.name, ())]+[(a-.3, a+(1.3 if ten == 'ngac_nhien' else .4)) for a, ten in s.mat_doi]; t = q.uniform(.9, 2.6)
        while t < het:
            for a in (t, t+.3)[:1+(q.random() < .18)]:
                if nham[min(n-1, int(a*KHUNG_GIAY)+1)] < .5 and not any(x < a < y for x, y in ban): ds.append(a)
            t += q.uniform(2.2, 4.6)
        # mắt: nhìn thẳng là chính, thỉnh thoảng liếc; có người khác nói thì nhìn về phía người đó
        x, z = np.zeros(n), np.zeros(n); t = q.uniform(.4, 1.2)
        while t < het:
            dai = q.uniform(.6, 1.5); g = (T >= t) & (T < t+dai); x[g], z[g] = q.choice((-1, 1))*q.uniform(.25, .55), q.uniform(-.2, .3); t += dai+q.uniform(.8, 2.4)
        noi, ham = np.zeros(n), np.zeros(n)
        for a, b, H, _ in sorted(s.loi.get(o.name, ()), key=lambda l: l[0]): g = (T >= a) & (T < b); noi[g] = 1; ham[g] = np.interp(T[g], *H)
        x[noi > 0] *= .4
        for m in s.p.nv:
            ben = 0      # người nói ở phía sau thì ngoái một bên và giữ bên đó, đường hơi cong cũng không đảo mắt qua lại
            for a, b, *_ in sorted((l for ds_ in m.loi.values() for l in ds_), key=lambda l: l[0]) if m is not s else ():
                for i in np.flatnonzero((T >= a+.12) & (T < b+.2) & (noi == 0)):
                    k = s._huong_toi(m, T[i])
                    if k is None: continue
                    if not ben or abs(k) < 2: ben = 1 if k > 0 else -1
                    x[i], z[i] = .85*ben*min(1., abs(k)), 0.
        tu_nhin = not viet & {'nhin_x', 'nhin_z'}
        if not tu_nhin: x = da_dat('nhin_x')
        # đầu: hất nhẹ theo từng tiếng nói, chúi khi phanh, ngả khi vọt lên, xoay theo mắt chậm hơn mắt; ngủ thì gục xuống
        S = np.array([s._q(max(0., t)) for t in T]); v = np.gradient(S)*KHUNG_GIAY; v[:3] = v[3]; gia = em(np.gradient(v)*KHUNG_GIAY, 3)
        gat = np.clip(-.045*gia, -.45, .45)-.40*em(ham, 2)+.14*em(noi, 5)+.05*np.sin(T*1.7+pha)
        ra = dict(dau_gat=gat*(1-.7*ngu)+ngu*(.35+.12*np.sin(T*1.5)), dau_xoay=(.42*em(x, 5)+.10*em(noi, 5)*np.sin(T*2.3+pha)+.05*np.sin(T*.9+2*pha))*(1-ngu),
                  dau_nghieng=.07*np.sin(T*1.1+3*pha)+.12*em(noi, 6)*np.sin(T*1.6+pha), duoi_vay=.5*em((da_dat('cuoi') > .7).astype(float), 5)*np.sin(T*11))
        if tu_nhin: ra |= dict(nhin_x=em(x, 1)*(1-ngu), nhin_z=em(z, 1)*(1-ngu))
        ra = [(k, np.clip(w, -1, 1)) for k, w in ra.items() if k in o and k not in viet]
        return ra+([('cua', np.maximum(T, 0)*.45)] if 'cua' in o and 'cua' not in viet else [])      # lưỡi cưa của Buýt Ác Mộng quay đều, đủ chậm để mắt còn thấy răng cưa

    def _chay(s, giay):
        x = s.xe; hat = zlib.crc32(x.name.encode()) % 97    # không dùng hash(): mỗi lần chạy một khác
        truoc = None; them = {k: d for o, k, d in s.nut.values() if o == x and k in CHAY}
        T = lambda k, t: them[k].tai(t) if k in them else 0.
        tu = [(o, k, w) for o in ([s.mat] if s.xe_cam or not s.thu else [s.thu, x]) for k, w in s._tu_song(o, round(giay*24)+3)]
        for f in range(-1, round(giay*24)+2):
            t = f/24; P, h, doc, q = s._vi_tri(t); P2, h2, _, q2 = s._vi_tri(t+.15)
            if truoc is not None: h += 2*math.pi*round((truoc-h)/(2*math.pi))
            truoc = h; dh = math.remainder(h2-h, 2*math.pi); v = (q2-q)/.15
            ng = s._ghe_ngang(t+.15)-s._ghe_ngang(t) if s.viec_hd else 0.; di = Vector((P2.x-P.x-math.cos(h)*ng, P2.y-P.y-math.sin(h)*ng)); lech = 0
            if s.viec_lai: lech = s._lech_mui(t, di, h, q2-q)
            elif di.length > .05 and q2 > q: lech = max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h, 2*math.pi)))
            z = P.z; P, x.rotation_euler, co, hd, khong, lan = s._tu_the(t, P, (doc, 0, h+lech), v); x.location, x.scale = P, co
            s.vet.append(dict(P=P, h=x.rotation_euler.z, h0=h+lech, v=v, khong=khong, lan=q+lan, nhac=P.z-z, z0=z, M=np.array(x.matrix_basis)))
            for k in ('location', 'rotation_euler', *(['scale'] if s.viec_hd or s.doc else [])): x.keyframe_insert(k, frame=f+1)
            s._k(x, 'quang_duong', t, q+lan)
            s._k(x, 'lai', t, max(-.5, min(.5, dh/(max(q2-q, .3) if q2 >= q or not s.viec_lai else min(q2-q, -.3))*3.2+lech*.6+hd['lai']))+T('lai', t))
            r = min((abs(v) if s.viec_lai else v)/14, 1.3)*(1-khong)
            s._k(x, 'nhun', t, r*(.022*math.sin(q*1.9+hat)+.014*math.sin(q*4.3+hat*2))+.003*math.sin(t*24+hat)+T('nhun', t)+hd['nhun'])
            s._k(x, 'nghieng', t, r*(.018*math.sin(q*1.3+hat))+max(-.12, min(.12, dh/.15*v*.012))+T('nghieng', t)+hd['nghieng'])
            v3 = (s._q(t+.3)-q2)/.15
            s._k(x, 'chui', t, r*.012*math.sin(q*1.7+hat*3)+max(-.09, min(.09, -(v3-v)*.05))+T('chui', t)+hd['chui'])
            for o, k, d in s.nut.values():
                if k not in CHAY: s._k(o, k, t, s._gia_tri(o, k, d, t))
            for o, k, w in tu: s._k(o, k, t, w[f+1])


# ───────────────────────── ÂM THANH: lệnh cho cảnh, ghi lại thành kế hoạch rồi mới trộn ─────────────────────────
NHANH_NHAT = 1.4        # giọng đọc được phép nhanh hơn bình thường tới mức này
MAY_XE = dict(dom_dom='xe_may', lam_lam='xe_may', gio='xe_con', xe_may='xe_may', canh_sat='xe_con')      # còn lại là xe to, máy trầm
MAY_CHON = dict(dong_co=None, dong_co_to='xe_to', xe_may='xe_may')      # tên âm -> kiểu máy; None: theo loại xe của nhân vật


def _am_thanh():
    try: import am_thanh
    except ImportError as e: raise RuntimeError(f'thiếu bộ tạo âm thanh ({e}), hãy mở Cài đặt trong app rồi bấm Cài phần còn thiếu')
    return am_thanh


class _AmThanh:
    """Phần âm thanh của Phim. Cảnh gọi am, nen, nhac, tao_am, tu_dong; app gọi khop_loi, ke_hoach_am, lam_tieng."""
    def _bat_dau_am(s, boi_canh):
        d = s._cd = _doc_am_thanh(); m = d.get('mon')
        s._mon = {str(k): v for k, v in m.items() if isinstance(v, dict)} if isinstance(m, dict) else {}
        s._lop, s._tao, s._loi, s._may_q, s._cat_may, s._hat = [], {}, [], {}, [], []      # _hat: các quãng đang hát có nhạc đệm, nhạc nền khác im đi
        s._tu = dict.fromkeys(('dong_co', 'phanh', 'vut', 'nen'), d.get('tu_dong') is True)
        s._anh = d.get('ngon_ngu') == 'en'      # phim nói tiếng Anh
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
        ten, tu, to = s._ten_am(ten), _so(tu, 'thời điểm'), _so(to, 'to'); mo = den is None; den = s.giay if mo else _so(den, 'den')
        if nv is not None and nv not in s.nv: raise ValueError('nv phải là nhân vật do p.them(...) trả về')
        if len(s._lop) >= 150: raise ValueError('quá nhiều âm thanh trong một cảnh (tối đa 150)')
        if not 0 <= tu < s.giay or den <= tu: s._nhac_loi(f"âm '{ten}' đặt ở giây {tu:g} nằm ngoài phim nên không nghe thấy"); return
        s._lop.append(dict(kieu=kieu, ten=ten, t=tu, den=min(den, s.giay), mo=mo, to=min(2., max(0., to)), nv=nv, **k))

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
    def _tieng_cau(s, loi):
        """Các tiếng của một câu để khớp miệng và ước giờ nói. Phim tiếng Anh thì một từ có thể nhiều tiếng; câu người dùng gõ tiếng Việt vẫn tính như tiếng Việt."""
        if not s._anh: return _tieng_cua(loi)
        import giong_noi as G; return _tieng_cua(loi) if G.cau_viet(loi) else [t for tu in loi.split() for t in G.tieng_anh(tu)]

    def _co_giong(s):
        if s._giong is None:
            s._giong = False
            if s._cd.get('giong') is True:
                try: import giong_noi; s._giong = giong_noi if giong_noi.co_giong(*(['en'] if s._anh else [])) else False
                except ImportError: pass
                if not s._giong: s._nhac_loi(f'chưa có bộ giọng đọc{" tiếng Anh" if s._anh else ""} trên máy nên lời thoại chỉ mấp máy miệng, không ra tiếng')
        return s._giong

    def _doc_cau(s, v):
        """Đọc câu v với tốc độ v['toc'], cất cạnh canh.py, cập nhật độ dài và khẩu hình."""
        d = os.path.join(os.getcwd(), 'giong_doc'); os.makedirs(d, exist_ok=True)
        anh = ['en'] if s._anh and not s._giong.cau_viet(v['chu']) else []
        khoa = hashlib.sha256(json.dumps([v['chu'], v['giong'], round(v['toc'], 3), *anh], ensure_ascii=False).encode()).hexdigest()[:16]
        tep = os.path.join(d, f'noi_{khoa}.wav')
        s._giong.noi(v['chu'], giong=v['giong'], toc=round(v['toc'], 3), ra=tep, **({'ngon_ngu': 'en'} if anh else {}))
        a = _doc_tep(tep).mean(1); e = np.abs(a); co = np.flatnonzero(e > max(e.max()*.02, 1e-4))
        if not len(co): raise ValueError('giọng đọc không ra tiếng')
        # bỏ khoảng lặng hai đầu để miệng mở đúng giây t và câu sau không phải chờ
        v['bo'] = max(0., co[0]/HZ-.02); v['dai'] = min(len(a)/HZ, co[-1]/HZ+.06)-v['bo']; v['tep'] = tep
        b = a[int(v['bo']*HZ):int((v['bo']+v['dai'])*HZ)]; b = b[:len(b)//2*2].reshape(-1, 2).mean(1)*32767
        t, dai = v['t'], v['dai']; H = [(t+i/KHUNG_GIAY, x*.8*v['luc']) for i, x in enumerate(_do_mieng(b))] if len(b) >= 1000 else [(t, 0.)]
        k = dai/v['uoc']; T = [(t+(x-t)*k, y) for x, y in v['tron'] if x-t <= v['uoc']]
        v['o_loi'][v['i_loi']] = (t, t+dai+.05, *(tuple(np.array(_moc(q)).T) for q in (H+[(t+dai+.05, 0.)], T+[(t+dai+.05, 0.)])))

    def _giong_cua(s, nv, o=None):
        """Giọng của nhân vật. o là thân xe thì lấy giọng xe."""
        if getattr(nv, 'la_nguoi', False): return s._giong_dv(nv)
        ma = nv.ma[1] if o is nv.xe or not nv.ma[0] else nv.ma[0]; return s.rieng.get(ma, ma)          # nhân vật tự tạo: đưa cả công thức, bộ giọng tự chọn giọng hợp

    def _giong_dv(s, nv):
        import giong_noi; return giong_noi.giong_hop(getattr(nv.t, 'ct', None), nv.ma)

    def _noi_ra_tieng(s, nv, o, t, chu, uoc, luc, tron):
        if not (s._giong.chuan_chu_anh if s._anh else s._giong.chuan_chu)(chu): return None      # "..." hay dấu câu trơ trọi: nhân vật im lặng, không có gì để đọc
        giong = s._giong_cua(nv, o)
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
        q = np.array([nv._q(f/KHUNG_GIAY) for f in range(-1, len(may)+1)]); v = np.abs(q[2:]-q[:-2])*KHUNG_GIAY/2; v[0] = abs(q[2]-q[1])*KHUNG_GIAY      # trước giây 0 xe chưa chạy
        gan = np.zeros(len(d)); cung = np.array([a[0] == b[0] for a, b in zip(may, may[1:])]); gan[1:] = np.where(cung, d[1:]-d[:-1], 0)*KHUNG_GIAY
        return d, lech, v, gan

    # ── kế hoạch âm: chỉ là số liệu, trộn lúc nào cũng được mà không phải dựng lại cảnh
    def co_am(s):
        """Cảnh có dùng tiếng do app làm: tiếng động, nhạc, giọng đọc, tiếng tự động."""
        return bool(s._lop or any('chu' in v for v in s._loi) or any(s._tu.values()))

    def ke_hoach_am(s, ep=False):
        """None: cảnh không dùng gì mới, giữ nguyên p.tieng như trước. ep: vẫn lập, để ghép với các đoạn khác."""
        loi = [v for v in s._loi if 'chu' in v]
        if not (ep or s.co_am()): return None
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
            if 'co_xe' in nv.xe: k = min(1., max(.72, 1-.17*(nv.cao/3.-1))); r = r*k; l['g'] = tron(np.array(l['g'])*(1.5-.5*k))      # xe càng to máy càng trầm, càng vang
            l['r'] = tron(r)
        for l in [*s._lop, *s._them_tu_dong(may, cho)]:
            l = dict(l); nv = l.pop('nv', None)
            if nv is not None: vi_tri(l, nv)
            if l['kieu'] == 'dong_co': may_no(l, nv); l['ai'] = nv.ten      # chương sau của phim dài nhận ra cùng một xe thì tiếng máy chạy liền
            ra.append(l)
        for t, w in s.tieng:
            v = next((x for x in s._loi if x.get('tep') == w and 'chu' not in x and max(0., x['t']) == t), None); l = dict(kieu='noi', tep=w, t=t, to=1.)
            if v: vi_tri(l, v['nv'], True); l['den'] = t+v['dai']
            ra.append(l)
        for v in loi:
            l = dict(kieu='noi', t=v['t'], den=v['t']+v['dai'], bo=v['bo'], to=min(1.3, max(.6, .4+.6*v['luc'])), tep=v['tep']); vi_tri(l, v['nv'], True); ra.append(l)
        return dict(phien_ban=1, giay=s.so_khung/KHUNG_GIAY, hat=[list(x) for x in s._hat], lop=ra, tao=s._tao, mon={k: os.path.basename(str(v.get('tep') or k+'.wav')) for k, v in s._mon.items()}, ten={k: str(v.get('ten') or k) for k, v in s._mon.items()})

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
            if s._tu['dong_co'] and v.max() > .3 and not (getattr(nv, 'chuyen_xe', None) or s._kieu_xe(nv) == 'xe_dap') and not any(l['nv'] is nv and l['kieu'] == 'dong_co' for l in s._lop):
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
                        ra.append(dict(kieu='am', ten='vut_qua', t=f/KHUNG_GIAY, den=s.giay, to=float(min(1., .35+v[f]*.03)), toc=1., lap=False, dinh=True, mo=True, nv=nv)); break
        if s._tu['phanh'] and any(getattr(nv, 'viec_lai', ()) for nv in s.nv): import do_roi; ra += do_roi.am_tu_dong(s, CO, gan)
        ra += s._am_phao(CO, gan)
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


class Phim(_AmThanh, mq.MayQuay, hieu_ung.CuaPhim, thoi_tiet.CuaPhim):
    def __init__(s, boi_canh, giay=4):
        s.giay = _so(giay, 'giay')
        if not .1 <= s.giay <= 300: raise ValueError('giay phải từ 0.1 đến 300')
        canh_moi(); s._xong = False; s.nv = []; s.may = []; s.tieng = []; s._bat_dau_am(boi_canh); s._bat_dau_may(); s.cu = []; s.ct = []; s.ke = None; s._tk = None; s._dau_duoi = s._le = 0; s.ghi_ke = []; s._khung_vua = []
        c = bo_suu_tap('BOI_CANH'); s.rieng = _mon_rieng(); bc = s.rieng.get(boi_canh) if isinstance(boi_canh, str) else None
        if bc and bc.get('nhom') == 'boi_canh': b = None
        elif boi_canh == 'phong': import phong as b      # nền trơn để chụp ảnh nhân vật
        elif boi_canh == 'rung': import duong_rung as b
        elif boi_canh == 'pho': import thanh_pho as b
        elif hasattr(boi_canh, 'dung'): b = boi_canh
        else: raise ValueError(f"không có bối cảnh {boi_canh!r}; chọn 'rung', 'pho' hoặc: {', '.join(k for k, m in s.rieng.items() if m.get('nhom') == 'boi_canh')}")
        if b is None:
            import tu_tao_bc; g = tu_tao_bc.dung(bc, c)
        else: g = kho_dem.boi_canh(b, c)
        s.loai = bc['loai'] if b is None else boi_canh if boi_canh in ('rung', 'pho') else 'rung'
        s._bat_dau_hu(boi_canh, _muc_hieu_ung())
        s.duong, s.dai = g['duong'], float(g.get('dai', 220)); s.cot = bo_suu_tap('NHAN_VAT'); s.kho_tn = dv.Kho(s, (os.getcwd(), THU_MUC_CANH))

    def _lan(s, lan):
        lan = _so(lan, 'lan')
        if abs(lan) > 3: canh_bao(f'làn {lan:g} ra ngoài mặt đường, đưa về {math.copysign(3, lan):g}')
        return max(-3., min(3., lan))

    @property
    def so_khung(s): return max(1, round(s.giay*KHUNG_GIAY))

    def them(self, ten, s=40, lan=0., toc_do=12., mat_do=1., nguoc=False, mau=None, co=None):
        """ten: 'ho' (thú trên xe của nó) | 'bac_buyt' (xe sống) | ('soi', 'cuu_hoa') (thú ngồi trên xe sống). nguoc: chạy ngược chiều, s giảm dần. mau: '#rrggbb' sơn lại thân xe.
        co: chỉ cho xe quái vật (quai_...). Mặc định 1 là khổng lồ, gấp 2 đến 3 lần xe thường; lời kể nói quái vật nhỏ, quái vật con thì co=.4 đến .6."""
        import thu, xe_song, mau_xe
        if mau is not None: mau_xe.doc(mau)
        s, lan, toc_do = _so(s, 's'), self._lan(lan), _so(toc_do, 'toc_do')
        if not 0 <= s <= self.dai-5: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {self.dai-5:.0f}')
        cuoi, xe = ten if isinstance(ten, tuple) else (None, ten); t = None
        rg = {k: m for k, m in self.rieng.items() if m.get('nhom') == 'nhan_vat'}; r_xe, r_cuoi = rg.get(xe), rg.get(cuoi)
        la_thu = lambda k: k in THU_TEN or (k in rg and rg[k]['loai'] == 'thu')
        if (xe not in xe_song.XE and not (r_xe and r_xe['loai'] == 'xe') and (cuoi or not la_thu(xe))) or (cuoi and not la_thu(cuoi)):
            raise ValueError(f"không có nhân vật {ten!r}; thú: {', '.join(THU_TEN)}; xe biết nói: {', '.join(xe_song.XE)}" + f"; mẫu và tự tạo: {', '.join(rg)}")
        if r_xe or r_cuoi: import tu_tao_nv
        if la_thu(xe): x, t = tu_tao_nv.xe_thu(r_xe, self.cot, mat_do) if r_xe else kho_dem.xe_thu(xe, self.cot, mat_do)
        else:
            x = tu_tao_nv.xe(r_xe, self.cot) if r_xe else kho_dem.xe(xe, self.cot)
            if cuoi: t = tu_tao_nv.thu(r_cuoi, self.cot, mat_do) if r_cuoi else kho_dem.thu(cuoi, self.cot, mat_do); thu.gan_ngoi(t, x, next(o for o in x.children_recursive if '_GHE' in o.name))
        if co is not None:
            if 'co_xe' not in x: raise ValueError('co chỉ dùng cho xe quái vật (quai_..., mau_quai_...); xe khác có cỡ cố định')
            co = _so(co, 'co')
            if not .25 <= co <= 1.3: raise ValueError('co phải từ 0.25 đến 1.3')
            if co != 1: import xe_quai_mau; xe_quai_mau.phong_to(x, co)
        n = NhanVat(self, x, t, s, lan, toc_do); n.ten = ' trên '.join(ten) if cuoi else ten; n.ma = (cuoi, xe); n.xe_cam = la_thu(xe); n._dat_lai(nguoc); self.nv.append(n)
        if 'co_xe' in x:
            K = n._do(); nua = float(max(K['hi'][0], -K['lo'][0]))
            if nua > 2.3: n.lan_max = max(0., lai_xe.HAI_BEN.get(self.loai, 5.)-nua); n.lan = n._ep_lan(lan); n.moc_lan = [(0., n.lan)]
        if mau is not None: n._son = (mau, mau_xe.xe_thu(x, mau) if n.xe_cam else mau_xe.xe_noi(x, mau))
        if mau is not None and 'co_xe' in x: import xe_quai_mau; xe_quai_mau.son_lai(x, mau_xe.doc(mau), n._son[1])
        return n

    def dien_vien(self, ma, s=40, ngang=0., quay=0., co=1., ten=None):
        """Nhân vật có tay chân: người, thú, robot... ma: tên trong kho (xem DONG_TAC.md) hoặc công thức dict. quay: độ, 0 nhìn theo chiều đường, 180 quay lại."""
        import kho_nv; return kho_nv.them(self, ma, _so(s, 's'), _so(ngang, 'ngang'), _so(quay, 'quay'), _so(co, 'co'), ten)

    def nhay(self, dieu, ds, t=0., den=None, nhac=None, lech=0.):
        """Diễn viên (một hoặc danh sách) nhảy cùng điệu, đúng nhịp bài nhạc nhac. lech: mỗi người trễ mấy nhịp."""
        import dien_vien; return dien_vien.nhay(self, dieu, ds, t, den, nhac, lech)

    def doi_hinh(self, cac_ma, s, ngang=0., kieu='chu_v', cach=1.7, quay=0.):
        """Xếp nhiều nhân vật thành đội hình quanh mét s. Trả về danh sách diễn viên."""
        import nhay_mua; ds = []; g = math.radians(quay)
        for ma, (x, y, h) in zip(cac_ma, nhay_mua.doi_hinh(len(cac_ma), kieu, _so(cach, 'cach'))): ds.append(self.dien_vien(ma, s=s-(y*math.cos(g)+x*math.sin(g))*1., ngang=ngang+x*math.cos(g)-y*math.sin(g), quay=quay+h))
        return ds

    def hat(self, nv, t, tep=None, loi=None, bai=None, giong=None, den=None, kieu=None):
        """Hát thành bài có giai điệu, nhạc đệm, miệng khớp từng chữ. nv: một nhân vật (người, thú, xe đều được) hoặc danh sách để cùng hát. bai: lời, các câu cách nhau bằng '/'. den: bài phải xong trước giây này.
        kieu: vui, em, ru, soi_dong, bỏ trống thì đoán theo lời. tep: hát nhép theo bài có sẵn thay cho bai. Trả về giây xong; .cau là [(từ, tới, câu)], .nhip đưa cho nhay(nhac=...)."""
        import hat_phim
        return hat_phim.hat(self, nv, t, tep, loi, bai, giong, den, kieu)

    def tuong_tac(self, ten, t, a, b=None, **ts):
        """Động tác làm chung: bat_tay, dap_tay, om, khoac_vai, khieu_vu... a đứng tại chỗ, b tự đi tới. Trả về giây xong."""
        import dien_vien; den = dien_vien.tuong_tac(self, ten, t, a, b, **ts); self.__dict__.setdefault('_gio_tt', []).append((ten, float(t), float(den), [x for x in (a, b) if x is not None])); return den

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

    def may_theo(s, nv, lech=None, nhin=None, tieu_cu=32, tu=0., den=None, lech2=None, rung=None):
        """Máy chạy cùng nhân vật. lech tính theo xe (-Y là phía trước); lech2 = lệch lúc kết thúc để máy trượt dần."""
        nguoi = getattr(nv, 'la_nguoi', False); c = nv._cao if nguoi else 0; lech = lech or ((1.1*c, -2.2*c, .75*c) if nguoi else (3.5, -7, 1.8)); nhin = nhin or ((0, 0, .62*c) if nguoi else (0, -.3, 1.9))      # người nhỏ hơn xe: máy đứng gần theo cỡ người
        if 'co_xe' in nv.xe: lech, lech2, nhin = s._lui_may(nv, lech, lech2, nhin)
        # Rung tay máy 1,2 cm vừa cho máy cách xe 7 m. Cận mặt người ở 1,5 m mà giữ nguyên thì cả khung giật mấy lần mỗi giây, nên gần bao nhiêu bớt bấy nhiêu; quay người thì gần như đứng yên.
        bien = lambda L: rung if rung is not None else .012*min(1., L.length/7.)*(.25 if nguoi else 1.)
        o = s._may('May_theo', tieu_cu); s._tt_may[o.name] = dict(nv=nv, theo=True, tieu_cu=tieu_cu, tu=tu, den=den); viet = den; den = den or s.giay
        def dat(t, het=None):
            k = muot01((t-tu)/max((het or den)-tu, .01))
            L = Vector(lech).lerp(Vector(lech2 or lech), k); P, h, _, _ = nv._vi_tri(t)
            if getattr(nv, 'viec_lai', ()): h = mq.huong_gia(nv, t, tu, den)
            R = lambda v: Vector((v.x*math.cos(h)-v.y*math.sin(h), v.x*math.sin(h)+v.y*math.cos(h), v.z))
            P = P+Vector((0, 0, nv._bay(t))); o.location = P+R(L)+Vector((math.sin(t*23), math.sin(t*19+1), math.sin(t*27+2)))*bien(L)
            nhin_vao(o, P+R(Vector(nhin)))
        return s._dat_may(o, tu, viet, dat, nv, bool(lech2))

    def _lui_may(s, nv, lech, lech2, nhin):
        """Số đo viết cho xe cỡ thường mà gặp quái vật khổng lồ thì máy nằm lọt trong thân xe: tự lùi ra đúng tỉ lệ, ngước theo."""
        K = nv._do(); k = max(1., nv.cao/2.9); can = float(np.hypot(max(-K['lo'][1], K['hi'][1]), K['hi'][0]))+2.5; L = Vector(lech)
        if k < 1.15 or Vector((L.x, L.y)).length >= can: return lech, lech2, nhin
        k = max(k, can/max(Vector((L.x, L.y)).length, .1)*.9); cao = lambda v: (v[0]*k, v[1]*k, max(.5, v[2]*k*.8)); return cao(lech), lech2 and cao(lech2), (nhin[0]*k, nhin[1]*k, nhin[2] if nhin[2] > .4*nv.cao else .5*nv.cao)

    def may_dung(s, vi_tri, nhin, tieu_cu=35, tu=0., den=None):
        """Máy đặt cố định. nhin: toạ độ, hoặc nhân vật thì máy lia theo."""
        o = s._may('May_dung', tieu_cu); s._tt_may[o.name] = dict(nv=nhin if isinstance(nhin, NhanVat) else None, nhin=None if isinstance(nhin, NhanVat) else nhin, tieu_cu=tieu_cu, tu=tu, den=den)
        def dat(t, het=None): o.location = vi_tri; nhin_vao(o, nhin._vi_tri(t)[0]+Vector((0, 0, nhin._bay(t)+(.62*nhin._cao if getattr(nhin, 'la_nguoi', False) else .5*nhin.cao if 'co_xe' in nhin.xe else 1.6))) if isinstance(nhin, NhanVat) else nhin)
        return s._dat_may(o, tu, den, dat, nhin if isinstance(nhin, NhanVat) else None, False)

    def may_khung(s, nv, huong=(3.4, -8.4, 2.), tieu_cu=40, day=.88, t=1., ti_le=16/9):
        """Máy chụp ảnh giới thiệu: đứng yên, nhìn từ phía huong (so với nhân vật, -Y là trước mặt), lùi vừa đủ để cả nhân vật ở giây t
        chiếm đúng phần day của khung hình. Đo bằng lưới thật đã uốn nên vừa với mọi loài, mọi dáng."""
        o = s.may_theo(nv, lech=huong, nhin=(0, 0, 0), tieu_cu=tieu_cu, rung=0); s._khung_vua.append((o, nv, Vector(huong), tieu_cu, day, t, ti_le)); return o

    def _ngam_khung(s):
        sc = bpy.context.scene; cu = sc.frame_current
        for o, nv, huong, tieu_cu, day, t, ti_le in s._khung_vua:
            sc.frame_set(min(s.so_khung, 1+max(0, round(t*KHUNG_GIAY)))); dg = bpy.context.evaluated_depsgraph_get(); P = []
            for q in [nv.xe, *nv.xe.children_recursive]:
                if q.type != 'MESH' or q.hide_render or not len(q.data.vertices): continue
                e = q.evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices)*3, 'f'); m.vertices.foreach_get('co', v); M = np.array(e.matrix_world); P.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); e.to_mesh_clear()
            if not P: continue
            P = np.concatenate(P); h = nv._vi_tri(t)[1]; c, n = math.cos(h), math.sin(h); d = Vector((huong.x*c-huong.y*n, huong.x*n+huong.y*c, huong.z)).normalized(); quat = d.to_track_quat('Z', 'Y'); R = np.array(quat.to_matrix()); q = P@R; sau = -q[:, 2]      # trục máy: x phải, y lên, z ngược hướng nhìn
            tn = 18/tieu_cu*day; td = tn/ti_le; a, b = (q[:, 0]-tn*sau).max(), (-q[:, 0]-tn*sau).max(); e_, f_ = (q[:, 1]-td*sau).max(), (-q[:, 1]-td*sau).max()
            lui = min(-(a+b)/(2*tn), -(e_+f_)/(2*td)); dat = Vector(R @ np.array([(a-b)/2, (e_-f_)/2, -lui]))      # bốn mép khung chạm khung bao, phần thừa chia đều hai bên
            o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; o.location = dat; o.rotation_quaternion = quat
            o.delta_location = (0, 0, 0); o.delta_rotation_quaternion = (1, 0, 0, 0); o.keyframe_insert('location', frame=1); o.keyframe_insert('rotation_quaternion', frame=1)
            for k in [k for k in s._quay if k[0] == o.name]: s._quay[k] = dat.copy(), quat.copy()      # hiệu ứng ghi lại máy từ bảng này
        sc.frame_set(cu); bpy.context.view_layer.update()

    def _dat_may(s, o, tu, den, dat, nv, truot):
        c = dict(o=o, tu=tu, den=den, dat=dat, nv=nv, truot=truot, khung=max(0, round(tu*24)))
        def ghi():      # chờ tới hoan_tat(): lệnh đổi tốc độ, bứt tốc viết sau lệnh máy quay thì máy vẫn theo đúng xe
            for f in range(max(-1, c['khung']-1-s._le), s.so_khung+2+s._dau_duoi): dat(f/24, c.get('het')); s._khoa(o, f)      # giữ máy chạy tới hết phim, không đứng hình nếu hở đoạn
        s._ghi_may.append(ghi); s.cu.append(c); s._cat(o, tu); return o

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
        s._nho_may(o, f, q); s._quay[o.name, f] = o.location.copy(), q
        o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+1); o.keyframe_insert('rotation_quaternion', frame=f+1); o.rotation_mode = 'QUATERNION'

    def _cat(s, o, t):
        ds = bpy.context.scene.timeline_markers; f = 1+max(0, round(t*24))
        for m in [m for m in ds if m.frame == f]: ds.remove(m)      # hai máy cùng giây: máy đặt sau thắng
        m = ds.new(o.name, frame=f); m.camera = o; s._cat_may.append((f-1, o.name))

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

    def _chuan_ke(s):
        """Xếp hiệu ứng vào chỗ cắt máy và chừa phần quay dư, trước khi ghi đường máy. s._tk: chỗ của đoạn trong phim nhiều đoạn."""
        ds, K, tk = s.cu_hien(), s.so_khung, s._tk or {}; i, ra = tk.get('i', 0), tk.get('ra')
        if not ds: raise LoiKe(f"đoạn này chỉ dài {s.giay:g} giây mà không cú máy nào bắt đầu trong khoảng đó: tu, den tính theo giờ của đoạn, cú đầu phải có tu=0")
        cat = [c['khung'] for c in ds]; cat[0] = 0; d = {}
        for t, ct in s.ct:
            f = round(t*KHUNG_GIAY); gan = min([0, *cat[1:], K], key=lambda c: abs(c-f))
            if abs(gan-f) > 8: raise LoiKe(f"p.chuyen({t:g}, ...): không có chỗ cắt máy nào ở giây {t:g}. Đặt đúng 'tu' của một cú máy ({', '.join(f'{c/KHUNG_GIAY:g}' for c in cat[1:]) or 'chưa có cú thứ hai'}), 0 hoặc {s.giay:g}")
            if gan == 0 and i: raise LoiKe("đoạn sau mở bằng hiệu ứng thì ghi vao='...' trong Doan, không gọi p.chuyen(0, ...)")
            if gan == K and ra is not None: raise LoiKe("chuyển sang đoạn sau thì ghi vao='...' trong Doan của đoạn sau, không gọi p.chuyen ở cuối đoạn này")
            d[gan] = ct
        s._dau_duoi = tk.get('duoi', 0); s._le = max([0, *(round(ct.trong*KHUNG_GIAY) for ct in d.values() if ct.k)]); s._cho_ct = cat, d
        for a, b in zip(ds, [*ds[1:], None]):      # cú trượt không ghi den, hoặc ghi muộn hơn chỗ cắt, thì trượt êm tới đúng chỗ cắt, không bị cắt giữa đà
            if a['truot'] and b and (a['den'] is None or a['den'] > b['tu']): a['het'] = b['tu']

    def _lap_ke(s):
        """Kế hoạch từng khung, sau khi đường máy đã có. Trả về ghi chú cho người viết cảnh."""
        ds, (cat, d), tk = s.cu_hien(), s._cho_ct, s._tk or {}
        s.ke, them, ghi = chuyen_canh.lap_ke_hoach(s.so_khung, cat, d, s.loai, lambda fs, c, ct, phu: s.tam_nua(ds[c], fs, ct.tam, phu), tk.get('i', 0), tk.get('vao'), tk.get('ra'), tk.get('K_truoc', 0), s._dau_duoi, tk.get('mau_sau'))
        s._them = [(f+1, c) for f, c in them]; return ghi

    def chieu(s, cu, t, P):
        """Điểm P hiện ở đâu trong hình của cú máy ở giây t: (x, y) từ 0 tới 1, y lên trên, và độ sâu."""
        o = cu['o']; cu['dat'](t, **({'het': cu['het']} if 'het' in cu else {})); q = o.rotation_euler.to_matrix(); v = q.transposed() @ (Vector(P)-o.location); z = -v.z
        if z < .05: return -9., -9., z
        k = o.data.lens/36*max(1., 1/chuyen_canh.TI_LE); return .5+v.x/z*k, .5+v.y/z*k*chuyen_canh.TI_LE, z

    def tam_nua(s, cu, khung, nv=None, phu=True):
        """Tâm lỗ tròn hoặc sao cho nửa hiệu ứng gồm các khung này của một cú: [(x, y, bán kính vừa cả mặt, bán kính vừa hai mắt)], bán kính
        tính theo bề cao hình. Nhân vật chỉ chọn một lần, ở lúc lỗ nhỏ (phu: khung cuối, mở ra: khung đầu); ra khỏi hình thì giữ tâm gần nhất."""
        import cat_may
        def do(n, f):
            q = [(*s.chieu(cu, f/KHUNG_GIAY, P), r) for P, r in n.khuon_mat(f/KHUNG_GIAY)]; k = cu['o'].data.lens/36*max(chuyen_canh.TI_LE, 1.)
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
        if s._tt_troi:
            thoi_tiet.troi_u_am(s)
            if not __import__("thu").BO_LONG: thoi_tiet.dung_blender(s)      # máy vẽ nhanh tự vẽ hạt
        s._xong = True; s.khop_loi(); s._truoc_khi_chay()
        for n in s.nv:
            if isinstance(getattr(n, 'ke', None), list) and n.ke: n._cho, n._kq = (None,), None      # xe đã chốt đường chạy: tìm lại lối đi tránh xe
        __import__('cua_xe').nhip(s)      # cửa mở, đóng theo lúc người đã chốt đường
        # chốt tốc độ, dốc nhảy trước, để máy quay theo đúng xe
        if not s.may: s.dao_dien() if s.nv else s.may_dung(s.ven_duong(10, 2, 2), s.ven_duong(40, 0, 1))
        if s.ct or s._tk: s._chuan_ke()
        for g in s._ghi_may: g()
        s._may_xong()
        if s.ct or s._tk: s.ghi_ke = s._lap_ke()
        for n in s.nv: n._chay(s.giay+s._dau_duoi/KHUNG_GIAY)
        s.kho_tn.don_cho(); s._sau_khi_chay()
        for n in s.nv:
            if getattr(n, 'ke', None): n._soi_chung()
        for x in getattr(s, '_do_roi', ()): import do_roi; do_roi.tung(s, *x)
        if s._khung_vua: s._ngam_khung()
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
        if s.ke: chuyen_canh.Xuong([s.so_khung], [0], lambda i: s, d, rong, cao, mau).xuat(nguyen_ven); s.lam_tieng(thu_muc); ghep(d, d+'_tam.mp4', s.tieng, s.so_khung/KHUNG_GIAY); os.replace(d+'_tam.mp4', d+'.mp4'); return d+'.mp4'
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


class LoiKe(ValueError):
    """Chỗ chuyển cảnh đặt sai: Claude sửa được."""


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
        if boi_canh not in ('rung', 'pho', 'phong') and not hasattr(boi_canh, 'dung') and not (isinstance(boi_canh, str) and _mon_rieng().get(boi_canh, {}).get('nhom') == 'boi_canh'): raise ValueError(f"không có bối cảnh {boi_canh!r} cho đoạn này; chọn 'rung', 'pho' hoặc: {', '.join(k for k, m in _mon_rieng().items() if m.get('nhom') == 'boi_canh')}")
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


# ───────────────────────── bộ trộn âm: không cần cảnh, chỉ cần kế hoạch ─────────────────────────
HZ = 48000
DICH = dict(noi=-16., am=-17., nen=-19., nhac=-12., dong_co=-15.)       # độ to (LUFS) khi to=1; nhạc mặc định to=.3 nên nằm dưới lời nói khoảng 8 dB
TO_HAN = {'tieng_no', 'va_cham', 'sam'}      # tiếng phải nổi hẳn lên: to hơn, và mọi tiếng nền lùi lại nửa giây quanh nó
HAT_LUI = dict(nhac=1., nen=.75, dong_co=.75, am=.45)                 # lúc có người hát: nhạc khác tắt hẳn vì hai bản chồng nhau nghe lạc điệu, tiếng nền và tiếng động lùi cho rõ lời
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


def gop_ke_hoach(ds):
    """[(khung bắt đầu, số khung, kế hoạch âm của đoạn)] -> một kế hoạch cho cả phim, để tiếng nối liền qua chỗ chuyển đoạn."""
    lop, tao, mon, ten, tong = [], {}, {}, {}, ds[-1][0]+ds[-1][1]
    co_nhac = [i for i, (_, _, kh) in enumerate(ds) if any(l['kieu'] == 'nhac' for l in kh['lop'])]
    for i, (dau, so, kh) in enumerate(ds):
        doi = {k: k if k not in tao or tao[k] == ct else f'{k}__{i}' for k, ct in kh['tao'].items()}      # hai đoạn đặt trùng tên cho hai âm khác nhau
        tao.update({doi[k]: ct for k, ct in kh['tao'].items()}); mon.update(kh['mon']); ten.update(kh['ten'])
        for l in kh['lop']:
            if l['t'] >= so/KHUNG_GIAY: continue      # lời đặt quá cuối đoạn: hình không có ai nói thì tiếng cũng không
            l = {**l, 't': l['t']+dau/KHUNG_GIAY}
            if l.get('den') is not None: l['den'] += dau/KHUNG_GIAY
            if l.get('ten') in doi: l['ten'] = doi[l['ten']]
            if l['kieu'] == 'nhac' and l.get('mo'): l['den'] = next((ds[j][0]/KHUNG_GIAY+min(x['t'] for x in ds[j][2]['lop'] if x['kieu'] == 'nhac') for j in co_nhac if j > i), tong/KHUNG_GIAY)      # nhạc không hẹn giờ tắt thì chạy tiếp tới khi đoạn khác đổi nhạc
            if l['kieu'] == 'am' and l.get('mo'): l['den'] = tong/KHUNG_GIAY      # tiếng kêu một lần thì kêu hết tệp, không đứt ở ranh giới đoạn
            for k in ('g', 'p', 'v', 'r'):
                if k in l: l[k] = [l[k][0]]*dau+l[k]
            lop.append(l)
    hat = [[h[0]+dau/KHUNG_GIAY, min(h[1], so/KHUNG_GIAY)+dau/KHUNG_GIAY] for dau, so, kh in ds for h in kh.get('hat') or [] if h[0] < so/KHUNG_GIAY]
    return dict(phien_ban=1, giay=tong/KHUNG_GIAY, hat=hat, lop=lop, tao=tao, mon=mon, ten=ten)


def nhac_gon(ct, dai):
    """Nhạc app soạn không khép vòng thì soạn vừa khít dai giây, có đầu có cuối; None khi phải phát lặp."""
    A = _am_thanh()
    return A.tao({**ct, 'gia_tri': {**ct.get('gia_tri', {}), 'dai': dai}}, HZ) if ct['loai'] == 'nhac' and not A.lap_duoc(ct) and 6 <= dai <= 60 else None


def tim_am(tep, ds_d):
    """Tệp âm của cảnh: đường dẫn đủ, hoặc tên tìm lần lượt trong các thư mục."""
    f = next((f for f in (os.path.join(d, tep) for d in ds_d) if os.path.isfile(f)), None)
    if not f: raise ValueError('không thấy tệp của âm này')
    return f


def tron_tieng(kh, tep, hong=lambda l, loi, e: canh_bao(f'{loi}: {e}')):
    """Trộn kế hoạch âm thành một WAV 48 kHz stereo dài đúng bằng phim. Trả về đường dẫn."""
    ra = tron_lop(kh, [os.path.dirname(os.path.abspath(tep))], hong); N = len(ra)
    m = min(N, int(.12*HZ)); ra[N-m:] *= np.linspace(1, 0, m, dtype='f4')[:, None]
    ra *= chong_vo(ra); _am_thanh().ghi_wav(tep, np.clip(ra, -TRAN, TRAN), HZ); return tep


TRAN = .89; W_TRAN = int(.06*HZ)
def chong_vo(ra):
    """Hệ số chống vỡ: nhìn trước, hạ êm quanh chỗ quá to."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = TRAN/np.maximum(np.abs(ra).max(1), TRAN)
    if g.min() < 1: g = uniform_filter1d(minimum_filter1d(g, W_TRAN+1), W_TRAN+1)
    return g[:, None].astype('f4')


def tron_lop(kh, ds_d, hong, duoi=0., ngoai=()):
    """Cộng mọi lớp của kế hoạch âm, chưa chống vỡ. ds_d: các thư mục tìm tệp âm. Phim nhiều chương (tieng_dai.py) dùng thêm: duoi: số giây để tiếng
    kêu dở vang nốt sang chương sau; ngoai: lớp của chương kế bên, chỉ để nhạc nhỏ lại đúng lúc quanh ranh giới; lớp có 'lech' là khúc giữa của một bản nhạc chạy qua nhiều chương;
    tiếng máy có 'lo' chạy quá cuối chương ngần ấy giây, có 'tiep' thì nối tiếp từ chương trước."""
    from scipy.ndimage import gaussian_filter1d, uniform_filter1d
    A = _am_thanh(); M = round(kh['giay']*HZ); N = M+round(duoi*HZ); ra = np.zeros((N, 2), 'f4'); nho, san = {}, set(); le = 2 if ngoai or duoi else 0
    vong = lambda l, a, x: a if l['ten'] in san else A.lap_muot(a, HZ, x)
    def to_han(l): ct = kh['tao'].get(l.get('ten')) or A.CO_SAN.get(l.get('ten')) or {}; return l['kieu'] == 'am' and ct.get('loai') == 'tieng_dong' and (ct.get('gia_tri') or {}).get('kieu') in TO_HAN
    ten_am = lambda l: kh.get('ten', {}).get(l['ten']) or A.CO_SAN.get(l['ten'], {}).get('ten') or l['ten']

    def nguon(l):
        ten = l.get('ten')
        if 'song' in l: return l['song']()
        if l['kieu'] == 'nhac' and ten not in kh['mon']:      # nhạc app soạn: soạn vừa khít đoạn cần, có đầu có cuối
            ct = kh['tao'][ten] if ten in kh['tao'] else A.CO_SAN[ten]; dai = l['den']-l['t']
            if (gon := nhac_gon(ct, dai)) is not None: l['gon'] = True; return gon
        if l['kieu'] == 'noi':
            return _doc_tep(tim_am(l['tep'], ds_d))[int(l.get('bo', 0)*HZ):]
        if ten not in nho:
            if ten in kh['mon']:
                nho[ten] = _doc_tep(tim_am(kh['mon'][ten], ds_d))
            else:
                ct = kh['tao'][ten] if ten in kh['tao'] else A.CO_SAN[ten]; nho[ten] = np.asarray(A.tao(ct, HZ), 'f4')
                if A.lap_duoc(ct): san.add(ten)      # đã khép vòng sẵn
            if nho[ten].ndim != 2 or len(nho[ten]) < 100 or not np.isfinite(nho[ten]).all(): raise ValueError('âm tạo ra bị hỏng')
        return nho[ten]

    # có người nói: gộp các câu sát nhau để nhạc không nhấp nhô
    het = (N/HZ if duoi else kh['giay'])+2*le; moc_t = (np.arange(N)/HZ+le)*100
    noi = np.zeros(int(het*100)+2); q = sorted((l['t']+le, l.get('den', l['t']+1)+le) for l in [*kh['lop'], *ngoai] if l['kieu'] == 'noi'); gop = []
    for a, b in q:
        if gop and a-gop[-1][1] < .9: gop[-1][1] = max(b, gop[-1][1])
        else: gop.append([a, b])
    for a, b in gop: noi[max(0, int((a-.12)*100)):max(0, int((b+.15)*100)+1)] = 1
    noi = np.interp(moc_t, np.arange(len(noi)), gaussian_filter1d(noi, 14)).astype('f4')
    lui = np.zeros(int(het*100)+2)
    for l in [*kh['lop'], *ngoai]:
        if to_han(l) and l['t']+le >= 0: i = int((l['t']+le)*100); lui[max(0, i-6):i+55] = max(lui[min(i, len(lui)-1)], .5*min(1., l['to']))
    lui = np.interp(moc_t, np.arange(len(lui)), gaussian_filter1d(lui, 5)).astype('f4') if lui.any() else None

    for l in kh['lop']:
        kieu = l['kieu']
        try: a = A.dong_co_theo(l['v'], 1/KHUNG_GIAY, HZ, l['may']) if 'v' in l else nguon(l)
        except Exception as e: hong(l, f"không phát được {'lời nói' if kieu == 'noi' else 'âm “'+ten_am(l)+'”'} ở giây {l['t']:g}", e); continue
        vang = duoi and kieu == 'am' and l.get('mo'); den = N/HZ if vang else min(kh['giay'], l.get('den') or kh['giay'])+l.get('lo', 0); i0 = max(0, round(l['t']*HZ)); n = min(N if vang or 'lo' in l else M, round(den*HZ))-i0
        if n <= 0: continue
        he_so = min(16., 10**((DICH[kieu]-A.do_to(a[:round(l['tong']*HZ) if 'tong' in l else n] if kieu in ('noi', 'nhac') else a, HZ))/20))*l['to']      # tệp ngoài to nhỏ thế nào cũng về cùng một cỡ
        if kieu == 'dong_co':
            r = _theo_mau(l['r'], i0, n); x = np.cumsum(r, dtype='f8')
            if 'v' in l: v = a; x = np.minimum(x+i0, len(a)-2); he_so = 10**(3/20)*l['to']      # đã to nhỏ theo tốc độ sẵn
            else: v = vong(l, a, .35); x %= len(v)
            j = x.astype('i8'); k = (x-j).astype('f4')[:, None]
            b = v[j]*(1-k)+v[(j+1) % len(v)]*k; vao, ra_ = l.get('tiep', .25), l.get('lo', .25)
        elif kieu in ('nen', 'nhac'):
            if 'lech' in l: b = np.take(a, np.arange(n)+round(l['lech']*HZ), axis=0, mode='wrap')
            else:
                if len(a) < n: a = np.resize(vong(l, a, .8 if kieu == 'nen' else .03), (n, 2))
                b = a[:n].copy()
            vao, ra_ = (.6, .9) if kieu == 'nen' else (.05 if l['t'] < .05 or 'gon' in l else .3, .3 if 'gon' in l else 1.2)
        else:
            a = _doi_toc(a, l.get('toc', 1.))
            if l.get('dinh'):                      # chỗ to nhất của tiếng rơi đúng giây t
                e = uniform_filter1d(np.abs(a).max(1), 960); dau = i0-int(e.argmax()); a = a[max(0, -dau):]; i0 = max(0, dau); n = N-i0
            if l.get('lap') and len(a) < n: a = np.resize(vong(l, a, .08), (n, 2))
            b = a[:n].copy(); vao, ra_ = .002, .01 if len(b) == len(a) else .08
        if not len(b): continue
        if l.get('lech'): vao = 0
        if 'lech' in l and not l['het']: ra_ = 0
        n = len(b); g = np.full(n, he_so, 'f4')
        x = min(n//2, int(vao*HZ)); y = min(n//2, int(ra_*HZ))
        if x: g[:x] *= np.linspace(0, 1, x)**(.5 if 'tiep' in l else 1)      # tiếng máy hòa chéo qua ranh giới chương: tổng độ to không hụt
        if y: g[-y:] *= np.linspace(1, 0, y)**(.5 if 'lo' in l else 1)
        if 'g' in l: g *= _theo_mau(l['g'], i0, n)
        if kieu in NHUONG: g *= 1-NHUONG[kieu]*noi[i0:i0+n]
        if kieu in HAT_LUI and not to_han(l) and kh.get('hat'): u = np.arange(n)/HZ+i0/HZ; [np.multiply(g, 1-HAT_LUI[kieu]*np.clip(np.minimum((u-h0+.4)/.4, (h1+.5-u)/.5), 0, 1).astype('f4'), out=g) for h0, h1 in kh['hat']]
        if to_han(l): g *= 10**(5.5/20)
        elif lui is not None and kieu in ('nhac', 'nen', 'dong_co'): g *= 1-lui[i0:i0+n]
        b *= g[:, None]
        if 'p' in l: c = (_theo_mau(l['p'], i0, n)+1)*(math.pi/4); b[:, 0] *= np.cos(c)*2**.5; b[:, 1] *= np.sin(c)*2**.5
        ra[i0:i0+n] += b
    return ra
