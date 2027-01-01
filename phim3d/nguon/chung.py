"""Thư viện chung: cảnh, vật liệu, mesh, render. Mét, Z hướng lên, xe hướng về -Y."""
import bpy, contextlib, math, os, warnings
import numpy as np
from mathutils import Vector
warnings.filterwarnings("ignore", category=DeprecationWarning)

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def canh_moi():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 24
    s.unit_settings.system = 'METRIC'
    return s


def bo_suu_tap(ten, cha=None):
    c = bpy.data.collections.new(ten)
    (cha or bpy.context.scene.collection).children.link(c)
    return c


@contextlib.contextmanager
def canh_rieng(cot):
    """Dựng, đo nhân vật trong một cảnh tạm chỉ có bộ sưu tập cot. Mỗi lần có vật mới, vào ra chế độ sửa xương, Blender xếp lại quan hệ của mọi vật
    trong cảnh: phố có 6000 vật thì mỗi lần mất 0,3 giây, mỗi người năm lần. Vật thể vẫn là vật thể đó, cảnh chính tự cập nhật ở lần dùng sau."""
    sc = bpy.context.scene; tam = bpy.data.scenes.new('NTV_TAM')
    try:
        tam.frame_set(sc.frame_current); tam.collection.children.link(cot)
        with bpy.context.temp_override(scene=tam, view_layer=tam.view_layers[0]): yield
    finally: bpy.data.scenes.remove(tam)


def cap_nhat(cot):
    """Như view_layer.update() nhưng chỉ tính chỗ đứng của các vật trong bộ sưu tập cot."""
    with canh_rieng(cot): bpy.context.view_layer.update()


def vat_the(ten, data, col, cha=None, vi_tri=(0, 0, 0), xoay=(0, 0, 0), ti_le=(1, 1, 1)):
    o = bpy.data.objects.new(ten, data)
    col.objects.link(o)
    o.parent = cha
    o.location, o.rotation_euler, o.scale = vi_tri, xoay, ti_le
    return o


def mesh(ten, dinh, mat, vat_lieu=(), chi_so=None, mau=None, muot=True):
    """dinh: Nx3, mat: danh sách mặt. mau: Nx4 -> color attribute 'Mau'."""
    m = bpy.data.meshes.new(ten)
    m.from_pydata(np.asarray(dinh, float).tolist(), [], [list(map(int, f)) for f in mat])
    for v in vat_lieu:
        m.materials.append(v)
    if chi_so is not None:
        m.polygons.foreach_set('material_index', np.asarray(chi_so, 'i'))
    m.polygons.foreach_set('use_smooth', np.full(len(m.polygons), muot))
    if mau is not None:
        a = m.color_attributes.new('Mau', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.asarray(mau, 'f').ravel())
    m.update()
    return m


def vat_lieu(ten, mau=(.8, .8, .8), nham=.5, kim_loai=0., phat_sang=0., mau_sang=None,
             thuoc_tinh=None, lem=0., go=0., ti_le_go=8., phu_bong=0.):
    """Principled có sẵn: lem = biến thiên màu/độ nhám kiểu bụi, go = bump, thuoc_tinh = tên color attribute."""
    lem, go = lem*.12, 0.     # phong cách game: màu sạch, không bump, gần như không vết bẩn
    if ten in bpy.data.materials:
        return bpy.data.materials[ten]
    m = bpy.data.materials.new(ten)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    c = (*mau[:3], 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = nham
    b.inputs['Metallic'].default_value = kim_loai
    b.inputs['Coat Weight'].default_value = phu_bong
    if phat_sang:
        b.inputs['Emission Color'].default_value = (*(mau_sang or mau)[:3], 1)
        b.inputs['Emission Strength'].default_value = phat_sang
    m.diffuse_color = c
    ra = None
    if thuoc_tinh:
        a = n.new('ShaderNodeAttribute'); a.attribute_name = thuoc_tinh
        ra = a.outputs['Color']
        l.new(ra, b.inputs['Base Color'])
    if lem or go:
        tc = n.new('ShaderNodeTexCoord')
        nz = n.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = ti_le_go
        nz.inputs['Detail'].default_value = 6
        l.new(tc.outputs['Object'], nz.inputs['Vector'])
        if lem:
            mr = n.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .35, .7
            mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - lem, 1
            l.new(nz.outputs[0], mr.inputs['Value'])
            hs = n.new('ShaderNodeHueSaturation')
            hs.inputs['Color'].default_value = c
            if ra: l.new(ra, hs.inputs['Color'])
            l.new(mr.outputs[0], hs.inputs['Value'])
            l.new(hs.outputs[0], b.inputs['Base Color'])
        if go:
            bp = n.new('ShaderNodeBump')
            bp.inputs['Strength'].default_value = go
            bp.inputs['Distance'].default_value = .03
            l.new(nz.outputs[0], bp.inputs['Height'])
            l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def nhin_vao(o, dich):
    o.rotation_euler = (Vector(dich) - o.matrix_basis.translation).to_track_quat('-Z', 'Y').to_euler()


def may_quay(vi_tri, dich, tieu_cu=35, ten='MayQuay'):
    s = bpy.context.scene
    d = bpy.data.cameras.new(ten); d.lens = tieu_cu; d.clip_end = 3000
    o = vat_the(ten, d, s.collection, vi_tri=vi_tri)
    nhin_vao(o, dich)
    s.camera = o
    return o


def mat_troi(cao=35, huong=40, manh=4., mau=(1, .93, .82), goc_mem=1., col=None):
    """cao/huong: độ. huong = 0 nghĩa là nắng chiếu từ phía -Y."""
    d = bpy.data.lights.new('MatTroi', 'SUN')
    d.energy, d.color, d.angle = manh, mau, math.radians(goc_mem)
    o = vat_the('MatTroi', d, col or bpy.context.scene.collection)
    e, a = math.radians(cao), math.radians(huong)
    v = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return o


def render(tep, rong=960, cao=540, mau=24, tu=None, den=None):
    """Ảnh tĩnh nếu tu=None; chuỗi PNG nếu có tu/den (tep là tiền tố)."""
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE' if os.environ.get('PHIM_MAY_VE') == 'EEVEE' else 'CYCLES'
    s.eevee.taa_render_samples = mau
    s.cycles.device = 'CPU'
    s.cycles.samples = mau
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.sample_clamp_indirect = 4
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = rong, cao, 100
    s.view_settings.view_transform = 'Standard'      # màu tươi kiểu game, không ngả phim
    s.render.image_settings.file_format = 'PNG'
    s.render.filepath = os.path.abspath(tep)
    if tu is None:
        bpy.ops.render.render(write_still=True)
    else:
        s.frame_start, s.frame_end = tu, den
        bpy.ops.render.render(animation=True)


def luu(tep):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(tep), compress=True)
