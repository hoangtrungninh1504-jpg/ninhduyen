"""Bảng phân cảnh và phụ đề: đọc lại cảnh vừa dựng để biết phim có những cú máy nào, ai nói câu gì lúc nào.

    phan_canh.theo_doi(phim)            # gọi trước tao(): ghi lại mọi câu nói
    phan_canh.so_lieu(p, tep_canh)      # gọi sau hoan_tat(): {'cu': [...], 'loi': [...], 'nhac': [...], 'bia': giây}

Không đổi hình hay chuyển động. Chỉ nhìn kết quả (mốc máy, vị trí thật) nên thêm kiểu máy quay mới vẫn đọc đúng.
Máy quay có ['kieu'] thì bảng ghi tên đó.
"""
import bpy, functools, inspect, math, re
from mathutils import Vector

LOI = []                   # [{tu, den, ai, chu | tep}] theo thứ tự gọi
_dang = [0]                # noi() có giọng đọc tự gọi noi_theo_tieng() bên trong: chỉ ghi lần ngoài cùng
TEN_MAY = {'theo': 'Máy chạy theo', 'dung': 'Máy đứng yên'}
KHUON = re.compile(r'^\s*#\s*CÚ\s*(\d+)\s*\|\s*([\d.,]+)\s*(?:-|–|tới|đến)\s*([\d.,]+)\s*(?:s|giây)?\s*\|(.*)$', re.I | re.M)


def theo_doi(phim):
    LOI.clear(); N = phim.NhanVat
    if getattr(N, '_da_theo_doi', False): return
    N._da_theo_doi = True

    def boc(goc, khoa):
        cach_goi = inspect.signature(goc); o_loi = list(cach_goi.parameters)[2]      # 'loi' hoặc 'tep_wav'

        @functools.wraps(goc)
        def ham(s, *a, **k):
            _dang[0] += 1
            try: den = goc(s, *a, **k)
            finally: _dang[0] -= 1
            if not _dang[0]:
                g = cach_goi.bind(s, *a, **k); g.apply_defaults(); g = g.arguments; t, x = g['t'], g[o_loi]
                ten = str(getattr(s, 'ten', '')).split(' trên ')
                LOI.append({'tu': round(float(t), 3), 'den': round(float(den), 3), 'ai': ten[-1] if g.get('_xe') else ten[0], khoa: str(x)})
                LOI[-1]['nv'] = s
            return den
        return ham
    N.noi, N.noi_theo_tieng = boc(N.noi, 'chu'), boc(N.noi_theo_tieng, 'tep')


def ghi_hat(nv, ai, tu, den, chu, ds=()):
    """Một câu hát của p.hat: lên phụ đề như lời nói, và soi xem có thấy mặt người hát không."""
    LOI.append({'tu': round(float(tu), 3), 'den': round(float(den), 3), 'ai': ai, 'chu': chu, 'hat': True, 'nv': nv, 'ds': list(ds)})


def bang_viet(ma):
    """Các dòng '# CÚ 1 | 0-2.2 | cỡ cảnh | máy | kể gì' Claude ghi đầu tệp cảnh."""
    so = lambda x: float(x.replace(',', '.'))
    ra = []
    for _, a, b, c in KHUON.findall(ma):
        try: ra.append(dict(tu=so(a), den=so(b), o=[x.strip()[:200] for x in c.split('|')]))
        except ValueError: pass
    return ra


class _Nhin:
    """Chiếu nhân vật lên khung hình ở một giây bất kỳ."""
    def __init__(s, p, ti_le):
        s.p, s.sc, s.ti_le, s.bo = p, bpy.context.scene, ti_le, {}; s.dv = {n.mat.name: n for n in p.nv if getattr(n, 'la_nguoi', False)}; s.dv.update({n.xe.name: n for n in s.dv.values()})      # diễn viên có tay chân tự cho biết mắt ở đâu
        so = lambda ten: re.sub(r'\.\d+$', '', ten); s.goc_thu = set()      # hai nhân vật cùng loại: Blender thêm đuôi .001
        for n in p.nv:
            m = [o for o in n.xe.children_recursive if o.type == 'MESH']
            for o in {n.mat, n.xe}:
                mat = [q for q in o.children_recursive if re.search(r'(_hoc_mat|_MATDEN)_[PT]$', so(q.name))]
                # thú ngồi trên xe biết nói: mắt thú nằm dưới gốc thú, mắt xe thì không
                s.bo[o.name] = [q for q in mat if so(q.name).startswith(so(o.name).rsplit('_', 1)[0]+'_')] or mat
            s.bo[n.xe.name, 'than'] = m
            if so(n.mat.name).endswith('_THU'): s.goc_thu.add(n.mat.name)

    def den(s, t):
        f = min(s.p.so_khung, 1+max(0, round(t*24))); s.sc.frame_set(f)
        may = next((m.camera for m in sorted(s.sc.timeline_markers, key=lambda m: -m.frame) if m.camera and m.frame <= f), None) or s.sc.camera
        s.may = may; s.dg = dg = bpy.context.evaluated_depsgraph_get(); e = may.evaluated_get(dg)
        P = e.calc_matrix_camera(dg, x=round(1000*s.ti_le), y=1000); s.V = P @ e.matrix_world.inverted(); s.mat_may = e.matrix_world.translation.copy()
        s.lens = e.data.lens; return s

    def diem(s, v):
        q = s.V @ Vector((*v, 1.)); return (q.x/q.w*.5+.5, q.y/q.w*.5+.5) if q.w > .05 else None

    def mat(s, goc):
        """Ô chữ nhật quanh mặt (trái, dưới, phải, trên; 0..1) và mặt có quay về máy không. None khi ở sau máy."""
        if goc.name in s.dv:
            m, len_, truoc = s.dv[goc.name].truc_mat(s.sc.frame_current); thap = -1.15
        else:
            m = [o.matrix_world.translation for o in s.bo[goc.name]]
            if len(m) < 2: return None
            len_, truoc, thap = goc.matrix_world.col[2].to_3d().normalized(), -goc.matrix_world.col[1].to_3d().normalized(), -1.3 if goc.name in s.goc_thu else -.72
        c = (m[0]+m[1])/2; r = (m[0]-m[1]).length; ngang = (m[1]-m[0])/max(r, 1e-6)
        q = [s.diem(c+ngang*(a*r)+len_*(b*r)) for a in (-1, 1) for b in (thap, .7)]
        if any(x is None for x in q): return None
        return min(x for x, _ in q), min(y for _, y in q), max(x for x, _ in q), max(y for _, y in q), truoc.dot((s.mat_may-c).normalized())

    def thay_mat(s, goc, nv):
        """Phần mặt (0..1) thấy được từ máy: chín điểm trên mặt còn trong hình và không bị nhân vật khác che. Kèm tên con che nhiều nhất. Nhà cửa, cây cối không tính, bộ máy quay đã lo."""
        if goc.name in s.dv: m, len_, truoc = s.dv[goc.name].truc_mat(s.sc.frame_current)
        else:
            m = [o.matrix_world.translation for o in s.bo[goc.name]]
            if len(m) < 2: return None
            len_, truoc = goc.matrix_world.col[2].to_3d().normalized(), -goc.matrix_world.col[1].to_3d().normalized()
        c = (m[0]+m[1])/2; r = (m[0]-m[1]).length; ngang = (m[1]-m[0])/max(r, 1e-6); cua_ai = {}; thay, che = 0, {}
        if truoc.dot((s.mat_may-c).normalized()) < .1: return 0., None      # quay lưng
        for n in s.p.nv:
            for o in (n.xe, n.mat, *n.xe.children_recursive): cua_ai[o.name] = n
        for a in (-.6, 0, .6):
            for b in (-.75, -.25, .25):
                v = c+ngang*(a*r)+len_*(b*r)+truoc*(.15*r); q = s.diem(v)
                if not q or not (0 < q[0] < 1 and 0 < q[1] < 1): continue
                d = v-s.mat_may; xa = d.length; h = d/max(xa, 1e-6); tu = s.mat_may.copy(); ai = None
                for _ in range(12):      # đi xuyên qua chính mình và vật không vẽ
                    con = xa-(tu-s.mat_may).length-.02
                    if con <= 0: break
                    trung, p, _, _, o, _ = s.sc.ray_cast(s.dg, tu, h, distance=con)
                    if not trung: break
                    n = cua_ai.get(o.name)
                    if n is not None and n is not nv and not o.hide_render: ai = n; break
                    tu = p+h*.005
                if ai is None: thay += 1
                else: che[str(ai.ten)] = che.get(str(ai.ten), 0)+1
        return thay/9, max(che, key=che.get) if che else None

    def than(s, n):
        q = [s.diem(o.matrix_world @ Vector(v)) for o in s.bo[n.xe.name, 'than'] for v in o.bound_box]
        q = [x for x in q if x]
        return (min(x for x, _ in q), min(y for _, y in q), max(x for x, _ in q), max(y for _, y in q)) if q else None


def s_da_nhac(N): return bool(N.may and N.may.get('da_nhac'))      # bộ máy quay đã cảnh báo cú này


def _trong(m): return bool(m) and m[0] > -.02 and m[2] < 1.02 and m[1] > -.02 and m[3] < 1.02


def _co(cao):
    return 'Toàn cảnh' if cao < .42 else 'Toàn thân' if cao < 1.0 else 'Trung cảnh' if cao < 1.55 else 'Cận cảnh'


def _nua_rong(chu, ti_le):
    """Nửa bề ngang phụ đề, tính theo bề ngang hình. Cỡ chữ và lề giống khoChu trong app/hau_ky.mjs."""
    em, le = (.064, .1) if ti_le < .8 else (.056/ti_le, .07) if ti_le < 1.3 else (.058/ti_le, .12)
    return min(.5-le, len(chu)*em*.28)


def _cho_chu(p, tu, den, nua):
    """Khoảng cao [đáy, đỉnh] (0 đáy hình, 1 đỉnh hình) của các chữ nảy hiện cùng lúc và cùng cột với phụ đề."""
    import hieu_ung
    hy = hieu_ung._nua_cao(); ra = []
    for c in getattr(p, '_chu', ()):
        if c['tai'] is not None or 'K' not in c or min(den, c['t']+c['dai'])-max(tu, c['t']) < .1: continue
        k = c['K']; x, y = c['cho'][0]*.8889, c['cho'][1]*hy; rong = hieu_ung.xep_chu(c['loi'], p._kho_chu)[1]*k/2
        if abs(x)/1.7778-rong/1.7778 < nua: ra.append(((y-.42*k)/hy/2+.5, (y+.84*k)/hy/2+.5))
    return ra


def so_lieu(p, ma='', ti_le=16/9, dau=0., cuoi=True):
    """dau: đoạn này bắt đầu ở giây nào của phim; bảng viết và kết quả đều theo giờ cả phim. cuoi: đoạn cuối cùng."""
    p.hoan_tat(); sc = bpy.context.scene; giay = p.so_khung/24
    moc = {max(0., (m.frame-1)/24): m.camera for m in sorted(sc.timeline_markers, key=lambda m: m.frame) if m.camera and m.frame <= p.so_khung}
    ho = min(moc, default=0.)
    if ho > 0: moc[0.] = p.may[0]      # chưa tới cú đầu thì phim dùng máy đặt đầu tiên
    t = sorted(moc); viet = [dict(v, tu=v['tu']-dau, den=v['den']-dau) for v in bang_viet(ma) if -.3 < v['tu']-dau < giay-.3 or not dau and cuoi]; cu, loi, nhac = [], [], []
    if ho > 0: nhac.append((0, f'giây 0 đến {ho:.1f} chưa có cú máy, đặt tu=0 cho cú đầu'))
    lop = [c for c in bpy.context.view_layer.layer_collection.children if c.collection.name.startswith('BOI_CANH') and not c.exclude]
    nho = sc.frame_current, sc.camera; N = _Nhin(p, ti_le); diem = []
    try:
        for c in lop: c.exclude = True          # chỉ cần nhân vật và máy: bỏ bối cảnh cho nhanh
        for i, a in enumerate(t):
            b = t[i+1] if i+1 < len(t) else giay; giua = (a+b)/2; N.den(giua); o = moc[a]
            than = [(n, N.than(n)) for n in p.nv]; than = [(n, q) for n, q in than if q and q[2] > 0 and q[0] < 1 and q[3] > 0 and q[1] < 1]
            chinh = max(than, key=lambda x: min(x[1][3], 1)-max(x[1][1], 0)+min(x[1][2], 1)-max(x[1][0], 0), default=None)
            kieu = str(o.get('kieu') or ('dung' if o.name.startswith('May_dung') else 'theo'))
            m = N.mat(chinh[0].mat) if chinh else None
            c = dict(tu=round(a, 3), den=round(b, 3), anh=round(min(giua, giay-1/24), 3), may=TEN_MAY.get(kieu, kieu.replace('_', ' ')), tieu_cu=round(N.lens), co=_co(chinh[1][3]-chinh[1][1]) if chinh else 'Cảnh trống', ai=[str(n.ten) for n, _ in than])
            v = next((v for v in viet if abs(v['tu']-a) <= .3), None)
            if v: c['ke'] = v['o'][-1] if v['o'] else ''
            cu.append(c)
            if _trong(m) and m[4] > .25: diem.append(((m[3]-m[1])*(.6 if chinh[0].mat['nham_mat'] > .4 else 1)*min(1., m[4]+.3), c['anh']))
        for q in LOI:
            # câu đọc nhanh hơn cho kịp câu sau thì xong sớm hơn lúc cảnh gọi noi()
            v = next((v for v in p._loi if 'chu' in q and v.get('chu') == q['chu'] and v['nv'] is q['nv'] and round(float(v['t']), 3) == q['tu']), None)
            if v: q['den'] = round(v['t']+v['dai'], 3)
            nv = q['nv']; goc = nv.xe if q['ai'] == str(nv.ten).split(' trên ')[-1] and nv.thu and not nv.xe_cam else nv.mat
            x = {k: v for k, v in q.items() if k not in ('nv', 'ds')}; giua = min((q['tu']+q['den'])/2, giay-1/24); loi.append(x)
            if q['tu'] >= giay: nhac.append((0, f'giây {q["tu"]:.1f}: câu của {q["ai"]} bắt đầu sau khi phim hết')); continue
            N.den(max(0., giua)); m = N.mat(goc)
            if len(q.get('ds') or ()) > 1: m = max((N.mat(x_.mat) for x_ in q['ds']), key=lambda w: w[4] if w and w[0] < .95 and w[2] > .05 and w[1] < .95 and w[3] > .05 else -2)      # cả nhóm hát: thấy rõ một người là được
            if not (m and m[0] < .95 and m[2] > .05 and m[1] < .95 and m[3] > .05): nhac.append((1, f'giây {giua:.1f}: {q["ai"]} đang nói nhưng mặt không ở trong hình, quay cú đó về {q["ai"]} hoặc dời câu nói'))
            elif m[4] < .1: nhac.append((2, f'giây {giua:.1f}: {q["ai"]} đang nói mà quay lưng về máy'))
            elif m[4] < .42 and not s_da_nhac(N): nhac.append((2, f'giây {giua:.1f}: {q["ai"]} đang nói mà mặt quay ngang gần hết, đưa máy ra chếch phía trước'))
            # mặt người nói có bị con khác che không: xem vài lúc trong câu
            a, b = q['tu'], min(q['den'], giay-1/24); k = max(2, min(7, round((b-a)/.5))); do = []
            for i in range(k):
                u = a+(b-a)*(i+.5)/k; N.den(u); w = N.thay_mat(goc, nv)
                if w: do.append((u, *w))
            if do: x['thay'] = [[round(u-a, 2), round(w, 2)] for u, w, _ in do]      # giây tính từ đầu câu
            bi = [d for d in do if d[2] and d[1] < .5]
            if bi and len(bi) >= max(1, .3*len(do)): ten = [d[2] for d in bi]; nhac.append((1, f'giây {bi[0][0]:.1f} tới {bi[-1][0]:.1f}: {q["ai"]} đang nói mà {max(set(ten), key=ten.count)} đứng che quá nửa mặt, dời chỗ đứng cho hai mặt lệch nhau, hoặc đổi goc, ben của cú đó'))
            N.den(max(0., giua))
            # phụ đề nằm dưới; mặt ai chiếm chỗ đó mà phía trên trống thì đưa chữ lên trên
            mat = [w for w in (N.mat(n_) for nv_ in p.nv for n_ in {nv_.mat, nv_.xe} if not (n_ is nv_.xe and nv_.thu and nv_.xe_cam)) if w and w[2] > .1 and w[0] < .9 and w[4] > .1]
            duoi = .30 if ti_le < 1 else .17
            # chữ nảy trên hình (p.chu) đang nằm phía nào thì phụ đề tránh phía đó trước: hai lớp chữ chồng nhau thì không đọc được gì
            chu = _cho_chu(p, q['tu'], max(q['den']+.25, q['tu']+.8), _nua_rong(q.get('chu', ''), ti_le))
            gia_duoi = any(w[1] < duoi and w[3] > .02 for w in mat)+2*any(y0 < duoi for y0, _ in chu)
            gia_tren = any(w[3] > .83 and w[1] < 1 for w in mat)+2*any(y1 > .83 for _, y1 in chu)
            if gia_tren < gia_duoi: x['tren'] = True
    finally:
        for c in lop: c.exclude = False
        sc.frame_set(nho[0]); sc.camera = nho[1]
    ds = sorted(loi, key=lambda q: q['tu'])
    for a, b in zip(ds, ds[1:]):
        if a['den']-b['tu'] > .35: nhac.append((1, f'giây {b["tu"]:.1f}: {b["ai"]} nói chồng lên câu của {a["ai"]} (câu trước xong ở giây {a["den"]:.1f}), dời câu sau'))
    if cuoi and ds and giay-.3 < max(q['den'] for q in ds) and giay >= 3: nhac.append((2, f'câu cuối xong ở giây {max(q["den"] for q in ds):.1f}, sát lúc hết phim: chừa ít nhất 0,8 giây'))
    if giay >= 8:
        for c in cu:
            if c['den']-c['tu'] > 4.6: nhac.append((3, f'giây {c["tu"]:.1f} đến {c["den"]:.1f}: một cú máy dài {c["den"]-c["tu"]:.1f} giây, chia thành 2 cú khác cỡ cảnh'))
    if ma and not bang_viet(ma): nhac.append((3, 'thiếu bảng phân cảnh: thêm các dòng "# CÚ 1 | 0-2.2 | cỡ cảnh | máy | kể gì" ở đầu tệp'))
    elif viet and any(not any(abs(v['tu']-c['tu']) <= .3 for v in viet) for c in cu): nhac.append((3, 'bảng phân cảnh ở đầu tệp không khớp giây với các cú máy, sửa lại cho đúng'))
    for x in (*cu, *loi):
        for k in ('tu', 'den', 'anh'):
            if k in x: x[k] = round(x[k]+dau, 3)
    return dict(cu=cu, loi=loi, bia=dau+(max(diem)[1] if diem else round(giay/2, 3)), nhac=[s for _, s in sorted(nhac, key=lambda x: x[0])[:8]])
