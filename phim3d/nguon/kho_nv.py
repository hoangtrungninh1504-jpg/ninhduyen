"""Kho nhân vật có tay chân: gom mọi mẫu, dựng theo tên hoặc theo công thức."""
import re


def _kho():
    import goc_nguoi as nguoi, goc_thu as con_vat, goc_may as may_moc
    d = {}
    for m, f in ((nguoi, nguoi.dung_nguoi), (con_vat, con_vat.dung_mau), (may_moc, may_moc.dung_mau)):
        for k, ct in m.MAU.items(): d[k] = (f, ct)
    return d


def dung(ma):
    """-> (Than đã nặn, tên, mã gốc)."""
    d = _kho()
    if isinstance(ma, dict):
        g = ma.get('giong', 'na')
        if g not in d: raise ValueError(f"không có mẫu '{g}', chọn: {', '.join(d)}")
        f, ct = d[g]; ct = {**ct, **{k: ({**ct[k], **v} if isinstance(v, dict) and isinstance(ct.get(k), dict) else v) for k, v in ma.items() if k != 'giong'}}; return f(ct), ct['ten'], re.sub(r'\W', '_', str(ma.get('ma', g)))
    if ma not in d:
        import difflib; g = difflib.get_close_matches(str(ma), d, 3, .4); raise ValueError(f"không có nhân vật '{ma}', " + (f"gần giống: {', '.join(g)}" if g else f"chọn: {', '.join(d)}"))
    f, ct = d[ma]; return f(ct), ct['ten'], ma


def them(phim, ma, s, ngang, quay, co, ten):
    import dien_vien
    if not 0 <= s <= phim.dai: raise ValueError(f's={s:g} nằm ngoài đường, chọn từ 0 đến {phim.dai:.0f}')
    t, ten0, goc = dung(ma); co_ten = {n.xe.name for n in phim.nv}; m = goc; i = 2
    while m in co_ten: m = f'{goc}{i}'; i += 1
    n = dien_vien.DienVien(phim, t, ten or ten0, m, s, ngang, quay, co); phim.nv.append(n); return n
