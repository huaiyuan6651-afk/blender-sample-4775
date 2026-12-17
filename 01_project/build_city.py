# -*- coding: utf-8 -*-
"""Blender 5.0 · 城市白昼到夜晚连续变化（样片 15s/24fps）
题材 pid 4775 / BA-152。程序化从零建模，可编辑 .blend，全部 bpy 代码生成。
用法: blender -b -t 4 --python build_city.py -- <mode>  (mode=build / render)
"""
import bpy, math, random, sys, os
from mathutils import Vector
from math import sin, cos, pi, radians

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODE = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'build'
DUR, FPS = 15, 24
TOTAL = DUR * FPS
rng = random.Random(152)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, TOTAL
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
scene.view_settings.view_transform = 'AgX'

def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def link(o, c):
    for old in list(o.users_collection):
        old.objects.unlink(o)
    c.objects.link(o)
    return o

def mat(name, color, rough=.6, metal=0, emission=None, estrength=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emission is not None:
        p.inputs['Emission Color'].default_value = (*emission, 1)
        p.inputs['Emission Strength'].default_value = estrength
    return m

# ---------- 材质 ----------
MATS = {
    'tower': mat('Tower_Concrete', (.19, .21, .25), .78),
    'tower2': mat('Tower_Glass', (.13, .17, .22), .28, .35),
    'tower3': mat('Tower_Warm', (.24, .22, .20), .7),
    'ground': mat('Ground_Asphalt', (.085, .09, .105), .92),
    'road': mat('Road', (.06, .065, .075), .88),
    'window': mat('Window_Emission', (.05, .06, .09), .3,
                  emission=(1.0, .74, .38), estrength=0.0),
    'street': mat('StreetLamp', (.1, .1, .11), .5,
                  emission=(1.0, .82, .5), estrength=0.0),
}

city = coll('City_Buildings')
lights = coll('Lights')
envc = coll('Environment')

# ---------- 地面 ----------
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -.05))
g = bpy.context.object
g.name = 'Ground'
g.scale = (180, 180, 1)
link(g, envc)
g.data.materials.append(MATS['ground'])

# ---------- 城市体块（两排街道 + 远近层次） ----------
building_data = []
for row in range(2):
    y0 = 26 if row == 0 else -40
    for i in range(22):
        x = -95 + i*9.3 + rng.uniform(-1.3, 1.3)
        y = y0 + rng.uniform(-6, 6)
        w = rng.uniform(6.5, 9.2)
        d = rng.uniform(6.5, 9.5)
        h = rng.uniform(16, 52) * (1.35 if row == 0 else .85)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h/2))
        b = bpy.context.object
        b.name = 'Tower_%02d_%02d' % (row, i)
        b.scale = (w, d, h)
        link(b, city)
        b.data.materials.append(rng.choice([MATS['tower'], MATS['tower2'], MATS['tower3']]))
        building_data.append((x, y, w, d, h))

# ---------- 窗户（发光面片，随夜幕降临亮起） ----------
win = coll('Windows')
for bi, (x, y, w, d, h) in enumerate(building_data):
    floors = int(h // 3.4)
    for f in range(2, floors):
        z = f*3.4 + 1.0
        if rng.random() < .32:
            continue
        for side in (0, 1):
            if rng.random() < .5:
                continue
            wx = x + (rng.uniform(-w*.32, w*.32))
            if side == 0:
                loc = (wx, y - d/2 - .03, z)
                bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(radians(90), 0, 0))
            else:
                loc = (wx, y + d/2 + .03, z)
                bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(radians(90), 0, 0))
            p = bpy.context.object
            p.name = 'Win_%03d' % bi
            p.scale = (rng.uniform(1.0, 1.8), rng.uniform(.7, 1.2), 1)
            link(p, win)
            p.data.materials.append(MATS['window'])

# ---------- 路灯 ----------
for i in range(14):
    x = -90 + i*14
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.12, depth=7, location=(x, 0, 3.5))
    pole = bpy.context.object
    pole.name = 'LampPole_%02d' % i
    link(pole, envc)
    pole.data.materials.append(MATS['tower'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=.55, location=(x, 0, 7.1))
    bulb = bpy.context.object
    bulb.name = 'LampBulb_%02d' % i
    link(bulb, lights)
    bulb.data.materials.append(MATS['street'])

# ---------- 太阳（方向光，轨迹随时间） ----------
sun_data = bpy.data.lights.new('Sun', type='SUN')
sun = bpy.data.objects.new('Sun', sun_data)
lights.objects.link(sun)
sun_data.energy = 2.0
sun_data.angle = radians(8)
sun.rotation_euler = (radians(28), 0, radians(-35))

# ---------- 天空/世界色过渡 ----------
world = bpy.data.worlds.new('SkyCycle')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (.55, .7, .92, 1)
bg.inputs['Strength'].default_value = 0.8

# ---------- 相机 ----------
cam_data = bpy.data.cameras.new('Cam_Main')
cam = bpy.data.objects.new('Cam_Main', cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -155, 52)
target = Vector((0, 0, 26))
direction = target - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 42
scene.camera = cam

# ---------- 关键帧：昼夜连续变化 ----------
KEY = {1: (0.62, 0.76, 0.95, 2.4, 0.0, 0.0, 32, -40),
       TOTAL//4: (0.95, 0.68, 0.46, 2.6, 0.7, 0.5, 14, -12),
       TOTAL//2: (0.34, 0.28, 0.40, 0.55, 2.6, 2.4, -4, 20),
       TOTAL*3//4: (0.09, 0.11, 0.18, 0.14, 4.2, 4.4, -12, 55),
       TOTAL: (0.055, 0.07, 0.13, 0.10, 4.8, 5.0, -16, 72)}
for f, (r, gcol, b, senergy, wenergy, stenergy, sunelev, sunaz) in KEY.items():
    bg.inputs['Color'].default_value = (r, gcol, b, 1)
    bg.inputs['Color'].keyframe_insert('default_value', frame=f)
    bg.inputs['Strength'].default_value = max(0.32, senergy*0.42)
    bg.inputs['Strength'].keyframe_insert('default_value', frame=f)
    sun_data.energy = senergy
    sun_data.keyframe_insert('energy', frame=f)
    sun.rotation_euler = (radians(sunelev), 0, radians(sunaz))
    sun.keyframe_insert('rotation_euler', frame=f)
    MATS['window'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = wenergy
    MATS['window'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    MATS['street'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = stenergy
    MATS['street'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# 相机缓推（保持全景构图）
cam.location = (0, -155, 52)
cam.keyframe_insert('location', frame=1)
cam.location = (8, -145, 55)
cam.keyframe_insert('location', frame=TOTAL)

# ---------- 保存工程 ----------
blend = os.path.join(ROOT, '01_project', 'city_day_to_night.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('SAVED', blend)

# ---------- 渲染 ----------
if MODE == 'render':
    scene.render.filepath = os.path.join(ROOT, '04_render', 'frame_')
    bpy.ops.render.render(animation=True)
    print('RENDER DONE', TOTAL, 'frames')
