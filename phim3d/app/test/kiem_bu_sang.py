"""Đèn bù của đường vẽ Blender: theo đúng máy quay, chỉ rọi nhân vật, làm mặt ngược nắng sáng lên, vẽ xong không để lại gì.

    python app/test/kiem_bu_sang.py"""
import sys, os, tempfile
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon'))
from phim import *
import bu_sang, xuat_nhanh
from PIL import Image
loi = []
def xem(ten, dung): print(('đạt  ' if dung else 'LỖI  ')+ten, flush=True); dung or loi.append(ten)

p = Phim('phong', giay=2); s0 = min(94., p.dai/2); p.dien_vien('anh_tuan', s=s0)
p.may_dung(p.ven_duong(s0+5, 2, 1.3), p.ven_duong(s0, 0, 1.), 45, den=1); p.may_dung(p.ven_duong(s0+3, -3, 1.3), p.ven_duong(s0, 0, 1.), 45, tu=1); p.hoan_tat()
sc = bpy.context.scene; dem = lambda: (sorted(o.name for o in sc.objects if o.type == 'LIGHT'), len(bpy.data.lights), len(bpy.data.collections), len(bpy.data.objects))
truoc = dem(); nang = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][-1]
with bu_sang.bat(True):
    d = bpy.data.objects[bu_sang.TEN]; lech = []; may = set()
    for f in (1, 12, 24, 26, 40, 48):
        sc.frame_set(f); g = bpy.context.evaluated_depsgraph_get(); m = sc.camera; may.add(m.name); huong = lambda o: o.evaluated_get(g).matrix_world.to_3x3() @ Vector((0, 0, -1)); lech.append(math.degrees(huong(d).angle(huong(m), 0)))
    xem(f'đèn theo đúng {len(may)} máy quay, lệch nhiều nhất {max(lech):.2f} độ', len(may) == 2 and max(lech) < .1)
    xem('đèn bù chỉ rọi nhân vật, không bóng', d.light_linking.receiver_collection.name == bu_sang.NHOM and not d.data.use_shadow)
xem('vẽ xong gỡ sạch', dem() == truoc and nang.light_linking.receiver_collection is None)
try:
    with bu_sang.bat(): raise KeyError
except KeyError: pass
xem('vẽ hỏng giữa chừng vẫn gỡ sạch', dem() == truoc)

# nắng từ sau lưng: so mặt người và nền có bù, không bù
t = math.atan2(*(p.ven_duong(s0, 0, 0)-p.ven_duong(s0+5, 2, 0))[:2]); nang.rotation_euler = (Vector((math.sin(t), math.cos(t), .5))).to_track_quat('Z', 'Y').to_euler()
with tempfile.TemporaryDirectory() as tam:
    A = []
    for i, k in enumerate(('1', '')):
        os.environ['PHIM_KHONG_BU'] = k; p.anh(os.path.join(tam, f'{i}.png'), .2, 320, 180, 8); A.append(np.asarray(Image.open(os.path.join(tam, f'{i}.png')).convert('L'), float))
    hieu = A[1]-A[0]; nguoi = hieu > 6; xem(f'người sáng thêm {hieu[nguoi].mean() if nguoi.any() else 0:.0f}/255 trên {nguoi.mean()*100:.0f}% ảnh', nguoi.mean() > .01 and hieu[nguoi].mean() > 12)
    xem(f'nền giữ nguyên (lệch giữa {abs(np.median(hieu)):.1f})', abs(np.median(hieu)) < 1.5)
print('XONG' if not loi else f'{len(loi)} LỖI'); sys.exit(bool(loi))
