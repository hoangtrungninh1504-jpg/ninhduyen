"""Hai con cùng mẫu khác màu trong một cảnh: cả hai cất được vào kho đệm, nạp lại giống hệt lúc dựng bằng mã. Chạy: kiem_kho_hai_con.py <tắt|kho>"""
import os, sys, json, hashlib
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(G, 'nguon'), os.path.join(G, 'app')]
import numpy as np
from phim import Phim
MAU = [('Rùa Biển Xanh', '#cc4444'), ('Cún Đốm', '#3366ff')]

def chat(m):
    n = m.node_tree.nodes if m and m.node_tree else []; return [m and m.name, [[round(float(v), 5) for v in i.default_value] for x in n for i in x.inputs if i.type == 'RGBA'], [hashlib.sha256(np.array(x.image.pixels[:], 'f4').tobytes()).hexdigest()[:12] for x in n if x.type == 'TEX_IMAGE' and x.image]]

def dau(nv):
    ra = []
    for o in sorted((o for o in [nv.xe, *nv.xe.children_recursive] if o.type == 'MESH'), key=lambda o: (len(o.data.vertices), o.name)):
        V = np.zeros(len(o.data.vertices)*3, 'f4'); o.data.vertices.foreach_get('co', V); mau = []
        for a in o.data.color_attributes: q = np.zeros(len(a.data)*4, 'f4'); a.data.foreach_get('color', q); mau.append(hashlib.sha256(q.tobytes()).hexdigest()[:12])
        ra.append([o.name, hashlib.sha256(V.tobytes()).hexdigest()[:12], mau, [chat(m) for m in o.data.materials]])
    return ra

p = Phim('phong', giay=2); ds = [p.dien_vien(x, s=60+i*2, ngang=j*2.) for i, (m, c) in enumerate(MAU) for j, x in enumerate((m, {'mau': m, 'gia_tri': {'mau_chinh': c}}))]
print('KQ', json.dumps([dau(x) for x in ds]))
