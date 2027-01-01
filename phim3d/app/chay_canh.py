"""Chạy tệp cảnh do Claude viết: kiểm tra cú pháp an toàn, dựng cảnh rồi xem thử một ảnh hoặc xuất phim.

    python chay_canh.py xem  <canh.py> <giay xem> <giay phim> [rong cao] -> xem_thu.png cạnh canh.py
    python chay_canh.py bang <canh.py> <rong> <cao> <giay phim>      -> phan_canh_tho.json, cu_01.png...: mỗi cú máy một ảnh
    python chay_canh.py xuat <canh.py> <rong> <cao> <mau> <giay phim> -> phim/f_0001.png..., phim.mp4
    python chay_canh.py nhanh <canh.py> <rong> <cao> <giay phim> <thu muc> -> canh.json, canh.bin, them.json cho máy vẽ nhanh, tieng_phim.wav cạnh canh.py nếu cảnh có âm thanh
        (phim có chuyển cảnh thì thêm phim.json; đoạn thứ hai trở đi nằm trong doan_1, doan_2...)
    python chay_canh.py tieng <viec.json> <ra.m4a> -> tiếng của cả phim nhiều chương (nguon/tieng_dai.py)

Cảnh là một chương của phim dài thì cạnh canh.py có chuong.json: app tự đóng mở hình ở ranh giới chương, tiếng để dành trộn sau cho cả phim.

Dòng bắt đầu bằng @@NTV là JSON cho app đọc; các dòng khác là nhật ký của Blender.
"""
import ast, json, math, os, pickle, random, shutil, subprocess, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor

APP = os.path.dirname(os.path.abspath(__file__))
NGUON = os.path.join(os.path.dirname(APP), 'nguon')
CHO_NHAP = {'phim': {'Phim', 'Doan', 'Vector', 'CAM_XUC'}, 'math': None, 'random': None}
CAM_TEN = {'open', 'exec', 'eval', 'compile', '__import__', 'getattr', 'setattr', 'delattr', 'globals', 'locals',
           'vars', 'input', 'breakpoint', '__builtins__', '__loader__', '__spec__', 'help', 'exit', 'quit'}
APP_TU_GOI = {'xuat', 'anh', 'hoan_tat', 'khop_loi', 'ke_hoach_am', 'lam_tieng', 'nhac_am', 'am_kho', 'thieu_tieng'}


HAT = 20260101      # gieo sẵn: cảnh dùng random dựng lại bao nhiêu lần cũng ra đúng một hình, nên vẽ tiếp chỗ dở và bảng phân cảnh khớp với phim


class LoiCanh(Exception):
    pass


def dong_canh(e):
    """Dòng cuối cùng nằm trong canh.py của một lỗi; None là lỗi máy hoặc bộ công cụ."""
    d = [f.lineno for f in traceback.extract_tb(e.__traceback__) if os.path.basename(f.filename) == 'canh.py']
    return d[-1] if d else None


def bao(**k):
    print('@@NTV ' + json.dumps(k, ensure_ascii=False), flush=True)


def kiem_ma(ma):
    """Cảnh chỉ cần Phim, math, random. Mọi thứ khác bị từ chối trước khi chạy."""
    try:
        cay = ast.parse(ma)
    except SyntaxError as e:
        raise LoiCanh(f'Sai cú pháp Python ở dòng {e.lineno}: {e.msg}')
    for n in ast.walk(cay):
        d = f'Dòng {getattr(n, "lineno", "?")}: '
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name not in ('math', 'random'):
                    raise LoiCanh(d + f'không được import {a.name}. Chỉ dùng: from phim import Phim, Doan, Vector; import math; import random')
        elif isinstance(n, ast.ImportFrom):
            if n.level or n.module not in CHO_NHAP:
                raise LoiCanh(d + f'không được import từ {n.module}')
            for a in n.names:
                duoc = CHO_NHAP[n.module]
                if a.name.startswith('_') or a.name == '*' or (duoc and a.name not in duoc):
                    raise LoiCanh(d + f'không được import {a.name} từ {n.module}. Viết: from phim import Phim, Doan, Vector')
        elif isinstance(n, ast.Name) and n.id in CAM_TEN:
            raise LoiCanh(d + f'không được dùng {n.id}')
        elif isinstance(n, ast.Attribute):
            if n.attr.startswith(('_', 'gi_', 'f_', 'tb_', 'cr_', 'ag_', 'co_', 'func_')):
                raise LoiCanh(d + f'không được dùng thuộc tính nội bộ .{n.attr}')
            if n.attr in APP_TU_GOI:
                raise LoiCanh(d + f'không gọi .{n.attr}(); tao() chỉ trả về p, app tự render')
        elif isinstance(n, getattr(ast, 'Match', ())):
            raise LoiCanh(d + 'không dùng match, viết bằng if')
    if not any(isinstance(n, ast.FunctionDef) and n.name == 'tao' and not n.args.args for n in cay.body):
        raise LoiCanh('Thiếu hàm tao() không tham số, trả về Phim')
    return cay


def kieu_quay(tep):
    """Kiểu quay người dùng chọn trong app, ghi ở viec.json cạnh canh.py."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(tep)), 'viec.json'), encoding='utf-8') as f:
            return json.load(f).get('kieu_quay')
    except (OSError, ValueError, AttributeError):
        return None


def doc_chuong(tep):
    """chuong.json cạnh canh.py: { vao, ra }, mỗi cái None (nối thẳng) hoặc { kieu, loai }; None khi cảnh là phim trọn vẹn."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(tep)), 'chuong.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return None


def nap(tep, giay, nhe=False, ti_le=16 / 9):
    with open(tep, encoding='utf-8') as f:
        ma = f.read()
    kiem_ma(ma)
    sys.path.insert(0, NGUON)
    os.chdir(os.path.dirname(os.path.abspath(tep)))      # để 'giong_1.wav' trong cảnh trỏ đúng thư mục việc
    bao(buoc='dung')
    import phan_canh, phim
    phim.TI_LE = phim.chuyen_canh.TI_LE = ti_le; phim.KIEU_QUAY = kieu_quay(tep); phan_canh.theo_doi(phim)
    if nhe:                       # máy vẽ nhanh tự mọc lông từ số liệu trên lưới da, khỏi sinh hàng trăm nghìn sợi
        import xuat_nhanh
        xuat_nhanh.che_do_nhe()
        import do_vat
        do_vat.noi_xuat_nhanh()
    kg = {'__name__': 'canh', '__file__': tep}
    random.seed(HAT); exec(compile(ma, tep, 'exec'), kg)
    random.seed(HAT + 1); kq = kg['tao']()
    if isinstance(kq, phim.Phim):
        if abs(kq.giay - giay) > 1e-6:
            raise LoiCanh(f'Phim phải dài đúng {giay:g} giây, cảnh đang đặt giay={kq.giay:g}')
        return PhimChay([kq], tep, ti_le)
    if isinstance(kq, (list, tuple)) and kq and all(isinstance(d, phim.Doan) for d in kq):
        tong = sum(d.giay for d in kq)
        if abs(tong - giay) > 1e-6:
            raise LoiCanh(f'Các đoạn cộng lại phải đúng {giay:g} giây, đang là {" + ".join(f"{d.giay:g}" for d in kq)} = {tong:g}')
        if any(abs(d.giay * 24 - round(d.giay * 24)) > 1e-6 for d in kq):
            raise LoiCanh('Độ dài mỗi đoạn phải tròn khung hình: dùng số chẵn nửa giây, ví dụ 3.5')
        return PhimChay(list(kq), tep, ti_le)
    raise LoiCanh('tao() phải trả về đối tượng Phim (thiếu "return p"?) hoặc danh sách Doan(...)')


class DoanHong(Exception):
    """Tiến trình phụ của một đoạn chết bất thường (thường vì máy hết bộ nhớ)."""


class PhimChay:
    """Phim một hay nhiều đoạn. Blender chỉ giữ được một đoạn nên đoạn nào cần tới mới dựng."""
    def __init__(s, ds, tep, ti_le):
        import chuyen_canh
        s.tep, s.ti_le = tep, ti_le; s.ds, s.don = ds, not hasattr(ds[0], 'ham')
        s.K = [d.so_khung for d in ds]; s.vao = [None if s.don else d.vao for d in ds]
        s.duoi = [chuyen_canh.so_duoi(s.vao[i + 1], ds[i + 1].giay) if i + 1 < len(ds) else 0 for i in range(len(ds))]
        s.nhac, s.tin, s.nhac_am, s.gio = {}, {}, [], {}
        s.chuong = doc_chuong(tep)
        if s.chuong and s.don: s._ranh_gioi(ds[0], True, True)
        if s.chuong and not s.don and not s.chuong['dau']: s.vao[0] = None      # mở chương theo dàn ý, đặt ở mo()
        # phim một đoạn không hiệu ứng đi đúng đường cũ
        s.cu = s.don and not ds[0].ct

    def _ranh_gioi(s, p, dau, cuoi):
        """Hai đầu của chương: dàn ý quyết định đóng mở hình thế nào, để chương trước và chương sau khớp nhau. Đầu phim và cuối phim thì theo cảnh."""
        import chuyen_canh as cc
        def dat(t, x):
            p.ct = [c for c in p.ct if abs(c[0] - t) > 8 / 24]
            if not x: return
            m = cc.BANG_MAU.get(x.get('loai'), cc.BANG_MAU['rung']); mau = None if x['kieu'] in ('den', 'trang') else (m[0], *[cc.NEN_TRON.get(x.get('loai'), cc.NEN_TRON['rung'])] * 2) if x['kieu'] == 'tron' else m
            p.chuyen(t, x['kieu'], mau=mau)
        if dau and not s.chuong['dau']: dat(0, s.chuong['vao'])
        if cuoi and not s.chuong['cuoi']: dat(p.giay, s.chuong['ra'])

    def lo(s, i): return 'Đoạn %d: ' % (i + 1) if len(s.ds) > 1 else ''

    def mo(s, i):
        import phim, phan_canh, cat_may
        d = s.ds[i]
        if s.don: p = d
        else:
            if len(s.ds) > 1: bao(buoc='dung', doan=i + 1, so_doan=len(s.ds))
            phan_canh.LOI.clear()
            try: p = phim.Phim(d.boi_canh, giay=d.giay); random.seed(HAT + 2 + i); d.ham(p); s.chuong and s._ranh_gioi(p, i == 0, i == len(s.ds) - 1)
            except Exception as e:
                if n := dong_canh(e): traceback.print_exc(); raise LoiCanh(f'{s.lo(i)}Dòng {n} của canh.py: {type(e).__name__}: {e}')
                raise
        if not p.nv:
            raise LoiCanh(s.lo(i) + 'Cảnh chưa có nhân vật nào (p.them(...))')
        if not p.may:
            p.dao_dien()              # cảnh không tả máy quay: app tự dựng chuỗi cú theo kiểu người dùng chọn
        sau = i + 1 < len(s.ds)
        if not s.don: s._bao_gio(i, p); p._tk = dict(i=i, vao=s.vao[i], ra=s.vao[i + 1] if sau else None, K_truoc=s.K[i - 1] if i else 0, mau_sau=s.ds[i + 1].loai if sau else None, duoi=s.duoi[i], nen=s._nen(i))
        try: p.hoan_tat()
        except phim.LoiKe as e: raise LoiCanh(s.lo(i) + str(e))
        s.gio[i] = p.gio(p.giay); loi = p.ghi_ke + nhac(p, 595); loi += [x for x in phim.DA_NHAC if x not in loi]; phim.DA_NHAC.clear()
        loi += [f'tiếng ở giây {t:g} nằm ngoài đoạn dài {p.giay:g} giây nên bị bỏ: giờ trong đoạn tính từ 0' for t, _ in p.tieng if t >= p.giay]; p.tieng = [x for x in p.tieng if x[0] < p.giay]
        try: loi += [x for x in cat_may.soi(p, s.vao[i] if i else None, s.vao[i + 1] if sau else None) if x not in loi]
        except Exception as e: print('Không soi được cách cắt máy:', repr(e), flush=True)      # chỉ là lời khuyên, không được làm hỏng phim
        pc = phan_canh_cua(p, s.tep, s.ti_le, sum(s.K[:i]) / 24, not sau); s._tranh_hieu_ung(pc, p, sum(s.K[:i])); s._vao_cu(pc, p, i); loi += pc.pop('nhac')
        kh = p.ke_hoach_am(ep=not s.don or bool(s.chuong))
        p.tin = s.tin[i] = dict(moi=p.co_am(), tieng=[[float(t), os.path.abspath(w)] for t, w in p.tieng], am=kh, nhac_am=list(p.nhac_am), am_kho=p.am_kho(), am_chon={k: m.get('ten') for k, m in p._mon.items() if m.get('chon')}, thieu_tieng=p.thieu_tieng, phan_canh=pc, nguoi=[ma_nguoi(n) for n in p.nv], gio_that=gio_that(p, sum(s.K[:i]) / 24), cuoi=[luc_cuoi(n, p.giay) for n in p.nv] if s.chuong else None, hu=p._k > 0 or bool(p._viec_hu))
        s.p = p; s.nhac[i] = [s.lo(i) + x for x in dict.fromkeys(loi)]
        for x in s.nhac[i]: print('CẢNH BÁO:', x, flush=True)
        return p

    # ── dựng nhiều đoạn cùng lúc: mỗi đoạn một tiến trình, chỉ cần nhau đúng một con số là giờ thật của đoạn trước (có quay chậm thì dài hơn) ──
    cho_gio = None      # thư mục trao đổi, chỉ có khi đang dựng song song
    phu = {}            # đoạn -> tiến trình phụ, chỉ tiến trình chính có

    def _bao_gio(s, i, p):
        if not s.cho_gio or i + 1 >= len(s.ds): return
        giu = p._bg; g = p.gio(p.giay); p._bg = giu; f = os.path.join(s.cho_gio, f'gio_{i}')
        with open(f + '.tam', 'w') as t: t.write(repr(g))
        os.replace(f + '.tam', f)

    def _lay_gio(s, j):
        if not s.cho_gio or j in s.gio: return
        for _ in range(3000):
            try:
                with open(os.path.join(s.cho_gio, f'gio_{j}')) as t: s.gio[j] = float(t.read()); return
            except (OSError, ValueError): pass
            s._con_song(j); time.sleep(.05)
        raise DoanHong(j)

    def _con_song(s, j):
        """Tiến trình phụ của đoạn j đã thoát mà chưa giao đủ: cảnh có lỗi thì nó đã báo cho app, còn lại là bị máy giết."""
        c = s.phu.get(j)
        if c and c.poll() not in (None, 0):
            if c.returncode == 3: sys.exit(3)
            raise DoanHong(j)

    def _nen(s, i):
        """Những đoạn liền nhau cùng bối cảnh: (số khung, số giây đã tính quay chậm trước đoạn i, tổng số giây) để xe nền, gió, mây chạy nối tiếp."""
        a, b = i, i + 1
        while a and s.ds[a - 1].boi_canh == s.ds[i].boi_canh: a -= 1
        while b < len(s.ds) and s.ds[b].boi_canh == s.ds[i].boi_canh: b += 1
        for j in range(a, i): s._lay_gio(j)
        return sum(s.K[a:i]), sum(s.gio.get(j, s.K[j] / 24) for j in range(a, i)), sum(s.K[a:b]) / 24

    def _tranh_hieu_ung(s, pc, p, dau):
        """Ảnh của từng cú và ảnh bìa không rơi vào lúc hiệu ứng che hình."""
        if not p.ke: return
        ro = [dau + f for f, x in enumerate(p.ke) if len(x) == 2]
        if not ro: return
        for c in pc['cu']:
            trong = [f for f in ro if c['tu'] <= f / 24 < c['den']] or ro
            c['anh'] = round(min(trong, key=lambda f: abs(f - c['anh'] * 24)) / 24, 3)
        pc['bia'] = round(min(ro, key=lambda f: abs(f - pc['bia'] * 24)) / 24, 3)

    def _vao_cu(s, pc, p, i):
        """Mỗi cú vào bằng kiểu chuyển nào, ở bối cảnh nào: để người duyệt biết đang giữ hay đổi cái gì."""
        dat = p._cho_ct[1] if p.ct or p._tk else {}
        for n, c in enumerate(pc['cu']):
            f = round(c['tu'] * 24) - sum(s.K[:i]); ct = s.vao[i] if n == 0 and not s.don and s.vao[i] and s.vao[i].k else dat.get(f)
            if ct and ct.k: c['vao'] = ct.k
            elif n or i: c['vao'] = 'cat'
            if isinstance(p._bc, str): c['boi_canh'] = p._bc

    def am_quen(s):
        """Âm người dùng tự tay chọn từ kho mà cả phim chưa gọi tới; None khi đủ."""
        tin = [s.tin[i] for i in range(len(s.ds))]; co = {k for t in tin for k in t['am_kho']}
        ds = [f'"{ten}" (mã {k})' for k, ten in tin[0]['am_chon'].items() if k not in co]
        return f'Cảnh chưa dùng âm người dùng tự tay chọn từ kho: {", ".join(ds)}. Đặt đủ các âm này vào chỗ hợp nhất, giữ nguyên phần còn lại' if ds else None

    def phan_canh(s):
        tin = [s.tin[i]['phan_canh'] for i in range(len(s.ds)) if i in s.tin]      # đang vẽ dở thì mới có vài đoạn
        giua = sum(s.K) / 48
        return dict(cu=[c for t in tin for c in t['cu']], loi=[l for t in tin for l in t['loi']], bia=min((t['bia'] for t in tin), key=lambda b: abs(b - giua)))

    def lam_tieng(s, d):
        """Trộn tiếng cả phim một lần, để nhạc chạy liền qua chỗ chuyển đoạn. Trả về [(giây, tệp)]. Một chương thì chỉ cất kế hoạch âm."""
        import phim
        if s.chuong:
            s.ghi_ke_hoach(d); return []
        tin, dau = [s.tin[i] for i in range(len(s.ds))], [sum(s.K[:i]) for i in range(len(s.ds))]
        if s.don: kh = tin[0]['am']
        else: kh = phim.gop_ke_hoach([(a, k, t['am']) for a, k, t in zip(dau, s.K, tin)]); kh = kh if any(t['moi'] for t in tin) else None
        ra = [(t, w) for t, w in s.p.lam_tieng(d, kh)] if kh else [(x + a / 24, w) for a, t in zip(dau, tin) for x, w in t['tieng']]
        s.nhac_am = list(dict.fromkeys([x for t in tin for x in t['nhac_am']] + s.p.nhac_am)); return ra

    def ghi_ke_hoach(s, d):
        """ke_hoach.json: số liệu âm và chỗ đứng của từng nhân vật lúc hết chương. Đường dẫn tệp ghi theo thư mục chương để chép đi đâu cũng dùng được."""
        import phim
        tin = [s.tin[i] for i in range(len(s.ds))]; kh = phim.gop_ke_hoach([(sum(s.K[:i]), s.K[i], t['am']) for i, t in enumerate(tin)])
        for l in kh['lop']:
            if 'tep' in l and os.path.isabs(l['tep']) and os.path.commonpath([d, l['tep']]) == d: l['tep'] = os.path.relpath(l['tep'], d).replace(os.sep, '/')
        kh['cuoi'] = tin[-1]['cuoi']; tam = os.path.join(d, 'ke_hoach.json.tam')
        with open(tam, 'w', encoding='utf-8') as f: json.dump(kh, f, ensure_ascii=False)
        os.replace(tam, os.path.join(d, 'ke_hoach.json'))

    def am_kho(s): return sorted({k for i in range(len(s.ds)) for k in s.tin[i]['am_kho']} - s.p._am_hong)

    @property
    def thieu_tieng(s): return s.p.thieu_tieng or any(t['thieu_tieng'] for t in s.tin.values())

    def xuong(s, kho, rong, cao, mau, mo=None):
        import chuyen_canh
        return chuyen_canh.Xuong(s.K, s.duoi, mo or s.mo, kho, rong, cao, mau)

    def anh(s, tep, f, rong, cao, mau):
        """Khung f của cả phim, bằng Blender."""
        import tempfile
        i = 0
        while f >= s.K[i]: f -= s.K[i]; i += 1
        if s.cu: return s.mo(0).anh(tep, t=f / 24, rong=rong, cao=cao, mau=mau)
        with tempfile.TemporaryDirectory() as tam:
            x = s.xuong(tam, rong, cao, mau)
            if i and f < s.duoi[i - 1]: x.nguon(i - 1, s.K[i - 1] + f)      # hình cũ của chỗ hòa nằm ở đoạn trước: vẽ nó trước để khỏi dựng đi dựng lại
            x.khung(i, f, x.doan(i).ke, tep)

    def mot_doan(s, i, ra, rong, cao, khi_mo=None):
        """Dựng và xuất đoạn i. Trả về các hình của đoạn và [thư mục, cỡ tệp]."""
        import xuat_nhanh
        n = len(s.ds); p = s.mo(i); bao(buoc='xuat'); g = ra if i == 0 else os.path.join(ra, f'doan_{i}'); os.makedirs(g, exist_ok=True)
        if khi_mo: khi_mo()
        xuat_nhanh.xuat_canh(p, g, rong, cao, lambda k: bao(xuat=round((i + float(k)) / n, 3)))
        return p.ke or [], ['' if i == 0 else f'doan_{i}', os.path.getsize(os.path.join(g, 'canh.bin'))]

    def doan_rieng(s, i, ra, rong, cao, cho):
        """Tiến trình phụ: dựng đúng một đoạn rồi cất số liệu cho tiến trình chính."""
        def cat(ten, x):
            f = os.path.join(cho, ten)
            with open(f + '.tam', 'wb') as t: pickle.dump(x, t)
            os.replace(f + '.tam', f)
        s.cho_gio = cho; cat(f'xuat_{i}', s.mot_doan(i, ra, rong, cao, lambda: cat(f'dung_{i}', (s.tin[i], s.nhac[i], s.gio[i]))))      # số liệu tiếng gửi trước để trộn tiếng chạy cùng lúc với việc xuất

    def _cung_luc(s, ra, rong, cao, tron):
        """Đoạn cuối dựng ngay tại đây, các đoạn khác mỗi đoạn một tiến trình. Đủ số liệu mọi đoạn thì gọi tron() để trộn tiếng."""
        n = len(s.ds); s.cho_gio = os.path.join(ra, '.cho'); os.makedirs(s.cho_gio, exist_ok=True)
        lenh = [sys.executable, os.path.abspath(__file__), 'doan', s.tep, str(rong), str(cao), repr(sum(s.K) / 24), ra]; an = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
        def lay(ten, i):
            f = os.path.join(s.cho_gio, ten)
            while not os.path.exists(f): s._con_song(i); time.sleep(.03)
            with open(f, 'rb') as t: return pickle.load(t)
        try:
            s.phu = {i: subprocess.Popen([*lenh, str(i), s.cho_gio], stdin=subprocess.DEVNULL, **an) for i in range(n - 1)}
            cuoi = s.mot_doan(n - 1, ra, rong, cao)
            for i in range(n - 1): s.tin[i], s.nhac[i], s.gio[i] = lay(f'dung_{i}', i)
            am = tron(); return [*(lay(f'xuat_{i}', i) for i in range(n - 1)), cuoi], am
        finally:
            for c in s.phu.values():
                if c.poll() is None:
                    try: c.wait(timeout=3) if sys.exc_info()[0] is None else c.kill()
                    except subprocess.TimeoutExpired: c.kill()
                    c.wait()
            s.phu = {}; shutil.rmtree(s.cho_gio, ignore_errors=True); s.cho_gio = None

    def nhanh(s, d, ra, rong, cao):
        n = len(s.ds); kq = None
        # trộn tiếng chỉ dùng số liệu nên chạy cùng lúc với việc chuyển cảnh, xem thử ảnh không phải chờ thêm
        with ThreadPoolExecutor(1) as tho:
            if n > 1 and dung_song_song(n):
                try: kq, am = s._cung_luc(ra, rong, cao, lambda: tho.submit(s.lam_tieng, d))
                except DoanHong as e: print(f'Đoạn {e.args[0] + 1} dựng riêng không xong, dựng lại lần lượt.', flush=True); s.tin.clear(); s.nhac.clear(); s.gio.clear()
            if kq is None:
                am = []; kq = [s.mot_doan(i, ra, rong, cao, (lambda: am.append(tho.submit(s.lam_tieng, d))) if i == n - 1 else None) for i in range(n)]; am = am[0]
            hinh, them = [x for k in kq for x in k[0]], [k[1] for k in kq]
            tieng = [[t, os.path.abspath(w)] for t, w in am.result()]
        if s.chuong: shutil.copyfile(os.path.join(d, 'ke_hoach.json'), os.path.join(ra, 'ke_hoach.json'))
        if not s.cu:
            with open(os.path.join(ra, 'phim.json'), 'w', encoding='utf-8') as f: json.dump(dict(khung=len(hinh), doan=[t for t, _ in them], hinh=hinh), f, separators=(',', ':'))
        loi = list(dict.fromkeys([x for i in range(n) for x in s.nhac[i]] + s.nhac_am))
        with open(os.path.join(ra, 'them.json'), 'w', encoding='utf-8') as f:
            json.dump({'tieng': tieng, 'nhac': loi, 'phan_canh': s.phan_canh(), 'nhan_vat': [s.tin[i]['nguoi'] for i in range(n)], 'gio_that': [x for i in range(n) for x in s.tin[i].get('gio_that', [])], 'nhac_am': s.nhac_am, 'am_kho': s.am_kho(), 'am_quen': s.am_quen(), 'thieu_tieng': s.thieu_tieng, 'dai_bin': them[0][1], **({} if s.cu else {'doan': them})}, f, ensure_ascii=False)



def ma_nguoi(n):
    """Mọi tên gọi của một nhân vật trong cảnh: mã, mẫu gốc, tên hiện. Thú ngồi trên xe có đủ mã của cả hai."""
    m = n.ma; ds = [m.get('mau')] if isinstance(m, dict) else m if isinstance(m, tuple) else [m]
    return list(dict.fromkeys(str(x) for x in [*ds, n.ten] if x))


def dung_song_song(n):
    """Đủ nhân và đủ bộ nhớ trống để dựng n đoạn cùng lúc? Mỗi đoạn cần chừng 1,2 GB."""
    if os.environ.get('NTV_DUNG_LAN_LUOT') == '1' or (os.cpu_count() or 1) < 3: return False
    try:
        if os.name == 'nt':
            import ctypes
            class M(ctypes.Structure): _fields_ = [('dai', ctypes.c_ulong), ('tai', ctypes.c_ulong), *[(k, ctypes.c_ulonglong) for k in ('tong', 'trong', 'tong_trang', 'trong_trang', 'tong_ao', 'trong_ao', 'them')]]
            m = M(); m.dai = ctypes.sizeof(M)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): return False
            trong = m.trong
        else:
            with open('/proc/meminfo') as f: trong = next(int(x.split()[1]) for x in f if x.startswith('MemAvailable')) * 1024
    except Exception: return False
    return trong > (1.2 * n + 1) * 2 ** 30


def luc_cuoi(n, t):
    """Chỗ đứng của một nhân vật lúc hết chương. Chạy khác thường thì có thêm 'chieu'."""
    lai = getattr(n, 'viec_lai', ()); q = n._q if lai else n._s
    ra = dict(ten=str(n.ten), s=round(float(n.s0 + n._s(t)), 1), lan=round(float(n._lan(t)), 1), toc=round(float(q(t) - q(t - .25)) * 4, 1))
    c = n._chieu(t) if lai else 1
    return ra if c > 0 else dict(ra, chieu='ngược chiều' if c < 0 else 'đang ở đường nhánh')


def nhac(p, boi_canh_dai):
    """Những lỗi hay gặp mà nhìn một ảnh không thấy được."""
    import bpy
    p.hoan_tat()      # tốc độ khi phanh, pha hành động, dốc, cụng vè chỉ dò được khi đã tính xong chuyển động
    ra, buoc = [], [i * .5 for i in range(int(p.giay * 2) + 1)]
    for n in p.nv:
        ten = n.xe.name
        q = [n.s0 + n._s(t) for t in buoc]
        if min(q) < 5 or max(q) > boi_canh_dai:
            ra.append(f'{ten} chạy từ mét {min(q):.0f} đến {max(q):.0f}, ngoài đoạn đường 5..{boi_canh_dai}: đổi s hoặc giảm toc_do')
        if not getattr(n, 'la_nguoi', False) and any(abs(a) > 3.01 for _, a in n.moc_lan):      # người đi bộ được lên vỉa hè
            ra.append(f'{ten} ra khỏi làn trống (|lan| phải <= 3)')
    if not any(int(m.frame) <= 1 for m in bpy.context.scene.timeline_markers):
        ra.append('Không có máy quay nào bắt đầu từ giây 0')
    p.khop_loi()
    return ra + p.nhac_am + p.kho_tn.canh_bao() + p.nhac_hu


def co_am_chon(d):
    try:
        with open(os.path.join(d, 'am_thanh.json'), encoding='utf-8') as f:
            return any(m.get('chon') for m in json.load(f).get('mon', {}).values())
    except (OSError, ValueError, AttributeError):
        return False


def doi_am(p, d):
    """Người dùng tự tay chọn âm mà cảnh quên: báo trước khi vẽ ảnh nào, để Claude thêm vào. Phải dựng qua mọi đoạn mới biết."""
    if os.environ.get('NTV_DOI_AM') != '1' or not co_am_chon(d): return
    for i in range(len(p.ds)): p.mo(i)
    if p.am_quen():
        bao(loi=p.am_quen(), tai_canh=True, thieu_am=True)
        sys.exit(3)


def gio_that(p, dau=0.):
    """Giờ xong thật của động tác làm chung, và quãng đi bị lùi vì nhân vật còn bận: để Claude đọc thẳng, khỏi phải dựng thử mà đo."""
    ra = []
    try:
        import tuong_tac
        for t, ds, cau in getattr(p, '_gio_hat', []): ra.append(f"{', '.join(str(x.ten) for x in ds)} hát: " + ' | '.join(f'giây {a + dau:.1f} đến {b + dau:.1f} “{c}”' for a, b, c in cau) + (f'. Từ giây {t + dau:.1f} tới {cau[0][0] + dau:.1f} chỉ có nhạc dạo, miệng chưa hát' if cau[0][0] - t > 1 else ''))
        for ten, t, den, ds in getattr(p, '_gio_tt', []): ra.append(f"{tuong_tac.TUONG_TAC[ten][0]} ({', '.join(str(x.ten) for x in ds)}): giây {t + dau:.1f} đến {den + dau:.1f}")
        for n in p.nv:
            if not getattr(n, 'di_', None): continue
            goc = {id(q): q['t'] for q in n.di_}
            for q in n._xep_di():
                if q['ma'] in goc and q['t'] > goc[q['ma']] + .05: ra.append(f"{n.ten} đi: gọi ở giây {goc[q['ma']] + dau:.1f} nhưng quãng đi trước chưa xong, nên giây {q['t'] + dau:.1f} mới đi, tới nơi giây {q['den'] + dau:.1f}")
    except Exception as e: print('Không đọc được giờ thật:', repr(e), flush=True)      # chỉ để báo, không được làm hỏng phim
    return ra[:20]


def phan_canh_cua(p, tep, ti_le, dau=0., cuoi=True):
    """Số liệu cho bảng phân cảnh, phụ đề, ảnh bìa. Hỏng thì phim vẫn ra, chỉ thiếu những thứ đó."""
    import phan_canh
    try:
        with open(tep, encoding='utf-8') as f:
            return phan_canh.so_lieu(p, f.read(), ti_le, dau, cuoi)
    except Exception:
        traceback.print_exc()
        return dict(cu=[], loi=[], nhac=[], bia=dau + p.giay / 2)


def ghi_json(d, x):
    with open(os.path.join(d, 'phan_canh_tho.json'), 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False)


def main(a):
    viec, tep = a[0], os.path.abspath(a[1])
    d = os.path.dirname(tep)
    if viec == 'kiem':
        with open(tep, encoding='utf-8') as f:
            kiem_ma(f.read())
        return
    if viec == 'xem':
        t, giay = float(a[2]), float(a[3])
        if not (math.isfinite(t) and 0 <= t <= giay):
            raise LoiCanh(f'Giây xem thử phải từ 0 đến {giay:g}')
        rong, cao = (int(a[4]), int(a[5])) if len(a) > 5 else (640, 360)
        p = nap(tep, giay, ti_le=rong / cao)
        p.anh(os.path.join(d, 'xem_thu.png'), min(round(t * 24), sum(p.K) - 1), rong, cao, 8)
        bao(buoc='xong')
    elif viec == 'bang':
        rong, cao, giay = int(a[2]), int(a[3]), float(a[4])
        p = nap(tep, giay, ti_le=rong / cao); n = 0
        doi_am(p, d)
        for i in range(len(p.ds)):
            q, dau = p.mo(i), sum(p.K[:i])
            for c in p.tin[i]['phan_canh']['cu']:
                n += 1; q.anh(os.path.join(d, f'cu_{n:02d}.png'), t=c['anh'] - dau / 24, rong=rong, cao=cao, mau=8)
        ghi_json(d, dict(p.phan_canh(), nhac=[]))
        bao(buoc='xong')
    elif viec == 'xuat':
        rong, cao, mau, giay = int(a[2]), int(a[3]), int(a[4]), float(a[5])
        p = nap(tep, giay, ti_le=rong / cao)
        doi_am(p, d)
        if p.don:
            if not p.tin: p.mo(0)
            ghi_json(d, dict(p.phan_canh(), nhac=[]))
        bao(buoc='render', tong=sum(p.K))
        if p.cu:
            if p.chuong: p.lam_tieng(d); p.p._da_tron, p.p.tieng = True, []
            p.p.xuat('phim', rong=rong, cao=cao, mau=mau, thu_muc=d); p.nhac_am = p.p.nhac_am
        else:
            import phim
            kho, mp4 = os.path.join(d, 'phim'), os.path.join(d, 'phim.mp4')
            for i in range(len(p.ds)):      # làm tiếp: đoạn vẽ xong lần trước không dựng lại nên lấy số liệu đã cất
                try:
                    with open(os.path.join(kho, f'doan_{i}.json'), encoding='utf-8') as f: t = json.load(f)
                    if i not in p.tin and 'phan_canh' in t: p.tin[i] = t
                except (OSError, ValueError): pass
            def mo(i):
                if p.don: return p.p
                q = p.mo(i); ghi_json(d, dict(p.phan_canh(), nhac=[])); bao(buoc='phan_canh'); return q      # app hiện dần các cú máy trong lúc vẽ
            for i, t in enumerate(p.xuong(kho, rong, cao, mau, mo).xuat(phim.nguyen_ven)): p.tin[i] = t
            if not hasattr(p, 'p'): p.mo(len(p.ds) - 1)      # làm tiếp phim đã vẽ đủ hình: cần một đoạn để trộn tiếng
            ghi_json(d, dict(p.phan_canh(), nhac=[]))
            phim.ghep(kho, mp4[:-4] + '_tam.mp4', p.lam_tieng(d), sum(p.K) / 24); os.replace(mp4[:-4] + '_tam.mp4', mp4)
        bao(buoc='xong', nhac_am=p.nhac_am, am_kho=p.am_kho(), mat_hieu_ung=any(t.get('hu') for t in p.tin.values()))
    elif viec == 'tieng':
        sys.path.insert(0, NGUON); import tieng_dai
        with open(tep, encoding='utf-8') as f: v = json.load(f)
        bao(buoc='xong', **tieng_dai.tron(v['chuong'], v['goc'], a[2], lambda k: bao(tieng=round(k, 3))))
    elif viec == 'nhanh':
        rong, cao, giay, ra = int(a[2]), int(a[3]), float(a[4]), os.path.abspath(a[5])
        os.makedirs(ra, exist_ok=True)
        nap(tep, giay, nhe=True, ti_le=rong / cao).nhanh(d, ra, rong, cao)
        bao(buoc='xong')
    elif viec == 'doan':      # nhanh() tự gọi
        nap(tep, float(a[4]), nhe=True, ti_le=int(a[2]) / int(a[3])).doan_rieng(int(a[6]), os.path.abspath(a[5]), int(a[2]), int(a[3]), a[7])
    else:
        raise LoiCanh('Lệnh không hợp lệ')


if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr):
        o.reconfigure(encoding='utf-8', errors='replace')
    sys.path.insert(0, APP); import canh_cha       # Python kèm bản Windows không tự tìm tệp cạnh nó
    sys.path.remove(APP); canh_cha.theo()
    try:
        main(sys.argv[1:])
    except LoiCanh as e:
        bao(loi=str(e), tai_canh=True); sys.exit(3)
    except Exception as e:
        # Lỗi có dòng nằm trong canh.py thì Claude sửa được; ngược lại là lỗi máy hoặc bộ công cụ.
        dong = dong_canh(e)
        traceback.print_exc()
        bao(loi=(f'Dòng {dong} của canh.py: ' if dong else '') + f'{type(e).__name__}: {e}', tai_canh=bool(dong)); sys.exit(3)
