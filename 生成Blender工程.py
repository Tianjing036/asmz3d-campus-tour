"""在 Blender 4.x / 5.x 的脚本工作区打开本文件并运行。将 GLB 转为独立工程。"""
import bpy
from pathlib import Path
from mathutils import Vector
from math import atan
import json,struct
from array import array

root=Path(__file__).resolve().parent
source=root/'安顺市民族中学.glb'
dest=root/'安顺市民族中学.blend'
i=2
while dest.exists():
    dest=root/f'安顺市民族中学-{i}.blend'
    i+=1

data=source.read_bytes()
assert data[:4]==b'glTF' and struct.unpack_from('<I',data,8)[0]==len(data)
offset=20+struct.unpack_from('<I',data,12)[0]
doc=json.loads(data[20:offset])
def accessor(index):
    a=doc['accessors'][index]
    v=doc['bufferViews'][a['bufferView']]
    p=offset+8+v.get('byteOffset',0)
    result=array({5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']])
    result.frombytes(data[p:p+v['byteLength']])
    return result

scene=bpy.data.scenes.new('安顺市民族中学')
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.render.resolution_x=2100
scene.render.resolution_y=1511
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('蓝灰天空')
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get('Background')
if sky:
    sky.inputs[0].default_value=(.8,.9,1,1)
    sky.inputs[1].default_value=.73
def folder(name):
    entry=bpy.data.collections.new(name)
    scene.collection.children.link(entry)
    return entry
folders=[folder(n) for n in ['01 场地与校门','02 教学区','03 生活区','04 运动区','05 山体与绿化','06 摄影机与日光']]
mat=bpy.data.materials.new('色彩 · 校园')
mat.use_nodes=True
tree=mat.node_tree
shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
color=tree.nodes.new('ShaderNodeVertexColor')
color.layer_name='校园色彩'
color.location=(-510,170)
tree.links.new(color.outputs['Color'],shader.inputs['Base Color'])
shader.inputs['Roughness'].default_value=.88
for i,node in enumerate(doc['nodes']):
    q=doc['meshes'][node['mesh']]['primitives'][0]
    p=accessor(q['attributes']['POSITION'])
    rgba=accessor(q['attributes']['COLOR_0'])
    idx=accessor(q['indices'])
    me=bpy.data.meshes.new(node['name'])
    vertices=[(x,-z,y) for x,y,z in zip(p[0::3],p[1::3],p[2::3])]
    faces=list(zip(idx[0::3],idx[1::3],idx[2::3]))
    me.from_pydata(vertices,[],faces)
    me.update()
    attr=me.color_attributes.new(name='校园色彩',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',array('f',(k/255 for k in rgba)))
    me.materials.append(mat)
    ob=bpy.data.objects.new(node['name'],me)
    x,y,z=node['translation']
    ob.location=(x,-z,y)
    folders[0 if i<5 else 1 if i<12 else 2 if i<17 else 3 if i<22 else 4].objects.link(ob)
def aim(obj,position,target):
    obj.location=position
    obj.rotation_euler=(Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.lights.new('下午日光','SUN')
sun.energy=2.1
sun.angle=.07
sun.color=(1,.91,.80)
light=bpy.data.objects.new('下午日光',sun)
folders[5].objects.link(light)
aim(light,(-202,-242,370),(0,0,0))
views=[[[-9,-4,9],[287,-586,562],508,1.39],[[9,-154,3.5],[9,-195,5.3],39,1.85],[[8,-84,8],[9,-139,6.5],66,1.83],[[-76,-39,9],[-7,-63,13.2],108,1.78],[[-16,-12,3],[-16,-12.01,3000],505,1.13],[[-27,-3,8],[-452,-353,355],541,1.56],[[-16,-108,8],[8,-109,14],46,1.69],[[-3,-68,5],[-107,-253,167],260,1.62],[[39,111,12],[-6,-1,75],181,1.65]]
for i,(target,eye,width,aspect) in enumerate(views):
    name=['全景','南航路校门','逸夫楼','学堂','俯视','侧面','尚美楼','教学区','生活区'][i]
    cam=bpy.data.cameras.new(name)
    cam.clip_start=.10
    cam.clip_end=5500
    cam.sensor_fit='HORIZONTAL'
    cam.lens=cam.sensor_width*(Vector(eye)-Vector(target)).length/width
    if i==4:
        cam.type='ORTHO'
        cam.ortho_scale=630
    ob=bpy.data.objects.new(name,cam)
    folders[5].objects.link(ob)
    aim(ob,eye,target)
    if i==0:scene.camera=ob
scene['说明']='校园外观示意，局部米制坐标。楼高、场地高差及部分楼名定位为估算。'
# 只序列化这次创建的场景与它引用的资源，保留现有文件。
bpy.data.libraries.write(str(dest),{scene},fake_user=True,compress=True)
if bpy.context.window:
    bpy.context.window.scene=scene
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.clip_end=6000
            a.spaces.active.shading.color_type='VERTEX'
            a.spaces.active.region_3d.view_distance=475
            a.spaces.active.region_3d.view_location=(0,0,8)
            a.spaces.active.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
print('校园工程已写入',dest)

