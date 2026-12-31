"""Phần dùng chung của hai bối cảnh: lớp xa nhạt dần theo màu chân trời, chữ sơn phẳng, đánh dấu vật cho máy vẽ.

Đánh dấu để máy vẽ nhanh cho chuyển động (đường Blender không đọc nên cảnh vẫn đúng, chỉ đứng yên):
    mesh['NTV_GIO'] = json {kieu, bien, z0, z1, vong, giay}
        kieu 'la' | 'co' | 'treo': lệch ngang = bien (m) * kẹp01((z - z0 - vong*x*x) / (z1 - z0)), x y z trong hệ của lưới
        kieu 'co_bay': cờ cắm ở x = z0, bay phần phật: lệch theo y của lưới = bien * kẹp01((x - z0) / (z1 - z0))
        kieu 'troi': cả vật trôi ngang bien m/giây; 'quay': quay quanh trục y của lưới, bien rad/giây; 'nhap_nho': lên xuống bien mét
    mesh['NTV_DONG'] = 'nguoi' | 'xe' | 'phao'
    world['NTV_XE_CHAY'] = json [{ten vật thể, v m/giây, diem [[x, y], ...]}], hết đường thì xe dừng nối đuôi     world['NTV_DEN_PHO'] = json, xem tu_tao_bc._ghi_den
"""
import bpy, json
import numpy as np

SUONG_NHE = dict(gan=60., xa=700., toi=.25)      # trời vẫn trong, chỉ nhà và rừng xa ngả màu trời


def giu_dau(moi, cu):
    """Đổi trời thì mang theo các dấu NTV_ của trời cũ."""
    for k in (cu.keys() if cu else ()):
        if k.startswith('NTV_'): moi[k] = cu[k]


def phu_suong(mau, gan, xa, toi):
    """Xa nhạt dần. Máy vẽ nhanh đọc world['NTV_SUONG']; Blender trộn trong từng vật liệu. Gọi lại thì thay mức cũ."""
    bpy.context.scene.world['NTV_SUONG'] = json.dumps(dict(mau=[round(float(x), 4) for x in mau], gan=round(gan, 1), xa=round(xa, 1), toi_da=round(toi, 3)))
    for m in bpy.data.materials:
        if not m.node_tree: continue
        n, l = m.node_tree.nodes, m.node_tree.links; k, ph = n.get('NTV_SUONG_XA'), n.get('NTV_SUONG_MAU')
        if not k:
            ra = next((q for q in n if q.bl_idname == 'ShaderNodeOutputMaterial'), None)
            if not ra or not ra.inputs[0].is_linked: continue
            cu = ra.inputs[0].links[0].from_socket; may, tia, k, nhan, ph, tr = (n.new(q) for q in ('ShaderNodeCameraData', 'ShaderNodeLightPath', 'ShaderNodeMapRange', 'ShaderNodeMath', 'ShaderNodeEmission', 'ShaderNodeMixShader'))
            k.name, ph.name = 'NTV_SUONG_XA', 'NTV_SUONG_MAU'; nhan.operation = 'MULTIPLY'; m.cycles.emission_sampling = 'NONE'
            for p, q in ((may.outputs['View Distance'], k.inputs[0]), (k.outputs[0], nhan.inputs[0]), (tia.outputs['Is Camera Ray'], nhan.inputs[1]), (nhan.outputs[0], tr.inputs[0]), (cu, tr.inputs[1]), (ph.outputs[0], tr.inputs[2]), (tr.outputs[0], ra.inputs[0])): l.new(p, q)
        for i, v in enumerate((gan, xa, 0, toi)): k.inputs[i + 1].default_value = v
        ph.inputs[0].default_value = (*mau, 1)


def gio(me, kieu, bien, z0=0., z1=1., vong=0., giay=2.6):
    """Đánh dấu một lưới lay theo gió."""
    if me: me['NTV_GIO'] = json.dumps(dict(kieu=kieu, bien=bien, z0=round(z0, 3), z1=round(z1, 3), vong=round(vong, 5), giay=giay))
    return me


def chu_phang(text, cao, rong):
    """Chữ phẳng canh giữa gốc: (điểm Nx2, tam giác Mx3). cao: chiều cao chữ in hoa, rong: bề ngang tối đa của cả dòng."""
    c = bpy.data.curves.new('chu', 'FONT'); c.body = text; c.size = 1; c.resolution_u = 2; c.offset = .03; c.space_character = 1.1; c.align_x = 'CENTER'
    o = bpy.data.objects.new('chu', c); me = bpy.data.meshes.new_from_object(o); me.calc_loop_triangles()
    q = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3)[:, :2].astype(float); t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)
    q[:, 0] *= rong / np.ptp(q[:, 0]); q[:, 1] = (q[:, 1] - .365) * cao / .73; a, b, d = (q[t[:, i]] for i in range(3)); u, v = b - a, d - a; s = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; return q, np.where(s[:, None] < 0, t[:, ::-1], t)
