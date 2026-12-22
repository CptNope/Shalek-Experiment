"""Construct the reusable Shalek island forms. Run in Blender 4.2 background mode."""
from math import sin,cos,pi,sqrt,atan2,exp
import bpy, bmesh, json, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
here=os.path.dirname(os.path.abspath(__file__))
assets={}
def store(obj,name,rgb,limit):
    obj.name=name
    bpy.context.view_layer.objects.active=obj
    src=obj.data
    for f in src.polygons: f.use_smooth=True
    mat=bpy.data.materials.new(name+" • underpaint")
    mat.diffuse_color=(*[i**2.2 for i in rgb],1)
    obj.data.materials.append(mat)
    # Save non-destructive smooth sculpts while exporting lightweight indexed meshes.
    if limit:
        mod=obj.modifiers.new("Web density","DECIMATE")
        mod.ratio=min(1,limit/len(src.polygons))
        mod.use_collapse_triangulate=True
    dep=bpy.context.evaluated_depsgraph_get()
    evaluated=obj.evaluated_get(dep)
    mesh=evaluated.to_mesh()
    mesh.calc_loop_triangles()
    pos=[]
    for v in mesh.vertices:
        x,y,z=v.co
        pos.extend(round(v,4) for v in [x,z,-y])
    faces=[i for f in mesh.loop_triangles for i in f.vertices]
    assets[name]={"v":pos,"i":faces}
    print(name,len(faces)//3)
    evaluated.to_mesh_clear()
    obj.location=(((len(assets)-1)%3-1)*2.9,((len(assets)-1)//3-1)*2.95,0)
    if limit: mod.show_viewport=False;mod.show_render=False
def sphere(name,fn,color,n,sub=4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1)
    obj=bpy.context.object
    for vert in obj.data.vertices:
        x,y,z=vert.co
        vert.co=fn(x,y,z)
    obj.data.update()
    store(obj,name,color,n)
def crown(x,y,z):
    a=atan2(y,x)
    r=1+.129*cos(5*a+z*2)*(1-z*z)+.103*sin(7*x+2*y)*sin(6*y+3*z)+.062*cos(12*z+5*x)*sin(7*y)
    return (x*r+.065*z,y*r,z*r+.087*sin(5*x)*sin(6*y))
def bank(x,y,z):
    w=1+.062*cos(6*x+7*y)+.075*sin(8*y-3*z)
    return (x*w,y*w,z*w*(1.25-.5*abs(z)))
def basalt(x,y,z):
    r=1+.102*sin(x*5+y*4)+.106*cos(y*6-z*4)
    return (r*x-.15*z,r*y,z*(1.32-.52*z*z)+.075*sin(4*x))
def cell(x,y,z):
    r=1+.088*sin(6*y+4*x)*cos(3*z)+.054*sin(8*z+5*x+4*y)
    return x*r,y*r,z*r
def red(x,y,z):
    a=x*x+y*y
    return x,y,z*(.31+1.79*a-.72*a*a)
def pine(x,y,z):
    a=atan2(y,x)
    r=(.79-.83*z+.19*z*z)*(1+.14*sin(9*a+z))
    return x*r,y*r,z+.22*z*z+.102*cos(9*a+z)*(1-z*z)
def plate(x,y,z):
    return x*(1+.065*sin(6*y)),y*.95,z*(.9-.32*y*y)+.17*x*x
def spindle(x,y,z):
    return x*(1+.07*sin(y*6)),y*(1-.45*x*x),z*(1-.56*x*x)+.192*sin(x*4)
def wingScale(x,y,z):
    return x*(.82+y*.36),y,z*.24-.21*y*y
sphere('Canopy',crown,(.41,.59,.19),208)
sphere('Snow',bank,(1,.95,.82),180)
sphere('Basalt',basalt,(.27,.37,.43),82)
sphere('Cell',cell,(.21,.31,.72),178)
sphere('Corpuscle',red,(.86,.24,.09),272)
sphere('Fir',pine,(.12,.43,.25),156)
sphere('Dune',plate,(.89,.73,.59),72)
sphere('Spindle',spindle,(.88,.47,.56),208)
sphere('Scute',wingScale,(.89,.5,.22),56)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.region_3d.view_distance=14.
bpy.ops.object.select_all(action='DESELECT')
with open(os.path.join(here,'sculpts.json'),'w') as f:
    json.dump(assets,f,separators=(',',':'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here,'Island-forms.blend'),compress=True)
