"""Thử EEVEE một lần trong tiến trình riêng: máy không có card đồ họa phù hợp thì tiến trình này lỗi hoặc sập, app dùng CYCLES."""
import os, sys, bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
bpy.ops.mesh.primitive_monkey_add()
c = bpy.data.objects.new('C', bpy.data.cameras.new('C')); c.location = (0, 0, 6); s.collection.objects.link(c); s.camera = c
l = bpy.data.objects.new('L', bpy.data.lights.new('L', 'SUN')); l.data.energy = 5; s.collection.objects.link(l)
s.render.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 4
s.render.resolution_x = s.render.resolution_y = 64
s.render.image_settings.file_format = 'PNG'
s.render.filepath = os.path.abspath(sys.argv[1])
bpy.ops.render.render(write_still=True)
import numpy as np
from PIL import Image
x = np.asarray(Image.open(sys.argv[1]).convert('L'), float)
print('EEVEE_DUOC' if x.max() > 60 and x.std() > 8 else 'EEVEE_ANH_DEN', flush=True)
