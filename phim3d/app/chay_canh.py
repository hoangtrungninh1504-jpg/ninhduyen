"""Chạy tệp cảnh do Claude viết: kiểm tra cú pháp an toàn, dựng cảnh rồi xem thử một ảnh hoặc xuất phim.

    python chay_canh.py xem  <canh.py> <giay xem> <giay phim> [rong cao] -> xem_thu.png cạnh canh.py
    python chay_canh.py bang <canh.py> <rong> <cao> <giay phim>      -> phan_canh_tho.json, cu_01.png...: mỗi cú máy một ảnh
    python chay_canh.py xuat <canh.py> <rong> <cao> <mau> <giay phim> -> phim/f_0001.png..., phim.mp4
    python chay_canh.py nhanh <canh.py> <rong> <cao> <giay phim> <thu muc> -> canh.json, canh.bin, them.json cho máy vẽ nhanh, tieng_phim.wav cạnh canh.py nếu cảnh có âm thanh

Dòng bắt đầu bằng @@NTV là JSON cho app đọc; các dòng khác là nhật ký của Blender.
"""
import ast, json, math, os, sys, traceback
from concurrent.futures import ThreadPoolExecutor

APP = os.path.dirname(os.path.abspath(__file__))
NGUON = os.path.join(os.path.dirname(APP), 'nguon')
CHO_NHAP = {'phim': {'Phim', 'Vector', 'CAM_XUC'}, 'math': None, 'random': None}
CAM_TEN = {'open', 'exec', 'eval', 'compile', '__import__', 'getattr', 'setattr', 'delattr', 'globals', 'locals',
           'vars', 'input', 'breakpoint', '__builtins__', '__loader__', '__spec__', 'help', 'exit', 'quit'}
APP_TU_GOI = {'xuat', 'anh', 'hoan_tat', 'khop_loi', 'ke_hoach_am', 'lam_tieng', 'nhac_am', 'am_kho', 'thieu_tieng'}


class LoiCanh(Exception):
    pass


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


def nap(tep, giay, nhe=False, ti_le=16 / 9):
    with open(tep, encoding='utf-8') as f:
        ma = f.read()
    kiem_ma(ma)
    sys.path.insert(0, NGUON)
    os.chdir(os.path.dirname(os.path.abspath(tep)))      # để 'giong_1.wav' trong cảnh trỏ đúng thư mục việc
    bao(buoc='dung')
    import phan_canh, phim
    phim.TI_LE = ti_le; phim.KIEU_QUAY = kieu_quay(tep); phan_canh.theo_doi(phim)
    if nhe:                       # máy vẽ nhanh tự mọc lông từ số liệu trên lưới da, khỏi sinh hàng trăm nghìn sợi
        import xuat_nhanh
        xuat_nhanh.che_do_nhe()
        import do_vat
        do_vat.noi_xuat_nhanh()
    kg = {'__name__': 'canh', '__file__': tep}
    exec(compile(ma, tep, 'exec'), kg)
    p = kg['tao']()
    if not isinstance(p, phim.Phim):
        raise LoiCanh('tao() phải trả về đối tượng Phim (thiếu "return p"?)')
    if not p.nv:
        raise LoiCanh('Cảnh chưa có nhân vật nào (p.them(...))')
    if not p.may:
        p.dao_dien()              # cảnh không tả máy quay: app tự dựng chuỗi cú theo kiểu người dùng chọn
    if abs(p.giay - giay) > 1e-6:
        raise LoiCanh(f'Phim phải dài đúng {giay:g} giây, cảnh đang đặt giay={p.giay:g}')
    return p


def am_quen(p):
    """Âm người dùng tự tay chọn từ kho mà cảnh chưa gọi tới; None khi đủ."""
    co = set(p.am_kho())
    ds = [f'"{m.get("ten")}" (mã {k})' for k, m in p._mon.items() if m.get('chon') and k not in co]
    return f'Cảnh chưa dùng âm người dùng tự tay chọn từ kho: {", ".join(ds)}. Đặt đủ các âm này vào chỗ hợp nhất, giữ nguyên phần còn lại' if ds else None


def nhac(p, boi_canh_dai):
    """Những lỗi hay gặp mà nhìn một ảnh không thấy được."""
    import bpy
    p.hoan_tat()      # tốc độ khi phanh, pha hành động, dốc, cụng vè chỉ dò được khi đã tính xong chuyển động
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
            if gan < 2.6:
                ra.append(f'{cho[i][0]} và {cho[j][0]} có lúc chỉ cách nhau {gan:.1f} m, dễ đâm xuyên nhau')
    if not any(int(m.frame) <= 1 for m in bpy.context.scene.timeline_markers):
        ra.append('Không có máy quay nào bắt đầu từ giây 0')
    p.khop_loi()
    return ra + [s for s in [am_quen(p)] if s] + p.nhac_am + p.kho_tn.canh_bao() + p.nhac_hu


def phan_canh_cua(p, tep, ti_le):
    """Số liệu cho bảng phân cảnh, phụ đề, ảnh bìa. Hỏng thì phim vẫn ra, chỉ thiếu những thứ đó."""
    import phan_canh
    try:
        with open(tep, encoding='utf-8') as f:
            return phan_canh.so_lieu(p, f.read(), ti_le)
    except Exception:
        traceback.print_exc()
        return dict(cu=[], loi=[], nhac=[], bia=p.giay / 2)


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
        for s in nhac(p, 595) + phan_canh_cua(p, tep, rong / cao)['nhac']:
            print('CẢNH BÁO:', s, flush=True)
        p.anh(os.path.join(d, 'xem_thu.png'), t=min(t, giay - 1 / 24), rong=rong, cao=cao, mau=8)
        bao(buoc='xong')
    elif viec == 'bang':
        rong, cao, giay = int(a[2]), int(a[3]), float(a[4])
        p = nap(tep, giay, ti_le=rong / cao)
        x = phan_canh_cua(p, tep, rong / cao)
        for i, c in enumerate(x['cu']):
            p.anh(os.path.join(d, f'cu_{i + 1:02d}.png'), t=c['anh'], rong=rong, cao=cao, mau=8)
        ghi_json(d, x)
        bao(buoc='xong')
    elif viec == 'xuat':
        rong, cao, mau, giay = int(a[2]), int(a[3]), int(a[4]), float(a[5])
        p = nap(tep, giay, ti_le=rong / cao)
        ghi_json(d, phan_canh_cua(p, tep, rong / cao))
        if os.environ.get('NTV_DOI_AM') == '1' and am_quen(p):      # hỏi trước khi vẽ hàng giờ
            bao(loi=am_quen(p), tai_canh=True, thieu_am=True)
            sys.exit(3)
        bao(buoc='render', tong=int(p.giay * 24))
        p.xuat('phim', rong=rong, cao=cao, mau=mau, thu_muc=d)
        bao(buoc='xong', nhac_am=p.nhac_am, am_kho=p.am_kho())
    elif viec == 'nhanh':
        rong, cao, giay, ra = int(a[2]), int(a[3]), float(a[4]), os.path.abspath(a[5])
        p = nap(tep, giay, nhe=True, ti_le=rong / cao)
        loi_nhac = nhac(p, 595)
        for s in loi_nhac:
            print('CẢNH BÁO:', s, flush=True)
        import xuat_nhanh
        p.hoan_tat()
        bao(buoc='xuat')
        os.makedirs(ra, exist_ok=True)
        # trộn tiếng chỉ dùng số liệu nên chạy cùng lúc với việc chuyển cảnh, xem thử ảnh không phải chờ thêm
        with ThreadPoolExecutor(1) as tho:
            am = tho.submit(p.lam_tieng, d, p.ke_hoach_am())
            xuat_nhanh.xuat_canh(p, ra, rong, cao, lambda k: bao(xuat=round(float(k), 3)))
            tieng = [[t, os.path.abspath(w)] for t, w in am.result()]
        for s in p.nhac_am:
            if s not in loi_nhac:
                loi_nhac.append(s)
        pc = phan_canh_cua(p, tep, rong / cao)
        for s in pc['nhac']:
            print('CẢNH BÁO:', s, flush=True)
        loi_nhac += pc.pop('nhac')
        with open(os.path.join(ra, 'them.json'), 'w', encoding='utf-8') as f:
            json.dump({'tieng': tieng, 'nhac': loi_nhac, 'phan_canh': pc, 'nhac_am': p.nhac_am, 'am_kho': p.am_kho(), 'am_quen': am_quen(p), 'thieu_tieng': p.thieu_tieng, 'dai_bin': os.path.getsize(os.path.join(ra, 'canh.bin'))}, f, ensure_ascii=False)
        bao(buoc='xong')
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
        dong = [f for f in traceback.extract_tb(e.__traceback__) if os.path.basename(f.filename) == 'canh.py']
        traceback.print_exc()
        bao(loi=(f'Dòng {dong[-1].lineno} của canh.py: ' if dong else '') + f'{type(e).__name__}: {e}', tai_canh=bool(dong)); sys.exit(3)
