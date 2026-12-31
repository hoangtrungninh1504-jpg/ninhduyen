"""Chạy tệp cảnh do Claude viết: kiểm tra cú pháp an toàn, dựng cảnh rồi xem thử một ảnh hoặc xuất phim.

    python chay_canh.py xem  <canh.py> <giay xem> <giay phim>        -> xem_thu.png cạnh canh.py
    python chay_canh.py xuat <canh.py> <rong> <cao> <mau> <giay phim> -> phim/f_0001.png..., phim.mp4
    python chay_canh.py nhanh <canh.py> <rong> <cao> <giay phim> <thu muc> -> canh.json, canh.bin, them.json cho máy vẽ nhanh
        (phim có chuyển cảnh thì thêm phim.json; đoạn thứ hai trở đi nằm trong doan_1, doan_2...)

Dòng bắt đầu bằng @@NTV là JSON cho app đọc; các dòng khác là nhật ký của Blender.
"""
import ast, json, math, os, sys, traceback

APP = os.path.dirname(os.path.abspath(__file__))
NGUON = os.path.join(os.path.dirname(APP), 'nguon')
CHO_NHAP = {'phim': {'Phim', 'Doan', 'Vector', 'CAM_XUC'}, 'math': None, 'random': None}
CAM_TEN = {'open', 'exec', 'eval', 'compile', '__import__', 'getattr', 'setattr', 'delattr', 'globals', 'locals',
           'vars', 'input', 'breakpoint', '__builtins__', '__loader__', '__spec__', 'help', 'exit', 'quit'}
APP_TU_GOI = {'xuat', 'anh', 'hoan_tat'}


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
                    raise LoiCanh(d + f'không được import {a.name}. Chỉ dùng: from phim import Phim, Vector; import math; import random')
        elif isinstance(n, ast.ImportFrom):
            if n.level or n.module not in CHO_NHAP:
                raise LoiCanh(d + f'không được import từ {n.module}')
            for a in n.names:
                duoc = CHO_NHAP[n.module]
                if a.name.startswith('_') or a.name == '*' or (duoc and a.name not in duoc):
                    raise LoiCanh(d + f'không được import {a.name} từ {n.module}. Viết: from phim import Phim, Vector')
        elif isinstance(n, ast.Name) and n.id in CAM_TEN:
            raise LoiCanh(d + f'không được dùng {n.id}')
        elif isinstance(n, ast.Attribute):
            if n.attr.startswith('_'):
                raise LoiCanh(d + f'không được dùng thuộc tính nội bộ .{n.attr}')
            if n.attr in APP_TU_GOI:
                raise LoiCanh(d + f'không gọi .{n.attr}(); tao() chỉ trả về p, app tự render')
    if not any(isinstance(n, ast.FunctionDef) and n.name == 'tao' and not n.args.args for n in cay.body):
        raise LoiCanh('Thiếu hàm tao() không tham số, trả về Phim')
    return cay


def nap(tep, giay, nhe=False):
    with open(tep, encoding='utf-8') as f:
        ma = f.read()
    kiem_ma(ma)
    sys.path.insert(0, NGUON)
    os.chdir(os.path.dirname(os.path.abspath(tep)))      # để 'giong_1.wav' trong cảnh trỏ đúng thư mục việc
    bao(buoc='dung')
    import phim
    if nhe:                       # máy vẽ nhanh tự mọc lông từ số liệu trên lưới da, khỏi sinh hàng trăm nghìn sợi
        import xuat_nhanh
        xuat_nhanh.che_do_nhe()
    kg = {'__name__': 'canh', '__file__': tep}
    exec(compile(ma, tep, 'exec'), kg)
    kq = kg['tao']()
    if isinstance(kq, phim.Phim):
        if abs(kq.giay - giay) > 1e-6:
            raise LoiCanh(f'Phim phải dài đúng {giay:g} giây, cảnh đang đặt giay={kq.giay:g}')
        return PhimChay([kq])
    if isinstance(kq, (list, tuple)) and kq and all(isinstance(d, phim.Doan) for d in kq):
        tong = sum(d.giay for d in kq)
        if abs(tong - giay) > 1e-6:
            raise LoiCanh(f'Các đoạn cộng lại phải đúng {giay:g} giây, đang là {" + ".join(f"{d.giay:g}" for d in kq)} = {tong:g}')
        if any(abs(d.giay * 24 - round(d.giay * 24)) > 1e-6 for d in kq):
            raise LoiCanh('Độ dài mỗi đoạn phải tròn khung hình: dùng số chẵn nửa giây, ví dụ 3.5')
        return PhimChay(list(kq))
    raise LoiCanh('tao() phải trả về đối tượng Phim (thiếu "return p"?) hoặc danh sách Doan(...)')


class PhimChay:
    """Phim một hay nhiều đoạn. Blender chỉ giữ được một đoạn nên đoạn nào cần tới mới dựng."""
    def __init__(s, ds):
        import chuyen_canh
        s.ds, s.don = ds, not hasattr(ds[0], 'ham')
        s.K = [d.so_khung for d in ds]; s.vao = [None if s.don else d.vao for d in ds]
        s.duoi = [chuyen_canh.so_duoi(s.vao[i + 1], ds[i + 1].giay) if i + 1 < len(ds) else 0 for i in range(len(ds))]
        s.nhac = {}
        # phim một đoạn không hiệu ứng đi đúng đường cũ
        s.cu = s.don and not ds[0].ct

    def lo(s, i): return 'Đoạn %d: ' % (i + 1) if len(s.ds) > 1 else ''

    def mo(s, i):
        import phim, cat_may
        d = s.ds[i]
        if s.don: p = d
        else:
            if len(s.ds) > 1: bao(buoc='dung', doan=i + 1, so_doan=len(s.ds))
            try: p = phim.Phim(d.boi_canh, giay=d.giay); d.ham(p)
            except Exception as e:
                if n := dong_canh(e): traceback.print_exc(); raise LoiCanh(f'{s.lo(i)}Dòng {n} của canh.py: {type(e).__name__}: {e}')
                raise
        if not p.nv:
            raise LoiCanh(s.lo(i) + 'Cảnh chưa có nhân vật nào (p.them(...))')
        if not p.may:
            raise LoiCanh(s.lo(i) + 'Cảnh chưa có máy quay nào (p.may_theo(...) hoặc p.may_dung(...))')
        loi, sau = nhac(p, 595), i + 1 < len(s.ds)
        if not s.cu and p.ke is None:
            try: loi += p.lap_ke(i, s.vao[i], s.vao[i + 1] if sau else None, s.K[i - 1] if i else 0, s.ds[i + 1].loai if sau else None, s.duoi[i])
            except ValueError as e: raise LoiCanh(s.lo(i) + str(e))
        p.hoan_tat()
        try: loi += cat_may.soi(p, s.vao[i] if i else None, s.vao[i + 1] if sau else None)
        except Exception as e: print('Không soi được cách cắt máy:', repr(e), flush=True)      # chỉ là lời khuyên, không được làm hỏng phim
        s.nhac[i] = [s.lo(i) + x for x in loi]
        for x in s.nhac[i]: print('CẢNH BÁO:', x, flush=True)
        return p

    def xuong(s, kho, rong, cao, mau):
        import chuyen_canh
        return chuyen_canh.Xuong(s.K, s.duoi, s.mo, kho, rong, cao, mau)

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

    def nhanh(s, ra, rong, cao):
        import xuat_nhanh
        n, dau, hinh, tieng, them, nhac_ = len(s.ds), 0, [], [], [], []
        for i in range(n):
            p = s.mo(i); bao(buoc='xuat'); g = ra if i == 0 else os.path.join(ra, f'doan_{i}'); os.makedirs(g, exist_ok=True)
            xuat_nhanh.xuat_canh(p, g, rong, cao, lambda k: bao(xuat=round((i + float(k)) / n, 3)))
            hinh += p.ke or []; tieng += [[t + dau, os.path.abspath(w), *q] for t, w, *q in p.tieng]; nhac_ += s.nhac[i]; dau += s.K[i] / 24
            them.append(['' if i == 0 else f'doan_{i}', os.path.getsize(os.path.join(g, 'canh.bin'))])
        if not s.cu:
            with open(os.path.join(ra, 'phim.json'), 'w', encoding='utf-8') as f: json.dump(dict(khung=len(hinh), doan=[t for t, _ in them], hinh=hinh), f, separators=(',', ':'))
        with open(os.path.join(ra, 'them.json'), 'w', encoding='utf-8') as f:
            json.dump({'tieng': tieng, 'nhac': nhac_, 'dai_bin': them[0][1], **({} if s.cu else {'doan': them})}, f, ensure_ascii=False)


def nhac(p, boi_canh_dai):
    """Những lỗi hay gặp mà nhìn một ảnh không thấy được."""
    import bpy
    ra, buoc = [], [i * .5 for i in range(int(p.giay * 2) + 1)]
    cho = []
    for n in p.nv:
        ten = n.xe.name
        q = [n.s0 + n._s(t) for t in buoc]
        vt = [n._vi_tri(t)[0] for t in buoc]
        if min(q) < 5 or max(q) > boi_canh_dai:
            ra.append(f'{ten} chạy từ mét {min(q):.0f} đến {max(q):.0f}, ngoài đoạn đường 5..{boi_canh_dai}: đổi s hoặc giảm toc_do')
        if any(abs(a) > 3.01 for _, a in n.moc_lan):
            ra.append(f'{ten} ra khỏi làn trống (|lan| phải <= 3)')
        cho.append((ten, vt))
    for i in range(len(cho)):
        for j in range(i + 1, len(cho)):
            gan = min((a - b).length for a, b in zip(cho[i][1], cho[j][1]))
            if gan < 3.2:
                ra.append(f'{cho[i][0]} và {cho[j][0]} có lúc chỉ cách nhau {gan:.1f} m, dễ đâm xuyên nhau')
    if not any(int(m.frame) <= 1 for m in bpy.context.scene.timeline_markers):
        ra.append('Không có máy quay nào bắt đầu từ giây 0')
    return ra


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
        p = nap(tep, giay)
        p.anh(os.path.join(d, 'xem_thu.png'), min(round(t * 24), sum(p.K) - 1), 640, 360, 8)
        bao(buoc='xong')
    elif viec == 'xuat':
        rong, cao, mau, giay = int(a[2]), int(a[3]), int(a[4]), float(a[5])
        p = nap(tep, giay)
        bao(buoc='render', tong=sum(p.K))
        if p.cu:
            p.mo(0).xuat('phim', rong=rong, cao=cao, mau=mau, thu_muc=d)
        else:
            import phim
            kho, mp4 = os.path.join(d, 'phim'), os.path.join(d, 'phim.mp4')
            x = p.xuong(kho, rong, cao, mau)
            phim.ghep(kho, mp4[:-4] + '_tam.mp4', x.xuat(phim.nguyen_ven), sum(p.K) / 24); os.replace(mp4[:-4] + '_tam.mp4', mp4)
            bao(bia=x.bia)
        bao(buoc='xong')
    elif viec == 'nhanh':
        rong, cao, giay, ra = int(a[2]), int(a[3]), float(a[4]), os.path.abspath(a[5])
        os.makedirs(ra, exist_ok=True)
        nap(tep, giay, nhe=True).nhanh(ra, rong, cao)
        bao(buoc='xong')
    else:
        raise LoiCanh('Lệnh không hợp lệ')


if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr):
        o.reconfigure(encoding='utf-8', errors='replace')
    try:
        main(sys.argv[1:])
    except LoiCanh as e:
        bao(loi=str(e), tai_canh=True); sys.exit(3)
    except Exception as e:
        # Lỗi có dòng nằm trong canh.py thì Claude sửa được; ngược lại là lỗi máy hoặc bộ công cụ.
        dong = dong_canh(e)
        traceback.print_exc()
        bao(loi=(f'Dòng {dong} của canh.py: ' if dong else '') + f'{type(e).__name__}: {e}', tai_canh=bool(dong)); sys.exit(3)
