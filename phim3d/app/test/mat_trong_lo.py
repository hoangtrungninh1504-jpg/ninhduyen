"""Đo thật: ở nhịp lỗ tròn, lỗ sao dừng lại để khoe mặt, hai mắt có nằm trọn trong lỗ không. In JSON ở dòng cuối.
    python mat_trong_lo.py [tên nhân vật...]
Vị trí mắt đọc từ cảnh đã dựng xong (có nhún, nghiêng), không dùng lại phép ước lượng của máy ngắm."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, phim, chuyen_canh as C
from bpy_extras.object_utils import world_to_camera_view as chieu
from mathutils import Vector

THU, NHO, LAM, LON = [dict(lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32), dict(lech=(2.2, -7.2, 2.5), nhin=(0, -1.2, 2.4), tieu_cu=40)], \
    [dict(lech=(2.6, -5, 1.3), nhin=(0, 0, .8), tieu_cu=32)], [dict(lech=(1.4, -5.8, 1.3), nhin=(0, -.8, 1.05), tieu_cu=35)], [dict(lech=(-1.8, -9, 1.9), nhin=(0, -2.5, 1.5), tieu_cu=35)]
BANG = dict(ho=THU, soi=THU, te=THU, sau=THU, dom_dom=NHO, gio=NHO, lam_lam=LAM, bac_buyt=LON, cuu_hoa=LON, ben_ut=LON)


def trong_lo(v, x, y):
    """Lề còn lại từ điểm tới mép lỗ (đơn vị bề cao hình), âm là nằm ngoài."""
    cx, cy, R = v[:3]; x -= (cx-.5)*C.TI_LE; y -= cy-.5; D = math.hypot(x, y)
    if v[5] > .5:
        t = 2*math.pi/5; g = math.atan2(x, y)+v[6]; g = abs((g/t+.5) % 1-.5)*t; nx, ny = 1-C.SAO_TRONG*math.cos(t/2), C.SAO_TRONG*math.sin(t/2); D *= (math.sin(g)*nx+math.cos(g)*ny)/ny
    return R-D


ra = []
for ten in sys.argv[1:] or BANG:
    for i, cu in enumerate(BANG[ten]):
        for kieu in ('tron', 'sao'):
            p = phim.Phim('phong', giay=2); n = p.them(ten, s=40, lan=-1.6, toc_do=10); n.noi(.2, 'Xin chào'); p.may_theo(n, **cu); p.chuyen(0, kieu); p.chuyen(2, kieu); p.hoan_tat()
            sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; mat = [o for o in n.mat.children_recursive if o.type == 'MESH' and ('_NHANCAU_' in o.name or o.name.split('.')[0].endswith(('_mat_T', '_mat_P')) and '_dom_mat_' not in o.name)]; assert len(mat) == 2, ten
            for ben, giu in (('mo', lambda f: 1-f/N), ('khep', lambda f: (f-48+N+1)/N)):
                N = round(C.KIEU[kieu][0]*24); le, r = [], []
                for f in range(48):
                    if len(p.ke[f]) < 3 or (f < 24) != (ben == 'mo') or not .1 <= giu(f) <= .74: continue
                    v = p.ke[f][2]['v']; sc.frame_set(f+1); dg = bpy.context.evaluated_depsgraph_get(); cam = p.cu[0]['o']; r.append(v[2])
                    for o in mat:
                        M = o.evaluated_get(dg).matrix_world
                        for c in list(o.data.vertices)[::37]: q = chieu(sc, cam, M @ c.co); le.append(trong_lo(v, (q.x-.5)*C.TI_LE, q.y-.5))
                ra.append([ten, i, kieu, ben, round(min(le), 4), round(min(r), 3)])
print(json.dumps(ra))
