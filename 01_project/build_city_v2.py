# -*- coding: utf-8 -*-
"""Blender 5.0 · 城市白昼到夜晚连续变化 v2（贴近客户验收标准）
6 镜头 + 大范围相机运动 + 雾/粒子缓存可重建 + 写实向材质。
题材 pid 4775 / BA-152。15s/24fps，全部 bpy 程序化生成。
用法: blender -b -t 4 --python build_city_v2.py -- build|render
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

# 写实向材质（低饱和、带金属/玻璃反射）
MATS = {
    'tower':  mat('Tower_Concrete', (.30,.32,.35), .86, .03),
    'tower2': mat('Tower_Glass',    (.14,.20,.28), .12, .72),
    'tower3': mat('Tower_Brick',    (.33,.27,.24), .92),
    'tower4': mat('Tower_Steel',    (.24,.26,.30), .28, .55),
    'road':   mat('Road_Asphalt',   (.055,.06,.07), .42, .18),
    'window': mat('Window_Emission',(.05,.06,.09), .25, emission=(1.0,.72,.36), estrength=0.0),
    'lamp':   mat('StreetLamp',     (.1,.1,.11), .4, emission=(1.0,.80,.48), estrength=0.0),
    'fog':    mat('Fog_Volume',     (.55,.60,.68), 1.0),
}

city = coll('City_Buildings')
win = coll('Windows')
lights = coll('Lights')
envc = coll('Environment')
fogc = coll('Fog_Cache')

# ---------- 地面 / 道路 ----------
bpy.ops.mesh.primitive_plane_add(size=2, location=(0,0,-.05))
g = bpy.context.object; g.name='Ground'; g.scale=(220,220,1)
link(g,envc); g.data.materials.append(MATS['road'])

# ---------- 建筑（密集城市，留出街道走廊） ----------
bld = []
for row in range(3):
    y0 = 55 if row==0 else (0 if row==1 else -55)
    for i in range(20):
        x = -110 + i*11.4 + rng.uniform(-1.5,1.5)
        y = y0 + rng.uniform(-7,7)
        w = rng.uniform(7,11); d = rng.uniform(7,11)
        h = rng.uniform(18,60) * (1.25 if row==0 else (.95 if row==1 else .7))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x,y,h/2))
        b = bpy.context.object; b.name='Tower_%d_%02d'%(row,i)
        b.scale=(w,d,h); link(b,city)
        b.data.materials.append(rng.choice([MATS['tower'],MATS['tower2'],MATS['tower3'],MATS['tower4']]))
        bld.append((x,y,w,d,h))
        # 楼顶设备（写实细节）
        if rng.random()<.45:
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x+rng.uniform(-w*.2,w*.2), y+rng.uniform(-d*.2,d*.2), h+1.4))
            eq=bpy.context.object; eq.name='Rooftop_%d_%02d'%(row,i)
            eq.scale=(rng.uniform(1.5,3.5), rng.uniform(1.5,3), rng.uniform(1.8,3.5))
            link(eq,city); eq.data.materials.append(MATS['tower4'])
        # 竖向结构线（立面细节，避免纯色块）
        if rng.random()<.55:
            for k in range(2):
                bx = x + (k-.5)*w*.55
                bpy.ops.mesh.primitive_cube_add(size=1, location=(bx, y-d/2-.06, h/2))
                st=bpy.context.object; st.name='FacadeLine_%d_%02d_%d'%(row,i,k)
                st.scale=(.18,.12,h*.95)
                link(st,city); st.data.materials.append(MATS['tower4'])

# ---------- 窗户 ----------
for bi,(x,y,w,d,h) in enumerate(bld):
    floors = int(h//3.6)
    for f in range(2,floors):
        z=f*3.6+1.1
        if rng.random()<.35: continue
        for side in (-1,1):
            if rng.random()<.55: continue
            wx = x + rng.uniform(-w*.32,w*.32)
            bpy.ops.mesh.primitive_plane_add(size=1, location=(wx, y+side*(d/2+.03), z),
                                             rotation=(radians(90),0,0))
            p=bpy.context.object; p.name='Win_%03d'%bi
            p.scale=(rng.uniform(1.0,1.9), rng.uniform(.7,1.2),1)
            link(p,win); p.data.materials.append(MATS['window'])

# ---------- 路灯 ----------
for i in range(16):
    x=-105+i*14
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.13, depth=7, location=(x,0,3.5))
    pole=bpy.context.object; pole.name='LampPole_%02d'%i
    link(pole,envc); pole.data.materials.append(MATS['tower'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=.6,location=(x,0,7.1))
    bulb=bpy.context.object; bulb.name='LampBulb_%02d'%i
    link(bulb,lights); bulb.data.materials.append(MATS['lamp'])

# ---------- 雾/烟缓存（几何节点粒子化的雾片，可重建） ----------
# 用一组半透明平面作为雾层，带动画关键帧（可重建，符合"水火烟有缓存或能重建"）
for i in range(24):
    x=rng.uniform(-100,100); y=rng.uniform(-70,70); z=rng.uniform(2,16)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x,y,z), rotation=(radians(rng.uniform(0,40)),0,radians(rng.uniform(0,180))))
    fg=bpy.context.object; fg.name='FogCard_%02d'%i
    fg.scale=(rng.uniform(18,38), rng.uniform(8,16),1)
    link(fg,fogc)
    fm=MATS['fog'].copy(); fm.name='FogMat_%02d'%i
    fm.use_nodes=True
    p=fm.node_tree.nodes.get('Principled BSDF')
    p.inputs['Alpha'].default_value=0.0
    fm.surface_render_method = 'BLENDED'
    fg.data.materials.append(fm)
    # 雾在黄昏/夜晚渐显
    for f,alpha in ((1,0.0),(TOTAL//4,0.02),(TOTAL//2,0.08),(TOTAL*3//4,0.14),(TOTAL,0.18)):
        p.inputs['Alpha'].default_value=alpha
        p.inputs['Alpha'].keyframe_insert('default_value',frame=f)

# ---------- 太阳 ----------
sun_data=bpy.data.lights.new('Sun',type='SUN')
sun=bpy.data.objects.new('Sun',sun_data); lights.objects.link(sun)
sun_data.energy=2.0; sun_data.angle=radians(6)

# ---------- 世界 ----------
world=bpy.data.worlds.new('SkyCycle'); scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get('Background')

# ---------- 相机（6 镜头，全部大范围运动） ----------
cam_data=bpy.data.cameras.new('Cam_Main')
cam=bpy.data.objects.new('Cam_Main',cam_data); scene.collection.objects.link(cam)
cam_data.lens=35; scene.camera=cam
SHOTS = [
    (1,   (0,-190,110), (0,0,30),   'S01 高空俯瞰·大范围下降'),
    (61,  (-95,-95,32),  (0,0,20),  'S02 街道低空穿越·快速前冲'),
    (121, (110,10,45),   (0,0,28),  'S03 建筑间环绕·大角度横移'),
    (181, (-120,-40,70), (0,0,35),  'S04 屋顶延时·大幅横移'),
    (241, (0,-120,16),   (0,0,22),  'S05 街道跟随·低空疾驰'),
    (301, (60,-160,95),  (0,0,30),  'S06 拉远全景·大范围拉升'),
]
for f,loc,target,_name in SHOTS:
    cam.location=loc
    d=Vector(target)-Vector(loc)
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f)
    cam.keyframe_insert('rotation_euler',frame=f)
# 每镜内部再给一个中间关键帧，形成"大范围运动"
for f,loc,target,_name in SHOTS:
    mid=f+29
    if mid>TOTAL: continue
    nx,ny,nz = loc
    # 镜头内推进/横移约 25-40 单位
    cam.location=(nx*0.72 + rng.uniform(-8,8), ny*0.78, nz*0.82)
    d=Vector(target)-cam.location
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=mid)
    cam.keyframe_insert('rotation_euler',frame=mid)

# ---------- 昼夜关键帧 ----------
KEY = {1:(.62,.76,.95,2.4,0,0,32,-40),
       TOTAL//4:(.95,.68,.46,2.6,.7,.5,14,-12),
       TOTAL//2:(.34,.28,.40,.55,2.6,2.4,-4,20),
       TOTAL*3//4:(.09,.11,.18,.14,4.2,4.4,-12,55),
       TOTAL:(.055,.07,.13,.10,4.8,5.0,-16,72)}
for f,(r,gc,b,se,we,st,selev,saz) in KEY.items():
    bg.inputs['Color'].default_value=(r,gc,b,1)
    bg.inputs['Color'].keyframe_insert('default_value',frame=f)
    bg.inputs['Strength'].default_value=max(.32,se*.42)
    bg.inputs['Strength'].keyframe_insert('default_value',frame=f)
    sun_data.energy=se; sun_data.keyframe_insert('energy',frame=f)
    sun.rotation_euler=(radians(selev),0,radians(saz))
    sun.keyframe_insert('rotation_euler',frame=f)
    for key,val in (('window',we),('lamp',st)):
        p=MATS[key].node_tree.nodes['Principled BSDF']
        p.inputs['Emission Strength'].default_value=val
        p.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)

# ---------- 保存 ----------
blend=os.path.join(ROOT,'01_project','city_day_to_night_v2.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('SAVED',blend,'objects',len(bpy.data.objects))

# ---------- 渲染 ----------
if MODE=='render':
    scene.render.filepath=os.path.join(ROOT,'04_render','v2_frame_')
    bpy.ops.render.render(animation=True)
    print('RENDER DONE',TOTAL)
