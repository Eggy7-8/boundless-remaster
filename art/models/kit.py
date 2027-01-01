"""Tools for the new models (notes/HD.md). Blender's axes: x east, y NORTH, z up, metres; the .glb comes out with the game's axes.
  from kit import *
  m = Model('o52_306'); m.box((-1.6, -1.9, .2), (2.6, 2.4, 4), 'brick__8a5a44', bevel=.04); m.save()
A material is a texture of art/textures, with a tint when wanted: 'planks__4a6a9a'; 'flat__RRGGBB' has no texture; glass, window, water are special.
Every part takes bevel (0 = sharp), turn (True: the picture is turned by 90 degrees), M (a Matrix that moves it), shade (0..1, darker)."""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); TEX = ROOT + '/art/textures'; OUT = ROOT + '/extracted/hd/meshes'
V = Vector
def sets():
    try: return json.load(open(TEX + '/list.json', encoding='utf8'))
    except FileNotFoundError: return {}
SETS = sets()
STAND_IN = dict(grass='7cc850', dirt_path='e6cf92', cliff_rock='a5813f', rock_grey='9a9a96', town_paving='d8d2c8', town_paving_b='8e9290', stone_wall='a9a9a4', bark='6b4a2c', sand='e8d9a8')      # colours until a texture is painted
def linear(h): return tuple((c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))

def look(m):
    """What a slot's name means, for pictures made in Blender (Unreal's side is convert/hd_import.py)."""
    name = m.name.split('.')[0].removeprefix('HD_'); tex, _, tint = name.partition('__'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0]); s = SETS.get(tex, {}); c = linear(tint or ('ffffff' if s else STAND_IN.get(tex, 'dddddd')))
    b.inputs['Roughness'].default_value = s.get('rough', .85); b.inputs['Specular IOR Level'].default_value = .25
    mix = lambda a, z: (lambda n: (setattr(n, 'data_type', 'RGBA'), setattr(n, 'blend_type', 'MULTIPLY'), setattr(n.inputs[0], 'default_value', 1), t.links.new(a, n.inputs[6]), t.links.new(z, n.inputs[7]) if hasattr(z, 'links') else setattr(n.inputs[7], 'default_value', z), n.outputs[2])[-1])(t.nodes.new('ShaderNodeMix'))
    v = t.nodes.new('ShaderNodeVertexColor'); out = mix(v.outputs[0], (*c, 1))
    if tex in ('glass', 'window'): out = mix(v.outputs[0], (*linear(tint or ('8fb8d8' if tex == 'glass' else 'cfe0ea')), 1)); b.inputs['Roughness'].default_value = .12
    if tex == 'water': out = mix(v.outputs[0], (*linear('3f8fd8'), 1)); b.inputs['Roughness'].default_value = .1
    if s and (os.path.exists(f'{TEX}/{tex}.png') or os.path.exists(f'{TEX}/px/{tex}.png')):
        i = t.nodes.new('ShaderNodeTexImage'); px = os.path.exists(f'{TEX}/px/{tex}.png'); i.image = bpy.data.images.load(f'{TEX}/px/{tex}.png' if px else f'{TEX}/{tex}.png', check_existing=True); i.interpolation = 'Closest' if px else 'Linear'; out = mix(out, i.outputs[0])
        if s.get('cutout'): t.links.new(i.outputs[1], b.inputs['Alpha']); m.surface_render_method = 'DITHERED'
        if not px and os.path.exists(f'{TEX}/{tex}_h.png'):
            h = t.nodes.new('ShaderNodeTexImage'); h.image = bpy.data.images.load(f'{TEX}/{tex}_h.png', check_existing=True); h.image.colorspace_settings.name = 'Non-Color'
            u = t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value = s.get('bump', .03); t.links.new(h.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
    t.links.new(out, b.inputs['Base Color'])

def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)

class Model:
    def __init__(s, name): s.name = name; s.mats = []; s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UVMap'); s.dark = s.bm.verts.layers.float.new('dark'); s.sway = s.bm.verts.layers.float.new('sway'); s.line = s.bm.faces.layers.int.new('line'); s.bent = {}      # dark: how much shade a part has of its own; sway: how far the wind moves it (0..1), kept in the colour's alpha
    def mat(s, name):
        if name not in s.mats: s.mats.append(name)
        return s.mats.index(name)
    def add(s, bm, mat, bevel=0, turn=False, M=None, shade=0, smooth=True, segments=2, uv=None, angle=30, sway=None):
        """Takes over a bmesh (which it empties). uv: None = by the faces' direction, in metres; 'keep' = the bmesh has its own."""
        cut = set()
        if bevel:      # one clean cut, as by hand; it catches the light as a drawn bright line (the alpha of plain materials)
            smooth = False; e = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
            r = bmesh.ops.bevel(bm, geom=e, offset=bevel, offset_type='OFFSET', segments=1, profile=.5, affect='EDGES', clamp_overlap=True); cut = set(r['faces'])
        if M is not None:
            bm.transform(M)
            if M.determinant() < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.normal_update(); k = s.mat(mat); size = SETS.get(mat.split('__')[0], {}).get('metres', 2); old = bm.loops.layers.uv.active; new = {}
        for v in bm.verts: n = s.bm.verts.new(v.co); n[s.dark] = shade; n[s.sway] = sway(v.co) if sway else 0; new[v] = n
        for f in bm.faces:
            try: g = s.bm.faces.new([new[v] for v in f.verts])
            except ValueError: continue
            g.material_index = k; g.smooth = smooth; g[s.line] = f in cut; n = f.normal
            if uv == 'keep' and old:
                for a, b in zip(g.loops, f.loops): a[s.uv].uv = b[old].uv
            else:
                t = V((1, 0, 0)) if abs(n.z) > .92 else V((-n.y, n.x, 0)).normalized(); w = V((0, 1, 0)) if abs(n.z) > .92 else n.cross(t)
                for l in g.loops: p = l.vert.co; q = (p.dot(t)/size, p.dot(w)/size); l[s.uv].uv = q[::-1] if turn else q
        bm.free(); return s
    # ---- parts
    def box(s, a, b, mat, bevel=.03, **k):
        a, b = V(a), V(b); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); d = V(abs(b[i] - a[i]) for i in range(3))
        bmesh.ops.scale(bm, vec=d, verts=bm.verts); bmesh.ops.translate(bm, vec=(a + b)/2, verts=bm.verts); return s.add(bm, mat, min(bevel, min(d)*.45), **k)
    def prism(s, points, start, end, mat, bevel=.03, axis='y', **k):
        """A flat shape pushed through space. points: (across, up) for axis y (across = x) and x (across = y); (x, y) for axis z."""
        bm = bmesh.new(); at = dict(x=lambda p, t: (t, p[0], p[1]), y=lambda p, t: (p[0], t, p[1]), z=lambda p, t: (p[0], p[1], t))[axis]
        f = bm.faces.new([bm.verts.new(at(p, start)) for p in points]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); d = V(at((0, 0), end)) - V(at((0, 0), start))
        bmesh.ops.translate(bm, vec=d, verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return s.add(bm, mat, bevel, **k)
    def lathe(s, profile, at, mat, n=16, bevel=0, start=0, turn_by=360, **k):
        """Turned round the upright axis: profile = [(radius, height), ...] from below to above."""
        bm = bmesh.new(); full = turn_by >= 360; m = n if full else n + 1; uv = bm.loops.layers.uv.new('u'); size = SETS.get(mat.split('__')[0], {}).get('metres', 2)
        rings = [[bm.verts.new((at[0] + r*math.cos(math.radians(start + turn_by*i/n)), at[1] + r*math.sin(math.radians(start + turn_by*i/n)), at[2] + z)) for i in range(m)] if r > 1e-4 else [bm.verts.new((at[0], at[1], at[2] + z))]*m for r, z in profile]
        R = max(r for r, _ in profile); far = [0]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]): far.append(far[-1] + math.hypot(r1 - r0, z1 - z0))
        turns = max(1, round(2*math.pi*R*turn_by/360/size))/n
        for j in range(len(rings) - 1):
            for i in range(n):
                q = [(rings[j][i], i, j), (rings[j][(i + 1) % m], i + 1, j), (rings[j+1][(i + 1) % m], i + 1, j + 1), (rings[j+1][i], i, j + 1)]; seen = []
                for c in q:
                    if c[0] not in [x[0] for x in seen]: seen.append(c)
                if len(seen) < 3: continue
                f = bm.faces.new([c[0] for c in seen])
                for l, c in zip(f.loops, seen): l[uv].uv = (c[1]*turns, far[c[2]]/size)
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if len(set(ring)) > 2 and full:
                f = bm.faces.new(ring[::-1] if flip else ring)
                for l in f.loops: l[uv].uv = (l.vert.co.x/size, l.vert.co.y/size)
        return s.add(bm, mat, bevel, uv=None if bevel else 'keep', **k)
    def cyl(s, a, b, r, mat, n=12, bevel=.015, **k):
        """A round bar from a to b."""
        a, b = V(a), V(b); d = b - a; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=k.pop('r2', r), depth=d.length)
        bm.transform(Matrix.Translation((a + b)/2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return s.add(bm, mat, min(bevel, r*.4), angle=50, **k)
    def tube(s, points, r, mat, n=8, **k):
        """A round pipe along points."""
        P = [V(p) for p in points]; bm = bmesh.new(); rings = []; up = None
        for i, p in enumerate(P):
            d = ((P[min(i+1, len(P)-1)] - P[max(i-1, 0)])).normalized(); side = (up - d*up.dot(d)).normalized() if up else d.orthogonal().normalized(); up = side; w = d.cross(side); R = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([bm.verts.new(p + (side*math.cos(a) + w*math.sin(a))*R) for a in (2*math.pi*j/n for j in range(n))])
        for a, b in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return s.add(bm, mat, **k)
    def ball(s, at, r, mat, scale=(1, 1, 1), n=3, rough=0, seed=0, **k):
        """Round; rough > 0 makes a stone of it."""
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); off = V((seed*7.31, seed*3.17, seed*1.7))
        for v in bm.verts:
            p = v.co.copy(); d = 1 + rough*(noise.noise(p*1.3 + off)*1.2 + noise.noise(p*2.9 + off)*.4); v.co = V((p.x*scale[0], p.y*scale[1], p.z*scale[2]))*r*d + V(at)
        return s.add(bm, mat, **k)
    def quad(s, points, mat, uv=None, **k):
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in points])
        if uv:
            u = bm.loops.layers.uv.new('u')
            for l, q in zip(f.loops, uv): l[u].uv = q
        return s.add(bm, mat, uv='keep' if uv else None, **k)
    # ---- things houses have; every wall thing is made on the south side and moved by M
    def window(s, x, z, w, h, y, frame='flat__f2efe6', glass='window', M=None, deep=.07, bars=(1, 1), sill=True, shutters=None, edge=.06):
        """In a wall whose outside is at y (looking south): frame that stands out a little, glass set back. bars: panes across, up."""
        x0, x1, z0, z1 = x - w/2, x + w/2, z, z + h; y0, y1 = y - .035, y + deep; k = dict(M=M, bevel=.012)
        for a, b in (((x0 - edge, z0 - edge), (x0, z1 + edge)), ((x1, z0 - edge), (x1 + edge, z1 + edge)), ((x0, z1), (x1, z1 + edge)), ((x0, z0 - edge), (x1, z0))): s.box((a[0], y0, a[1]), (b[0], y1, b[1]), frame, **k)
        s.box((x0, y + .015, z0), (x1, y + .03, z1), glass, M=M, bevel=0)
        for i in range(1, bars[0]): c = x0 + w*i/bars[0]; s.box((c - .016, y - .01, z0), (c + .016, y + .03, z1), frame, M=M, bevel=.005)
        for i in range(1, bars[1]): c = z0 + h*i/bars[1]; s.box((x0, y - .01, c - .016), (x1, y + .03, c + .016), frame, M=M, bevel=.005)
        if sill: s.box((x0 - edge*1.6, y - .1, z0 - edge - .035), (x1 + edge*1.6, y + .02, z0 - edge + .01), frame, **k)
        if shutters:
            for a in (x0 - edge - w*.42, x1 + edge + .01):
                b = a + w*.41; s.box((a, y - .045, z0 - edge), (b, y - .005, z1 + edge), shutters, **k); n = max(3, round(h/.11))
                for i in range(n): c = z0 + (i + .5)*h/n; s.box((a + .03, y - .065, c - .03), (b - .03, y - .04, c + .02), shutters, M=M, bevel=.008)
        return s
    def tiles(s, a, b, c, d, mat, tile=(.26, .3), thick=.045, seed=1):
        """A roof slope of real tiles. a, b: the eaves (left, right seen from outside), c, d: the ridge above b and a. Every tile is a part."""
        a, b, c, d = map(V, (a, b, c, d)); n = ((b - a).cross(d - a)).normalized(); up = max((d - a).length, (c - b).length); rows = max(1, round(up/tile[1])); r = random.Random(seed); bm = bmesh.new()
        for j in range(rows):
            t0, t1 = j/rows, min(1, (j + 1.18)/rows); p0, q0, p1, q1 = a.lerp(d, t0), b.lerp(c, t0), a.lerp(d, t1), b.lerp(c, t1); L = max((q0 - p0).length, .01); m = max(1, round(L/tile[0]))
            for i in range(-1 if j % 2 else 0, m):
                u0, u1 = max(0, (i + (.5 if j % 2 else 0))/m), min(1, (i + 1 + (.5 if j % 2 else 0))/m)
                if u1 - u0 < .02/m: continue
                g = .012/L; w0, w1, w2, w3 = p0.lerp(q0, u0 + g), p0.lerp(q0, u1 - g), p1.lerp(q1, u1 - g), p1.lerp(q1, u0 + g); lift = n*(thick + r.random()*.012); low = n*.004
                if min((w1 - w0).length, (w2 - w3).length) < .004: continue
                mid0, mid1 = (w0 + w1)/2 + n*(thick*1.45) , (w3 + w2)/2 + n*(thick*.55); f0, f1, f2, f3 = w0 + lift, w1 + lift, w2 + low, w3 + low; dn = (w0 - w3).normalized()*.03; mid0 += dn
                v = [bm.verts.new(p) for p in (f0, mid0, f1, f2, mid1, f3, w0, (w0 + w1)/2 + dn, w1)]
                for f in ((0, 1, 4, 5), (1, 2, 3, 4), (6, 7, 1, 0), (7, 8, 2, 1), (6, 0, 5), (8, 3, 2)): bm.faces.new([v[x] for x in f])
        s.add(bm, mat, smooth=False); return s
    def rail(s, a, b, h, mat, post=.07, gap=.16, bar=.028, top=.05, ends=True, posts=2.0, low=.09, M=None):
        """A railing from a to b (points on the ground), h high, with round bars."""
        a, b = V(a), V(b); L = (b - a).length; up = V((0, 0, 1)); n = max(1, round(L/posts)); k = dict(M=M)
        for i in range(n + 1):
            if ends or 0 < i < n: p = a.lerp(b, i/n); s.cyl(p, p + up*(h + .05), post/2*1.15, mat, 8, .012, **k); s.ball(p + up*(h + .08), post*.75, mat, n=2, **k)
        s.cyl(a + up*h, b + up*h, top/2, mat, 8, .008, **k); s.cyl(a + up*low, b + up*low, bar*.8, mat, 6, .005, **k); m = max(1, round(L/gap))
        for i in range(1, m): p = a.lerp(b, i/m); s.cyl(p + up*low, p + up*h, bar/2, mat, 6, 0, **k)
        return s
    # ---- the end
    def save(s, ao=1, floor=None, reach=.55, out=None, auto=True, pivot=None):
        """Shade in the corners, soft normals over the bevels, and the .glb. floor: the ground's height, for shade at the foot (None: the lowest point)."""
        bm = s.bm; bm.verts.ensure_lookup_table(); bm.normal_update(); me = bpy.data.meshes.new(s.name)
        for n in s.mats:
            k = n[5:] if n.startswith('old__') else 'HD_' + n; m = bpy.data.materials.get(k) or bpy.data.materials.new(k); look(m) if k != n[5:] else None; me.materials.append(m)
        tree = BVHTree.FromBMesh(bm); r = random.Random(3); rays = [V((math.cos(a)*q, math.sin(a)*q, math.sqrt(1 - q*q))) for a, q in ((r.random()*6.283, math.sqrt((i + .5)/20)) for i in range(20))]; ground = min(v.co.z for v in bm.verts) if floor is None else floor; col = bm.loops.layers.float_color.new('Color')
        for v in bm.verts:
            hit = 0; own = v.index in s.bent and s.bent[v.index][1]
            if ao and v.link_faces and not own:
                n = v.normal if v.normal.length else V((0, 0, 1)); q = n.to_track_quat('Z', 'Y'); o = v.co + n*.012
                for d in rays:
                    w = q @ d; h = tree.ray_cast(o, w, reach); far = h[3] if h[0] else None
                    if w.z < -.05: g = (ground - o.z)/w.z; far = g if 0 <= g < reach and (far is None or g < far) else far
                    if far is not None: hit += 1 - far/reach
            a = max(.4, 1 - ao*.75*hit/len(rays))*(1 - v[s.dark]); c = V(own or (1, 1, 1))
            for l in v.link_loops: l[col] = (a*c.x, a*c.y, a*(c.z*.96 + .04), 1 if l.face[s.line] else v[s.sway])
        bend = {i: V(b[0]) for i, b in s.bent.items() if b[0]}; bm.verts.index_update(); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(ob); me.color_attributes.active_color = me.color_attributes['Color']; me.color_attributes.render_color_index = 0
        if bend: me.normals_split_custom_set_from_vertices([bend.get(i, v.normal) for i, v in enumerate(me.vertices)])
        elif auto:
            w = ob.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 80; w.mode = 'FACE_AREA'
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; os.makedirs(out or OUT, exist_ok=True); path = f'{out or OUT}/{s.name}.glb'
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_yup=True, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_animations=False, export_tangents=False)
        dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg).to_mesh(); e.calc_loop_triangles(); lo = [round(min(v.co[i] for v in e.vertices), 2) for i in range(3)]; hi = [round(max(v.co[i] for v in e.vertices), 2) for i in range(3)]
        print(f'HD {s.name}: {len(e.loop_triangles)} triangles, {len(s.mats)} materials, {lo} {hi}', flush=True); return ob
def around(deg, x=0, y=0): return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation((-x, -y, 0))
