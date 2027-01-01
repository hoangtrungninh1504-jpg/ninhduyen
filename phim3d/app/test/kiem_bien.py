"""Kiểm biển của mau_dao_dua, mau_pho_bien: bãi cát, chỗ lội, mặt nước xuất đủ độ sâu, cảnh không biển không bị đụng tới.
    python kiem_bien.py <mã bối cảnh> <thư mục tạm>      -> dòng cuối là JSON {"loi": [...]}; để lại cảnh đã xuất ở <thư mục>/c"""
import json, os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(G, 'nguon'))
bc, tam = sys.argv[1], os.path.abspath(sys.argv[2]); os.environ.setdefault('NTV_KHO_DEM', os.path.join(tam, 'kho')); os.chdir(tam)
import numpy as np
from phim import *
import hieu_ung as H, may_quay, thu, xuat_nhanh
loi = []
def can(dung, ten):
    if not dung: loi.append(ten)
def xong(): print(json.dumps(dict(loi=loi), ensure_ascii=False)); sys.exit()


if bc == 'rung':      # bối cảnh không có biển
    p = Phim('rung', giay=1); a = p.dien_vien('be_na', s=200, ngang=-20); p.may_dung(p.ven_duong(203, -18, 1.3), a, 34); xuat_nhanh.xuat_canh(p, os.path.join(tam, 'c'), 320, 180); J = json.load(open('c/canh.json', encoding='utf8'))
    can('NTV_BIEN' not in bpy.context.scene.world, 'rừng thường mà có mức nước biển'); can(not any(v['loai'] == 'bien' for v in J['vat_lieu']), 'rừng thường mà có vật liệu biển');
    D = bpy.data.objects['DiaHinh']; P = a.vet[1]['P']; ok, q, _, _ = D.evaluated_get(bpy.context.evaluated_depsgraph_get()).ray_cast(D.matrix_world.inverted() @ Vector((P.x, P.y, P.z+5)), (0, 0, -1))      # cỏ ở đây thấp hơn mặt đường 1,6 m
    can(ok and abs(P.z-(D.matrix_world @ q).z) < .02, 'rừng thường mà diễn viên không đứng trên mặt cỏ'); xong()

pho = bc == 'mau_pho_bien'; S = range(175, 226, 10) if pho else range(185, 216, 10); KHO, NONG, SAU = ((285, 308), (316, 323), 326) if pho else ((18, 38), (48, 56), 60)      # như bảng ở mục 7 của DIEN_VIEN.md
p = Phim(bc, giay=4); w = bpy.context.scene.world; can('NTV_BIEN' in w, 'không ghi mức nước biển'); nuoc = w['NTV_BIEN']; c = may_quay.Can(p)
def sau(s, q): return nuoc-c.cao_dat(*p.ven_duong(s, -q, 3))
for s in S:
    for q in np.linspace(*KHO, 5): can(-1.7 < sau(s, q) < -.02, f'mét {s} ngang -{q:.0f}: cát khô sai độ cao {-sau(s, q):.2f}')
    for q in np.linspace(*NONG, 4): can(.02 < sau(s, q) < .8, f'mét {s} ngang -{q:.0f}: nước sâu {sau(s, q):.2f} m, không lội được')
    d = [sau(s, q) for q in np.arange(KHO[0], SAU)]; can(np.abs(np.diff(d)).max() < .2, f'mét {s}: bãi có bậc {np.abs(np.diff(d)).max():.2f} m')
can(c.cao_may(*p.ven_duong(200, -SAU, 3)) >= nuoc+.2, 'máy quay chìm được xuống nước')
bay = [o for o in bpy.data.objects if o.name.startswith('TT_Bai')]; can(len(bay) >= 15, f'thiếu đồ trên bãi: {len(bay)}')
for o in bay:
    z = c.cao_dat(o.location.x, o.location.y, o.location.z+3); can(abs(o.location.z-z) < .08 if 'Phao1' not in o.name else z < nuoc, f'{o.name} lơ lửng hoặc chìm: {o.location.z-z:.2f}')

# diễn viên: đứng trên đáy cát, từ cát chạy xuống nước, có vòng nước và giọt bắn; trên cát khô thì không
q0, q1 = KHO[1]-2, NONG[1]-2; a = p.dien_vien('be_na', s=200, ngang=-q0, quay=-90); b = p.dien_vien('ban_bin', s=212, ngang=-(KHO[0]+6), quay=90); a.di(.2, s=200, ngang=-q1, kieu='chay', den=3.4); p.may_dung(p.ven_duong(206, -(q0-3), -.5 if pho else .5), a, 30)
can(not thu.BO_LONG, 'chưa bật chế độ nhẹ mà BO_LONG đã đặt'); xuat_nhanh.che_do_nhe(); xuat_nhanh.xuat_canh(p, os.path.join(tam, 'c'), 480, 270); h = p.lam_hu()['hat']
cuoi = a.vet[-1]['P']; can(.1 < nuoc-cuoi.z < .8, f'chạy xuống nước mà chân cách mặt nước {nuoc-cuoi.z:.2f}'); can(b.vet[5]['P'].z > nuoc+.1, 'người trên cát khô bị chìm')
V = h[h[:, 21].astype(int) == H.VONG]; can(len(V) >= 3, f'lội nước mà chỉ có {len(V)} vòng nước'); can(all(np.hypot(V[:, 0]-b.vet[5]['P'].x, V[:, 1]-b.vet[5]['P'].y) > 3), 'vòng nước trên cát khô'); can((h[:, 21].astype(int) == H.HINH).sum() > 5, 'chạy xuống nước mà không bắn giọt')

# xuất: một lưới biển, độ sâu nằm ở kênh thứ tư của màu đỉnh, đủ cả chỗ cạn lẫn chỗ sâu, không đổ bóng
J = json.load(open('c/canh.json', encoding='utf8')); i = [k for k, v in enumerate(J['vat_lieu']) if v['loai'] == 'bien']; can(len(i) == 1, f'số vật liệu biển {len(i)}')
L = [k for k, l in enumerate(J['luoi']) if any(n['vat_lieu'] in i for n in l['nhom'])]; can(len(L) >= 1, 'không có lưới biển'); can(all(v.get('bong') is False for v in J['vat'] if v['luoi'] in L), 'mặt biển đổ bóng')
me = bpy.data.objects['TT_Bien'].data; can(len(me.vertices) < 60000, f'lưới biển quá nặng {len(me.vertices)}'); print('đỉnh', len(me.vertices)); u = np.empty(len(me.vertices), 'f'); me.attributes['Sau'].data.foreach_get('value', u); can(u.min() < -.5 and u.max() > 2 and ((u > 0) & (u < .5)).sum() > 200, f'độ sâu thiếu quãng {u.min()} {u.max()}')
# đường Blender: bọt chạy theo khung hình
t = bpy.data.materials['TT_bien'].node_tree; can(t.animation_data and len(t.animation_data.drivers) == 1, 'bọt ở đường Blender đứng yên')
xong()
