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
        for k, ct in m.MAU.items(): d[k] = m, (k if m is con_vat else ct), (ct.get('ten') if isinstance(ct, dict) else None) or k
    return d


def _khoa(x): import unicodedata; return re.sub(r'\W+', '_', ''.join(c for c in unicodedata.normalize('NFD', str(x).lower().replace('đ', 'd')) if not unicodedata.combining(c))).strip('_')


def tim(ma):
    d = _ghep(); k = _khoa(ma)
    for a, (m, ct, ten) in d.items():
        if k in (_khoa(a), _khoa(ten)): return a, m, ct, ten


def dung(ma, col):
    """-> (thân đã nặn, tên, mã gốc)."""
    d = _kho()
    if isinstance(ma, dict) and ma.get('giong', 'na') in d and 'loai' not in ma:
        f, ct = d[ma.get('giong', 'na')]; ct = {**ct, **{k: ({**ct[k], **v} if isinstance(v, dict) and isinstance(ct.get(k), dict) else v) for k, v in ma.items() if k != 'giong'}}; return f(ct), ct['ten'], _khoa(ma.get('ma', ct['ten']))
    if isinstance(ma, str) and ma in d: f, ct = d[ma]; return f(ct), ct['ten'], ma
    g = tim(ma)
    if not g:
        import difflib; co = {_khoa(x): x for a, (_, _, t) in _ghep().items() for x in (a, t)}; co.update({k: k for k in d}); q = difflib.get_close_matches(_khoa(ma), co, 4, .45)
        raise ValueError(f"không có nhân vật '{ma}'" + (f", gần giống: {', '.join(co[x] for x in q)}" if q else ''))
    a, m, ct, ten = g; import nv_ghep
    return nv_ghep.Ghep(m.dung(ct, col), _khoa(a)), ten, _khoa(a)


def them(phim, ma, s, ngang, quay, co, ten):
    import dien_vien
    if not 0 <= s <= phim.dai: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {phim.dai:.0f}')
    t, ten0, goc = dung(ma, phim.cot); co_ten = {n.xe.name for n in phim.nv}; m = goc; i = 2
    while m in co_ten: m = f'{goc}{i}'; i += 1
    n = dien_vien.DienVien(phim, t, ten or ten0, m, s, ngang, quay, co); phim.nv.append(n); return n
