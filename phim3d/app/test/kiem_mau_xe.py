"""Đổi màu thân xe: đúng màu trên vỏ, phần khác giữ nguyên, không lây sang xe cùng loại dựng sau, giữ được khi xe thay vỏ cho người ngồi.
    python kiem_mau_xe.py <mã xe>...      -> dòng cuối là JSON {"loi": [...]}"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import mau_xe, xe_song
XANH = '#2f6fd6'; moi = mau_xe.doc(XANH); loi = []
def can(dung, ten):
    if not dung: loi.append(ten)
def bang(goc):
    """{tên vật liệu không có đuôi .001: các màu của nó}, chỉ tính vật liệu có mặt dùng tới."""
    ra = {}
    for o in mau_xe._luoi(goc):
        d = np.empty(len(o.data.polygons), 'i'); o.data.polygons.foreach_get('material_index', d)
        for i in np.unique(d):
            m = o.data.materials[i] if i < len(o.data.materials) else None
            if m: ra.setdefault(mau_xe._ten(m), set()).update(tuple(np.round(q.default_value[:3], 3)) for q in mau_xe._cac_o(m))
    return ra
M = tuple(np.round(moi, 3))
for ma in sys.argv[1:]:
    thu = ma in THU_TEN; p = Phim('phong', giay=2); a = p.them(ma, s=85, lan=-2, toc_do=0, mau=XANH)
    goc = p.them(ma, s=100, lan=-2, toc_do=0); A_, B_ = bang(a.xe), bang(goc.xe)
    can(set(A_) == set(B_), f'{ma}: mất hay thừa vật liệu {set(A_) ^ set(B_)}'); can(not any(M in v for v in B_.values()), f'{ma}: xe không tô mà cũng đổi màu')
    doi = {k for k in A_ if A_[k] != B_.get(k)}; can(all('_den' not in k and '_MAT' not in k and '_crom' not in k and '_rang' not in k for k in doi), f'{ma}: tô nhầm {doi}')
    if thu:
        o = next(o for o in mau_xe._luoi(a.xe) if 'chan_bun' in o.name); X = np.empty(len(o.data.vertices)*4, 'f'); o.data.color_attributes['Mau'].data.foreach_get('color', X); can((abs(X.reshape(-1, 4)[:, :3]-moi).max(1) < .02).mean() > .1, f'{ma}: chắn bùn chưa đổi màu')
        continue
    vo = f'{ma}_SON' if f'{ma}_SON' in A_ else next(k for k in A_ if k.endswith('_SON')); cu = tuple(np.round(a._son[1], 3))
    can(M in A_[vo] and cu not in A_[vo], f'{ma}: vỏ chưa đổi màu'); can(len(A_[vo]) >= len(B_[vo])-1, f'{ma}: sọc, nóc mất màu riêng')
    import len_xe, khoang_xe
    if len_xe._kieu(a) in khoang_xe._MO:
        len_xe.mo_khoang(a); C = bang(a.xe); k = [v for n, v in C.items() if n.endswith('_khoang_SON')]; can(k and all(M in v and cu not in v for v in k), f'{ma}: có người lên xe thì vỏ về màu cũ')
try: Phim('phong', giay=1).them('gio', s=90, mau='xanh'); loi.append('mã màu sai mà không báo')
except ValueError as e: can("'#2f6fd6'" in str(e), f'câu báo lạ: {e}')
print(json.dumps(dict(loi=loi), ensure_ascii=False))
