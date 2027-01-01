"""Ánh sáng bù cho nhân vật khi vẽ bằng Blender (đường dự phòng), tương đương bu() của máy vẽ nhanh.

Mặt nhân vật quay lưng về phía nắng vẫn đọc được: một đèn không bóng rọi từ máy quay, chỉ chiếu nhóm NHAN_VAT.
Đèn chỉ có trong lúc vẽ rồi gỡ ngay, nên máy vẽ nhanh (lấy đèn SUN trong cảnh làm mặt trời) không bao giờ thấy nó."""
import os, contextlib, bpy

NHOM, TEN = 'NHAN_VAT', 'BuSang'
BU, GIAM = .34, .88      # sức đèn bù so với nắng; nắng trên nhân vật bớt lại chừng này để chỗ sáng không cháy


def _khoa_may(sc, d):
    """Đèn quay theo máy đang dùng, kể cả khi phim đổi máy giữa chừng (mốc trên dòng thời gian)."""
    moc = sorted((m.frame, m.camera) for m in sc.timeline_markers if m.camera) if any(m.camera for m in sc.timeline_markers) else []
    may = list(dict.fromkeys([c for _, c in moc])) or [sc.camera]
    for c in may:
        k = d.constraints.new('COPY_ROTATION'); k.target = c
        if len(may) == 1: break
        for i, (f, x) in enumerate(moc): k.influence = float(x == c); k.keyframe_insert('influence', frame=f if i else min(f, sc.frame_start))
    if d.animation_data and d.animation_data.action:
        for lop in d.animation_data.action.layers:
            for dai in lop.strips:
                for tui in dai.channelbags:
                    for fc in tui.fcurves:
                        for p in fc.keyframe_points: p.interpolation = 'CONSTANT'


@contextlib.contextmanager
def bat(chuoi=False):
    """with bat(): vẽ. chuoi: vẽ cả đoạn (đèn phải theo từng máy), không thì chỉ theo máy hiện tại."""
    sc = bpy.context.scene; nv = bpy.data.collections.get(NHOM); nang = None
    for o in sc.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render: nang = o
    if os.environ.get('PHIM_KHONG_BU') or not nv or not nv.all_objects or not nang or not sc.camera: yield; return
    gio, them, cu = nang.data, [], nang.light_linking.receiver_collection
    try:
        ngoai = bpy.data.collections.new('BuSang_Ngoai'); them.append(ngoai)
        ngoai.children.link(nv); ngoai.collection_children[0].light_linking.link_state = 'EXCLUDE'
        d = bpy.data.lights.new(TEN, 'SUN'); them.append(d); d.energy = gio.energy*BU; d.color = tuple(.5+.5*x for x in gio.color); d.use_shadow = False; d.specular_factor = 0.
        o = bpy.data.objects.new(TEN, d); them.append(o); sc.collection.objects.link(o); o.light_linking.receiver_collection = nv
        if chuoi: _khoa_may(sc, o)
        else: o.rotation_euler = sc.camera.matrix_world.to_euler()
        g = gio.copy(); them.append(g); g.energy *= GIAM; n = bpy.data.objects.new(TEN+'_Nang', g); them.append(n); sc.collection.objects.link(n); n.matrix_world = nang.matrix_world.copy(); n.light_linking.receiver_collection = nv
        nang.light_linking.receiver_collection = ngoai
        bpy.context.view_layer.update(); yield
    finally:
        nang.light_linking.receiver_collection = cu
        for x in reversed(them): bpy.data.batch_remove([x])
