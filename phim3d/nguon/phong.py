"""Phòng chụp: nền xanh dịu chuyển màu, nắng trước, đèn viền sau; dùng để xem thử và chụp ảnh nhân vật."""
import bpy, math, bc_chung
from chung import *

DAI = 600
CHO_CHUP = 100      # nhân vật đứng ở s = 100 thì có đèn viền
CHAN, DINH = (.397, .539, .965), (.738, .815, 1.)      # #a9c2fb ở chân trời, #dfe9ff lên cao


def duong(s): return Vector((0., -float(s), 0.)), 0.


def _troi():
    """Nền chuyển màu cho máy quay; ánh sáng môi trường trắng đều nên màu nhân vật không bị ám."""
    w = bpy.data.worlds.new('Phong'); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear()
    tc, tach, doi, dai = (n.new('ShaderNode'+k) for k in ('TexCoord', 'SeparateXYZ', 'MapRange', 'ValToRGB')); nen, moi, tia, tron, ra = (n.new('ShaderNode'+k) for k in ('Background', 'Background', 'LightPath', 'MixShader', 'OutputWorld'))
    doi.inputs[1].default_value, doi.inputs[2].default_value = 0., .34; e = dai.color_ramp.elements; e[0].color, e[1].color = (*CHAN, 1), (*DINH, 1)
    l.new(tc.outputs['Generated'], tach.inputs[0]); l.new(tach.outputs[2], doi.inputs[0]); l.new(doi.outputs[0], dai.inputs[0]); l.new(dai.outputs[0], nen.inputs[0])
    moi.inputs[0].default_value = (.90, .95, 1., 1); moi.inputs[1].default_value = .72
    l.new(tia.outputs['Is Camera Ray'], tron.inputs[0]); l.new(moi.outputs[0], tron.inputs[1]); l.new(nen.outputs[0], tron.inputs[2]); l.new(tron.outputs[0], ra.inputs[0])


def dung(col):
    # sàn được tô để khi có nắng thì ra đúng màu chân trời: không thấy đường ranh
    sang = [3.2*math.sin(math.radians(46))/math.pi*a+.72*b for a, b in zip((1, .95, .88), (.90, .95, 1.))]
    vat_the('San', mesh('San', [(-400, -900, 0), (400, -900, 0), (400, 300, 0), (-400, 300, 0)], [(0, 1, 2, 3)], [vat_lieu('San', tuple(c/k for c, k in zip(CHAN, sang)), .95)]), col)
    _troi(); bc_chung.phu_suong(CHAN, 22, 95, 1.)      # sàn hoà hẳn vào màu chân trời, không còn đường ranh
    mat_troi(46, 34, 3.2, mau=(1, .95, .88), goc_mem=2.5, col=col)
    for x, y, w in ((-6., 7., 1500), (7., 6., 1100)):      # đèn viền: rọi từ phía sau, tách nhân vật khỏi nền
        d = bpy.data.lights.new('Vien', 'SPOT'); d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = w, (.80, .90, 1.), .8, .6, .5
        o = vat_the('Vien', d, col, vi_tri=(x, y-CHO_CHUP, 6.5)); nhin_vao(o, (0, -CHO_CHUP, 1.8))
    return {'duong': duong, 'dai': DAI}
