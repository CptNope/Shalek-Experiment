"""Bakes soft shade for the still scenery with Blender's Cycles.

Reads the meshes written by the exporter and writes src/shade.json: how much
open sky each corner, each repeated shape and each patch of ground can see.
First run shade-export.py to write those meshes.
Usage: blender --background --python src/shade.py -- <folder> <output.json>
(or run it with Python and the bpy package).
"""
import base64, json, sys
import bpy
import numpy as np

folder, output = sys.argv[-2:]
meta = json.load(open(folder + '/meta.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 96
scene.render.bake.target = 'VERTEX_COLORS'
world = scene.world = bpy.data.worlds.new('Sky')
world.light_settings.distance = 1.6
paint = bpy.data.materials.new('Paint')
paint.use_nodes = True


def swap(p):  # three.js is y-up, Blender is z-up
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


def build(name, p, tri):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(p))
    mesh.vertices.foreach_set('co', swap(p).astype(np.float32).ravel())
    mesh.loops.add(tri.size)
    mesh.loops.foreach_set('vertex_index', tri.ravel().astype(np.int32))
    mesh.polygons.add(len(tri))
    mesh.polygons.foreach_set('loop_start', np.arange(0, tri.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.materials.append(paint)
    mesh.shade_smooth()
    mesh.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    return ob


ALL_P, ALL_T, spans, base, slabs = [], [], [], 0, []
for m in meta:
    if m['moves'] or not m['solid']:
        continue
    read = lambda k, t: np.fromfile(f"{folder}/{m['i']}.{k}", t)
    p, tri = read('p', '<f4').reshape(-1, 3), read('i', '<u4').reshape(-1, 3)
    mats = read('m', '<f4').reshape(-1, 4, 4)  # column-major, so rows are columns
    keep = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
    tri = tri[keep]
    pos = np.einsum('vi,nij->nvj', np.c_[p, np.ones(len(p))], mats)[..., :3]
    n = len(mats)
    ALL_P.append(pos.reshape(-1, 3))
    ALL_T.append((tri[None] + (np.arange(n) * len(p))[:, None, None]).reshape(-1, 3) + base)
    spans.append((m, base, n, len(p)))
    slabs.append(np.full(n * len(tri), m['ground'] or m['wash'] == 1))
    base += n * len(p)
P, T = np.concatenate(ALL_P), np.concatenate(ALL_T)
print('corners', len(P), 'triangles', len(T))
things = build('things', P, T)
# Slabs that make up the ground itself must not shade it.
props = build('props', P, T[~np.concatenate(slabs)])

# A sheet laid just above the islands records shade on the ground, seen from above.
W, H = 768, 576
gx, gz = np.meshgrid((np.arange(W) + .5) / W * 38.4 - 19.2, (np.arange(H) + .5) / H * 28.8 - 14.4)
q = np.arange(W * H).reshape(H, W)
a, b, c, d = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
sheet = build('ground', np.stack([gx.ravel(), np.full(W * H, .5), gz.ravel()], 1), np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)]))


def bake(ob, others):
    for o in (things, props, sheet):
        o.hide_render = o is not ob and o not in others
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    ob.data.color_attributes.active_color_index = 0
    bpy.ops.object.bake(type='AO')
    out = np.empty(len(ob.data.vertices) * 4, np.float32)
    ob.data.color_attributes[0].data.foreach_get('color', out)
    return out[::4]


sky = bake(things, [])
ground = bake(sheet, [props]).reshape(H, W)
np.savez(folder + '/baked.npz', sky=sky, ground=ground)

# Shade is stored as one hex digit: 0 is open sky, f is fully enclosed.
# Whole shapes get one digit. Thin rods and boxes are skipped, because their
# only corners are hidden inside whatever they are attached to.
def digits(open_sky, full):
    v = np.clip(1 - open_sky / full, 0, 1)
    return ''.join('%x' % k for k in np.rint(v * 15).astype(int))


# Trees (crowns and their sunlit caps), tumour cells and fibroblasts, by paint and corner count.
def shaped(m):
    return m['wash'] in (6, 7) or m['wash'] == 2 and m['verts'] in (38, 90)


result = {}
for m, base, n, count in spans:
    a = sky[base:base + n * count].reshape(n, count)
    if n > 1 and shaped(m):
        seen = np.where(a > .01, a, np.nan)
        mean = np.nan_to_num(np.nanmean(np.where(np.isnan(seen).all(1)[:, None], 0, seen), 1))
        result[m['i']] = digits(mean, np.percentile(mean, 92))
    elif n == 1 and m['name'] == 'cone':
        result[m['i']] = digits(a[0], .8)
json.dump(result, open(output, 'w'), separators=(',', ':'))

from PIL import Image, ImageFilter
Image.fromarray((np.clip(ground, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)).save(output.replace('.json', '-ground.webp'), quality=70)
