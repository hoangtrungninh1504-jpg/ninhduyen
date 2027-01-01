"""Máy may_theo đứng gần mặt người không được giật: đo góc máy lắc giữa hai khung liền nhau so với đường trơn."""
import sys, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]/'nguon'))
from phim import Phim
import bpy
from mathutils import Vector

def lac(o, f0, f1):      # góc lắc lớn nhất (độ): độ cong của hướng nhìn, đường tiến máy trơn thì gần 0
    h = []
    for f in range(f0, f1):
        bpy.context.scene.frame_set(f); h.append((o.matrix_world.to_3x3()@Vector((0, 0, -1))).normalized())
    return max(math.degrees((a+c-b*2).length) for a, b, c in zip(h, h[1:], h[2:]))

p = Phim('rung', giay=2)
na = p.dien_vien('be_na', s=50, ngang=.5); x = p.them('dom_dom', s=90)
gan = p.may_theo(na, lech=(-.5, -1.9, 1.05), lech2=(-.35, -1.25, 1.0), nhin=(.1, 0, .98), tieu_cu=35, tu=0, den=1)
xe = p.may_theo(x, tu=1, den=1.5); tu_dat = p.may_theo(na, lech=(-.5, -1.9, 1.05), nhin=(.1, 0, .98), tu=1.5, rung=.012)
p.hoan_tat()
a, b, c = lac(gan, 1, 22), lac(xe, 25, 35), lac(tu_dat, 37, 46); print(f'gần mặt {a:.3f} độ, xe {b:.3f} độ, tự đặt {c:.3f} độ')
loi = [t for t, sai in ((f'cận mặt người còn giật {a:.3f} độ', a > .06), (f'máy theo xe mất rung tay máy {b:.3f} độ', b < .02), (f'người viết cảnh tự đặt rung thì phải giữ {c:.3f} độ', c < .2)) if sai]
for t in loi: print('HỎNG', t)
sys.exit(bool(loi))
