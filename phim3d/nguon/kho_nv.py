"""Kho nhân vật có tay chân: gom mọi mẫu, dựng theo tên hoặc theo công thức."""
import re


def _kho():
    import goc_nguoi as nguoi, goc_thu as con_vat, goc_may as may_moc
    d = {}
    for m, f in ((nguoi, nguoi.dung_nguoi), (con_vat, con_vat.dung_mau), (may_moc, may_moc.dung_mau)):
        for k, ct in m.MAU.items(): d[k] = (f, ct)
    return d


def _ghep():
    """{mã hoặc tên: (mô đun, công thức)} của các phiên Người, Con vật, Robot và đồ vật sống."""
    import nguoi, con_vat, may_moc
    d = {}
    for m in (nguoi, con_vat, may_moc):
        for k, ct in m.MAU.items(): d[k] = m, (k if m is con_vat else {**ct, 'ma': ct.get('ma') or k}), (ct.get('ten') if isinstance(ct, dict) else None) or k
    return d


def _loai(tep):
    import json, os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), tep), encoding='utf-8') as f: return list(json.load(f)['loai'])
def _khoa(x): import unicodedata; return re.sub(r'\W+', '_', ''.join(c for c in unicodedata.normalize('NFD', str(x).lower().replace('đ', 'd')) if not unicodedata.combining(c))).strip('_')


def tim(ma):
    d = _ghep(); k = _khoa(ma)
    import phim; r = phim._mon_rieng().get(ma) if isinstance(ma, str) and ma.startswith('nv_') else None      # nhân vật người dùng tạo trong app
    if r and r.get('nhom') == 'nhan_vat' and r.get('loai') in NGAN_APP: return ma, None, {'loai': r['loai'], 'ten': r.get('ten'), 'gia_tri': dict(r.get('gia_tri') or {}), 'ma': ma}, r.get('ten') or ma
    for a, (m, ct, ten) in d.items():
        if k in (_khoa(a), _khoa(ten), _khoa(m.MAU[a].get('ma') or a)): return a, m, ct, ten


def _cam(t, ct):
    v = {**ct, **(ct.get('gia_tri') or {})} if isinstance(ct, dict) else {}; t.cam = {b: v.get(k) for b, k in (('T', 'cam_trai'), ('P', 'cam_phai'))}; return t      # đang cầm gì


def _dinh_so(r):
    """Chỏm đầu, kể cả tai, cao bao nhiêu; không kể ăng ten mảnh ở giữa, đuôi phía sau."""
    import bpy, numpy as np, nv_ghep
    bpy.context.view_layer.update(); ds = [o for o, _ in r['da']]; ds += [q for o, k in r['cung'] if k == 'dau' for q in (o, *o.children_recursive) if q.type == 'MESH']; V = np.concatenate([nv_ghep._dinh(o) for o in ds]); c = V[:, 2].max(); g = (abs(V[:, 0]) > .025*c) & (abs(V[:, 1]) < .14*c); return float(V[g if g.any() else slice(None), 2].max())
def _dai_can(o, h, dau, y0):
    """Thú đầu to thì cán ô dài thêm cho tán ở trên đầu. dau: chỏm đầu cao hơn vai bao nhiêu; cán ô lúc dựng nằm dọc trục y, tán ở phía -y."""
    import numpy as np
    them = min(1.2*h, max(0., dau+.07*h-.52*h)); o['o_h'] = float(h)
    if them < .01: return
    V = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); z = (y0-V[:, 1]-o.location.y)/h; V[:, 1] -= them*np.clip((z-.10)/.35, 0, 1); o.data.vertices.foreach_set('co', V.ravel()); o.data.update()


def _gan_do(r, m, ct, ma, col):
    """Thú, robot hai chân khai cam_phai, cam_trai: gắn món đó vào tay như người. Dáng dựng của chúng cũng dang hai tay ngang nên dùng chung cách đặt."""
    import nguoi, chung, phim
    from types import SimpleNamespace
    if m is nguoi or not isinstance(ct, dict): return r
    v = {**ct, **(ct.get('gia_tri') or {})}; kh = r['khop']; ten = ct.get('ten') or ma
    for tay, k in (('P', v.get('cam_phai')), ('T', v.get('cam_trai'))):
        if not k or k == 'khong': continue
        if k not in nguoi.CAM: phim.canh_bao(f"{ten}: không có món cầm '{k}'; có: {', '.join(nguoi.CAM)}"); continue
        a, b = kh.get('co_tay_'+tay), kh.get('ban_tay_'+tay)
        if k == 'dan_ghita' or a is None or b is None or kh.get('goi_'+tay) is None or abs(b[2]-a[2]) > .5*abs(b[0]-a[0]) or r.get('loai') == 'bon_chan': phim.canh_bao(f"{ten} không cầm được '{k}'"+(': đàn ghi ta chỉ người đeo được' if k == 'dan_ghita' else ' vì không có bàn tay cầm nắm')); continue
        h = min(1.1, max(.5, _dinh_so(r)/1.6)); x = nguoi.vat_cam(SimpleNamespace(hk=h, xt=abs(b[0])-.074*h+.25*abs(b[0]-a[0]), ys=b[1], zs=b[2], ct={q: w for q, w in v.items() if q in ('mau_vat', 'mau_vat2')}), k, tay, col, lambda q: f'{ma}_{q}')
        if x and k == 'o': _dai_can(x[0], h, _dinh_so(r)-kh['vai_'+tay][2], b[1])
        if x: r = {**r, 'cung': [*r['cung'], x]}
    return r


def dung(ma, col):
    """-> (thân đã nặn, tên, mã gốc)."""
    if isinstance(ma, str) and (g := tim(ma)) and g[1] is None: ma = g[2]
    d = _kho()
    if isinstance(ma, dict) and ma.get('giong') in d:
        f, ct = d[ma.get('giong', 'na')]; ct = {**ct, **{k: ({**ct[k], **v} if isinstance(v, dict) and isinstance(ct.get(k), dict) else v) for k, v in ma.items() if k != 'giong'}}; return f(ct), ct['ten'], _khoa(ma.get('ma', ct['ten']))
    if isinstance(ma, str) and ma in d: f, ct = d[ma]; return f(ct), ct['ten'], ma
    if isinstance(ma, dict):      # công thức riêng: nguoi (có tuoi, toc, ao...), con vật, robot, đồ vật (có loai)
        import nguoi, con_vat, may_moc, kho_dem, nv_ghep
        co = {**ma}; goc = tim(co.pop('mau')) if isinstance(co.get('mau'), str) else None; loai = co.get('loai')
        if goc: m = goc[1]; g0 = m.MAU[goc[0]]; ct = {**g0, **co} if m is nguoi else {**g0, **{k: v for k, v in co.items() if k != 'gia_tri'}, 'gia_tri': {**(g0.get('gia_tri') or {}), **(co.get('gia_tri') or {})}}
        else: m = nguoi if loai in (None, 'nguoi') else con_vat if loai in _loai('tuy_chon_con_vat.json') else may_moc if loai in _loai('tuy_chon_may_moc.json') else None; ct = co
        if m is None: raise ValueError(f"không có loại nhân vật '{loai}'; có: nguoi, {', '.join(_loai('tuy_chon_con_vat.json') + _loai('tuy_chon_may_moc.json'))}")
        ten = str(ct.get('ten') or 'Nhân vật mới')[:40]; k = _khoa(ct.get('ma') or ten) or 'nv_moi'; ct = {**ct, 'ma': k}; return _cam(nv_ghep.Ghep(_gan_do(kho_dem.nhan_vat(m.__name__, ct, col), m, ct, k, col), k), ct), ten, k
    g = tim(ma)
    if not g:
        import difflib; co = {_khoa(x): x for a, (_, _, t) in _ghep().items() for x in (a, t)}; co.update({k: k for k in d}); q = difflib.get_close_matches(_khoa(ma), co, 4, .45)
        raise ValueError(f"không có nhân vật '{ma}'" + (f", tên gần giống: {', '.join(co[x] for x in q)}" if q else '') + '. Nếu thay bằng con khác hay món khác thì phải nói rõ cho người dùng biết')
    a, m, ct, ten = g; import nv_ghep
    import kho_dem; return _cam(nv_ghep.Ghep(kho_dem.nhan_vat(m.__name__, ct, col), _khoa(a)), ct), ten, _khoa(a)


def them(phim, ma, s, ngang, quay, co, ten):
    import chung, dien_vien
    if not 0 <= s <= phim.dai: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {phim.dai:.0f}')
    with chung.canh_rieng(phim.cot):
        t, ten0, goc = dung(ma, phim.cot); co_ten = {n.xe.name for n in phim.nv}; m = goc; i = 2
        while m in co_ten: m = f'{goc}{i}'; i += 1
        n = dien_vien.DienVien(phim, t, ten or ten0, m, s, ngang, quay, co)
    phim.nv.append(n); return n


# ───────── bảng cho app: ô chọn, xưởng tạo nhân vật ─────────
NGAN_APP = {'nguoi': 'Người', 'hai_chan': 'Thú đi hai chân', 'bon_chan': 'Thú bốn chân', 'bo_sat': 'Thú bốn chân', 'ech': 'Thú bốn chân', 'chim': 'Chim, cá, côn trùng', 'ca': 'Chim, cá, côn trùng', 'ran': 'Chim, cá, côn trùng', 'con_trung': 'Chim, cá, côn trùng', 'con_trung_bo': 'Chim, cá, côn trùng', 'nhen': 'Chim, cá, côn trùng', 'oc_sen': 'Chim, cá, côn trùng', 'chuon_chuon': 'Chim, cá, côn trùng', 'cua': 'Con vật biển', 'rua_bien': 'Con vật biển', 'sao_bien': 'Con vật biển',
            'robot': 'Robot, quái vật, khách vũ trụ', 'quai_vat': 'Robot, quái vật, khách vũ trụ', 'ngoai_hanh_tinh': 'Robot, quái vật, khách vũ trụ', 'do_vat': 'Đồ vật sống'}
def bang():
    """Gộp ba bảng tùy chọn thành một: {'loai': {loại: {ten, ta, ngan, truong, mau_san: [{ma, ten, tinh, gia_tri}]}}}. Trường ảnh và loại ghép tự do không có ô chỉnh nên bỏ."""
    import json, os, nguoi, con_vat, may_moc
    ra = {}
    for tep, m in (('nguoi', nguoi), ('con_vat', con_vat), ('may_moc', may_moc)):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'tuy_chon_{tep}.json'), encoding='utf-8') as f: b = json.load(f)['loai']
        for k, l in b.items():
            if k not in NGAN_APP: continue
            tr = [t for t in l['truong'] if t['kieu'] in ('so', 'chon', 'mau', 'bat', 'chu')]; co = {t['ma'] for t in tr}; ms = []
            for ma, ct in m.MAU.items():
                lk = ct.get('loai') or 'nguoi'
                if lk != k and not (lk == 'tu_do' and k == 'do_vat'): continue
                g = {**{a: v for a, v in ct.items() if a not in ('ma', 'ten', 'loai', 'gia_tri')}, **(ct.get('gia_tri') or {})}; ms.append(dict(ma=ct.get('ma') or ma, ten=ct['ten'], tinh=str(ct.get('tinh') or l['ten']), gia_tri={a: v for a, v in g.items() if a in co}, **({'chi_dung': True} if lk != k else {})))      # chi_dung: khối ghép riêng, chọn vào phim được mà không chỉnh trong xưởng
            ra[k] = dict(ten=l['ten'], ta=l.get('ta', ''), ngan=NGAN_APP[k], truong=tr, mau_san=ms)
    return dict(loai=ra)


if __name__ == '__main__':      # python kho_nv.py : ghi lại bảng cho app sau khi đổi mẫu hoặc trường
    import json, os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuy_chon_dv.json'), 'w', encoding='utf-8') as f: json.dump(bang(), f, ensure_ascii=False, separators=(',', ':'))
