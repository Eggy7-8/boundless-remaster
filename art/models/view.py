"""Pictures of models: blender -b --factory-startup -P art/models/view.py -- OUT.png [--from x,y,z] [--at x,y,z] [--size m] A.glb B.glb ... (several stand side by side)
or  -- OUT.png --zone 427 [--at x,z of the tile] [--size m]: a whole place as the game puts it together, new models where there are any"""
import bpy, sys, math, os, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--')+1:]; out = a.pop(0); opt = {}
while a and a[0].startswith('--'): opt[a[0]] = a[1]; a = a[2:]
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
known = {}
def meshes(name):
    if name not in known:
        f = f'extracted/hd/meshes/{name}.glb'; f = f if os.path.exists(f) else f'extracted/meshes/{name}.glb'
        if not os.path.exists(f): known[name] = []; return []
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(f)); o = list(bpy.context.selected_objects); known[name] = [q.data for q in o if q.type == 'MESH']; [bpy.data.objects.remove(q) for q in o]
    return known[name]
def stand(name, M):
    for d in meshes(name): o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.matrix_world = M
    f = f'extracted/hd/places/{name}.json'
    if os.path.exists(f):
        for k, L in json.load(open(f)).items():
            for x, y, z, yaw, size, high in L: stand(k, M @ Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(-yaw), 4, 'Z') @ Matrix.Diagonal((size, size, high, 1)))
if '--zone' in opt:
    S = json.load(open('extracted/game/scenes.json', encoding='utf8'))['scenes'][opt['--zone']]
    for m in S['models']: x, y, z = m['at']; stand(m['mesh'], Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(-m['yaw']), 4, 'Z'))
    if '--at' in opt: q = [float(v) for v in opt['--at'].split(',')]; i = [min(max(int(v), 0), n - 1) for v, n in zip(q, (S['w'], S['h']))]; opt['--at'] = f"{q[0]},{-q[1]},{(S['height'][i[1]][i[0]] or 0) + 1}"
    opt.setdefault('--size', '18'); opt.setdefault('--from', '0,-1,.95')
elif len(a) == 1 and os.path.exists(f'extracted/hd/places/{os.path.basename(a[0])[:-4]}.json') and '/hd/' in a[0].replace(os.sep, '/'): stand(os.path.basename(a[0])[:-4], Matrix()); opt.setdefault('--at', '0,0,1'); opt.setdefault('--size', '50'); a = []
x = 0; lo = Vector((1e9,)*3); hi = -lo
for f in a:
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(f)); new = [o for o in bpy.context.selected_objects]
    bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    w0, w1 = min(p.x for p in pts), max(p.x for p in pts); d = (x - w0) if len(a) > 1 else 0
    for o in new:
        if not o.parent: o.location.x += d
    for p in pts:
        for i, v in enumerate((p.x + d, p.y, p.z)): lo[i] = min(lo[i], v); hi[i] = max(hi[i], v)
    x += w1 - w0 + 1
for m in bpy.data.materials:      # old slots show the ROM's picture; new ones (HD_NAME__RRGGBB) are drawn by kit.py's rule
    n = m.name.split('.')[0]; old = f'extracted/textures/{n}.png'
    if n.startswith('HD_'):
        sys.path.insert(0, 'art/models'); import kit; kit.look(m); continue
    if not os.path.exists(old): continue
    m.use_nodes = True; t = m.node_tree; b = t.nodes.get('Principled BSDF'); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.abspath(old)); i.interpolation = 'Closest'
    v = t.nodes.new('ShaderNodeVertexColor'); x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
    t.links.new(i.outputs[0], x.inputs[6]); t.links.new(v.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], b.inputs['Base Color']); t.links.new(i.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; m.surface_render_method = 'DITHERED'
at = Vector(map(float, opt['--at'].split(','))) if '--at' in opt else (lo + hi)/2
size = float(opt.get('--size', max(hi.x - lo.x, (hi.y - lo.y + hi.z - lo.z)*.9)*1.1)); d = Vector(map(float, opt.get('--from', '.35,-1,.75').split(','))).normalized()
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(c); c.data.lens = 60; c.location = at + d*size*60/36*1.05; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.data.clip_end = 900
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); bpy.context.collection.objects.link(s); s.data.energy = 3.2; s.data.color = (1, .95, .86); s.data.angle = .03; s.rotation_euler = (math.radians(42), 0, math.radians(38))
sc = bpy.context.scene; sc.camera = c; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .6, .85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 32; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = 1600; sc.render.resolution_y = 1000; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
