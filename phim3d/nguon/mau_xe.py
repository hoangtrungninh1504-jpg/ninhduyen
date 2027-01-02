"""Đổi màu thân xe theo lời kể: p.them('bac_buyt', s=40, mau='#2f6fd6').

Tô lại sau khi nạp xe từ kho đệm nên không phải dựng lại. Chỉ lớp sơn thân đổi (vỏ, nắp, mí mắt, vùng quanh miệng);
nóc, sọc, mâm, đèn, chữ giữ màu riêng để vẫn nhận ra là xe nào. Xe bánh lớn của thú thì đổi lớp sơn nổi nhất.
"""
import re
import numpy as np

GIU = ('mam', 'trang', 'chu_t')      # cùng màu với thân ở vài xe nhưng là mâm bánh, dấu thập, chữ


def doc(h):
    """'#rrggbb' -> màu tuyến tính."""
    if not (isinstance(h, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', h)): raise ValueError(f"mau={h!r}: viết mã màu kiểu '#2f6fd6'")
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return np.array([x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c])


def _ten(m): return m.name.split('.')[0]


def _luoi(goc): return [o for o in goc.children_recursive if o.type == 'MESH' and o.data]


def _cac_o(m):
    return [q for n in (m.node_tree.nodes if m.node_tree else ()) for q in n.inputs if q.type == 'RGBA' and not q.is_linked]


def _doi(ds, cach):
    """cach(tên vật liệu, màu) -> màu mới hoặc None. Vật liệu đổi màu thì tách bản riêng: kho đệm dùng chung vật liệu theo tên giữa các nơi trong phim."""
    moi = {}
    for o in ds:
        for k, m in enumerate(o.data.materials):
            if m is None: continue
            if m not in moi:
                moi[m] = m
                if any(cach(_ten(m), np.array(q.default_value[:3])) is not None for q in _cac_o(m)):
                    r = moi[m] = m.copy()
                    for q in _cac_o(r):
                        c = cach(_ten(m), np.array(q.default_value[:3]))
                        if c is not None: q.default_value = (*c, 1.)
                    c = cach(_ten(m), np.array(m.diffuse_color[:3]))
                    if c is not None: r.diffuse_color = (*c, 1.)
            if moi[m] is not m: o.data.materials[k] = moi[m]


def xe_noi(goc, h, cu=None):
    """Xe biết nói, có sẵn hay tự tạo. cu: màu thân lúc chưa đổi. Trả về màu đó để tô tiếp phần vỏ thay sau (len_xe.mo_khoang)."""
    moi, ds = doc(h), _luoi(goc)
    if cu is None:      # hốc miệng luôn sơn đúng màu thân
        cu = next(np.array(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]) for duoi in ('_hoc', '_SON') for o in ds for m in o.data.materials if m and _ten(m).endswith(duoi))      # xe quái thú không có hốc: lấy thẳng màu sơn
    for o in ds:      # xe quái thú: màu thân nằm ở đỉnh lưới, hình lửa giữ nguyên
        if 'Mau' in o.data.color_attributes and any(m and _ten(m).endswith('_q_Son') for m in o.data.materials):
            o.data = o.data.copy(); a = o.data.color_attributes['Mau'].data; c = np.empty(len(a)*4, 'f4'); a.foreach_get('color', c); c = c.reshape(-1, 4); w = np.clip(1-np.linalg.norm(c[:, :3]-cu, axis=1)/.22, 0, 1)[:, None]; c[:, :3] = c[:, :3]*(1-w)+np.asarray(moi)*w; a.foreach_set('color', c.ravel())
    sat = max(.35, float(cu.max()))
    def cach(ten, c):
        t = ten.rsplit('_', 1)[-1]
        if ten.endswith(tuple('_'+x for x in GIU)): return None
        if abs(c-cu).max() < .003: return moi
        if t in ('mi', 'ma', 'matrong') and cu.max() > 1e-3:      # mí mắt, quanh miệng, lòng trong: cùng màu thân mà sậm hơn
            k = float(c @ cu/(cu @ cu))
            if .4 < k < 1.1 and abs(c-k*cu).max() < .09*sat: return np.clip(moi*k, 0, 1)
        return None
    _doi(ds, cach); return cu


def xe_thu(goc, h):
    """Xe bánh lớn của thú: sơn hai màu, đổi màu nổi hơn; chắn bùn vằn sọc nằm ở màu đỉnh."""
    moi, ds = doc(h), _luoi(goc); son = {}
    for o in ds:
        for m in o.data.materials:
            for d in ('Son_', 'Son2_'):
                if m and _ten(m).startswith(d): son[d] = np.array(m.diffuse_color[:3])
    if not son: return
    d = max(son, key=lambda k: np.ptp(son[k])); cu, kia = son[d], son.get('Son2_' if d == 'Son_' else 'Son_')
    _doi(ds, lambda ten, c: moi if abs(c-cu).max() < .003 and ten.startswith(('Son', 'LoXo_', 'Mam_')) else None)
    if kia is None: return
    for o in ds:
        if not any(m and _ten(m) == 'Soc' for m in o.data.materials) or 'Mau' not in o.data.color_attributes: continue
        o.data = o.data.copy(); a = o.data.color_attributes['Mau'].data; X = np.empty(len(a)*4, 'f'); a.foreach_get('color', X); X = X.reshape(-1, 4)
        v = cu-kia; k = np.clip((X[:, :3]-kia) @ v/(v @ v), 0, 1)[:, None]; X[:, :3] = kia*(1-k)+moi*k; a.foreach_set('color', X.ravel())
