"""Build a 3-D relief version of the 22 x 28 in sequoia poster in Blender (Cycles, CPU or GPU).

  blender -b -P build_scene.py -- --poster poster.jpg --height heightmap_16bit_2416x4523.png \
          --render out.png --width 3300 --samples 128 --save scene.blend

All arguments are optional except --poster and --height.  1 Blender unit = 1 inch of paper.
The poster is the colour texture on the flat sheet AND on the raised map area; only the map
rectangle is displaced by the heightmap, so margins, title and legend stay flat.
"""
import bpy, bmesh, sys, math, argparse, numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--poster', required=True); ap.add_argument('--height', required=True)
ap.add_argument('--zmin', type=float, default=100.82749938964844); ap.add_argument('--zmax', type=float, default=4272.50537109375)
ap.add_argument('--exag', type=float, default=2.5, help='vertical exaggeration (1 = true scale)')
ap.add_argument('--stride', type=int, default=2, help='heightmap subsampling (1 = full 30 m mesh, ~22 M triangles)')
ap.add_argument('--render', default=''); ap.add_argument('--save', default='')
ap.add_argument('--width', type=int, default=1100); ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--sun-az', type=float, default=315.0, help='light azimuth, degrees clockwise from north (315 = upper left)')
ap.add_argument('--sun-alt', type=float, default=44.0); ap.add_argument('--sun', type=float, default=3.2)
ap.add_argument('--gpu', action='store_true')
a = ap.parse_args(argv)

# ---- geometry of the poster (inches); map rectangle taken from scripts/04_map.py (22 x 28 profile)
PW, PH = 22.0, 28.0
W_M, H_M = 72500.0, 135700.0
MH = 22.7; MW = MH * W_M / H_M; MX = 0.95; MTOP = PH - 3.75; MY = MTOP - MH
INCH_M = W_M / MW                                   # metres of ground per inch of paper
SHEET_T = 0.06

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
# ---- images
poster = bpy.data.images.load(a.poster); poster.colorspace_settings.name = 'sRGB'
hm = bpy.data.images.load(a.height); hm.colorspace_settings.name = 'Non-Color'
Wd, Hd = hm.size
buf = np.empty(Wd * Hd * 4, np.float32); hm.pixels.foreach_get(buf)
h = buf.reshape(Hd, Wd, 4)[:, :, 0][::-1]            # blender rows run bottom->top; flip so row 0 = north
z_m = a.zmin + h * (a.zmax - a.zmin)
s = a.stride
z_m = z_m[::s, ::s]; ny, nx = z_m.shape
# light smoothing removes SRTM speckle
k = np.array([1, 2, 1], np.float32) / 4
z_m = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, 'edge'), k, 'valid'), 0, z_m)
z_m = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, 'edge'), k, 'valid'), 1, z_m)
zin = z_m / INCH_M * a.exag                           # paper inches

# ---- terrain mesh (grid + skirt)
xs = MX + np.linspace(0, MW, nx); ys = MTOP - np.linspace(0, MH, ny)
X, Y = np.meshgrid(xs, ys)
top = np.stack([X - PW / 2, Y - PH / 2, zin], -1).reshape(-1, 3)
uv_top = np.stack([X / PW, Y / PH], -1).reshape(-1, 2)
idx = np.arange(nx * ny).reshape(ny, nx)
quads = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
ring = np.concatenate([idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]])     # clockwise edge loop
nr = len(ring); base = nx * ny
bot = top[ring].copy(); bot[:, 2] = -SHEET_T
verts = np.concatenate([top, bot]); uvs = np.concatenate([uv_top, uv_top[ring]])
sk = np.stack([ring, np.roll(ring, -1), base + np.roll(np.arange(nr), -1), base + np.arange(nr)], -1)
faces = np.concatenate([quads, sk]); nq = len(quads)
me = bpy.data.meshes.new('terrain')
me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
me.loops.add(len(faces) * 4); me.loops.foreach_set('vertex_index', faces.ravel())
me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(len(faces)) * 4); me.polygons.foreach_set('loop_total', np.full(len(faces), 4))
me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
mi = np.zeros(len(faces), np.int32); mi[nq:] = 1; me.polygons.foreach_set('material_index', mi)
uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', uvs[faces.ravel()].astype(np.float32).ravel())
me.update(); me.validate()
ter = bpy.data.objects.new('terrain', me); sc.collection.objects.link(ter)

# ---- materials
def paper(name, img=None, col=(0.93, 0.89, 0.78, 1), rough=0.88):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    for nm in ('Specular IOR Level',):
        if nm in b.inputs: b.inputs[nm].default_value = 0.12
    if img is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'; t.extension = 'EXTEND'
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = col
    return m
m_poster = paper('poster', poster); m_edge = paper('edge', col=(0.78, 0.72, 0.58, 1))
ter.data.materials.append(m_poster); ter.data.materials.append(m_edge)

# ---- sheet (poster paper, slightly thick)
sh = bpy.data.meshes.new('sheet')
sv = [(-PW / 2, -PH / 2, 0), (PW / 2, -PH / 2, 0), (PW / 2, PH / 2, 0), (-PW / 2, PH / 2, 0)]
sh.from_pydata(sv, [], [(0, 1, 2, 3)]); su = sh.uv_layers.new(name='UV')
su.data.foreach_set('uv', np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32))
so = bpy.data.objects.new('sheet', sh); sc.collection.objects.link(so)
so.data.materials.append(m_poster); so.data.materials.append(m_edge)
sol = so.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = SHEET_T; sol.offset = 1; sol.material_offset_rim = 1
# ---- backdrop
bd = bpy.data.meshes.new('backdrop'); R = 80
bd.from_pydata([(-R, -R, -0.5), (R, -R, -0.5), (R, R, -0.5), (-R, R, -0.5)], [], [(0, 1, 2, 3)])
bo = bpy.data.objects.new('backdrop', bd); sc.collection.objects.link(bo); bo.data.materials.append(paper('backdrop', col=(0.80, 0.72, 0.62, 1), rough=1.0))

# ---- light + camera
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = a.sun; sun.angle = math.radians(7.0); sun.color = (1.0, 0.96, 0.9)
so_ = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so_)
az, alt = math.radians(a.sun_az), math.radians(a.sun_alt)      # direction the light comes FROM (az clockwise from north = +Y)
so_.rotation_euler = (math.pi / 2 - alt, 0, -az + math.pi)     # Z-rot about +Z, light travels toward the opposite side
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.88, 0.84, 0.76, 1); bg.inputs['Strength'].default_value = 0.55
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = PH + 1.2
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); co.location = (0, 0, 60); sc.camera = co

# ---- render settings
sc.render.engine = 'CYCLES'; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True
sc.cycles.device = 'GPU' if a.gpu else 'CPU'
sc.render.resolution_x = a.width; sc.render.resolution_y = int(round(a.width * (PH + 1.2) / (PW + 1.2))); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16' if a.width > 3000 else '8'
if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save)
if a.render:
    sc.render.filepath = a.render; bpy.ops.render.render(write_still=True)
