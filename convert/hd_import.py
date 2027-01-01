"""The new models and painted textures into Unreal, over the old ones (notes/HD.md). Run by  python -X utf8 convert/hd.py [names]."""
import glob, hashlib, json, os, re
import unreal as u
ROOT = os.path.abspath(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).replace('\\', '/'); HD = ROOT + '/extracted/hd'; TO = '/Game/Boundless'; tools = u.AssetToolsHelpers.get_asset_tools(); mel = u.MaterialEditingLibrary; lib = u.EditorAssetLibrary; P = u.MaterialProperty
SETS = json.load(open(ROOT + '/art/textures/list.json', encoding='utf8')); only = set(json.loads(os.environ.get('HD_WANT', '[]'))); bad = 0
def md5(f): return hashlib.md5(open(f, 'rb').read()).hexdigest()

# ---- textures: smooth, with mip levels
def texture(name, normal=False):
    f = f'{HD}/tex/{name}_n.png' if normal else f'{ROOT}/art/textures/px/{name}.png'; pixel = not normal and os.path.exists(f); f = f if normal or pixel else f'{ROOT}/art/textures/{name}.png'
    if not os.path.exists(f): return None
    path = f'{TO}/hd/T_{name}{"_n" if normal else ""}'; mark = md5(f) + '3'
    if lib.does_asset_exist(path) and lib.get_metadata_tag(u.load_asset(path), 'Source') == mark: return u.load_asset(path)
    t = u.AssetImportTask(); t.filename = f; t.destination_path = TO + '/hd'; t.destination_name = path.split('/')[-1]; t.automated = t.replace_existing = True; t.save = False; tools.import_asset_tasks([t]); x = u.load_asset(path); ramp = '_ramp' in name or pixel; clamp = '_ramp' in name; wrap = u.TextureAddress.TA_CLAMP if clamp else u.TextureAddress.TA_WRAP
    for k, v in dict(compression_settings=u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_EDITOR_ICON if ramp else u.TextureCompressionSettings.TC_DEFAULT, srgb=not normal, lod_group=u.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if normal else u.TextureGroup.TEXTUREGROUP_WORLD, address_x=wrap, address_y=wrap,
                     mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS if clamp else u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if pixel else u.TextureMipGenSettings.TMGS_SHARPEN2, filter=u.TextureFilter.TF_NEAREST if pixel else u.TextureFilter.TF_DEFAULT, never_stream=True).items(): x.set_editor_property(k, v)
    lib.set_metadata_tag(x, 'Source', mark); return x

# ---- the materials
VERSION = '8'
def master(name, kind):
    path = f'{TO}/{name}'; mark = VERSION + md5(os.path.abspath(__file__) if '__file__' in globals() else ROOT + '/convert/hd_import.py')
    if lib.does_asset_exist(path):
        m = u.load_asset(path)
        if lib.get_metadata_tag(m, 'Source') == mark: return m
        mel.delete_all_material_expressions(m)
    else: m = tools.create_asset(name, TO, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('two_sided', kind in ('leaf', 'cut', 'water', 'clear')); m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED if kind == 'cut' else u.BlendMode.BLEND_TRANSLUCENT if kind == 'clear' else u.BlendMode.BLEND_OPAQUE); m.set_editor_property('used_with_instanced_static_meshes', True)
    new = lambda c, x, y: mel.create_material_expression(m, c, x, y); join = mel.connect_material_expressions
    def scalar(n, v): s = new(u.MaterialExpressionScalarParameter, -1400, 600); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', v); return s, ''
    def vector(n, v): s = new(u.MaterialExpressionVectorParameter, -1400, 700); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', u.LinearColor(*v)); return s, ''
    def world(n): s = new(u.MaterialExpressionCollectionParameter, -1400, 800); s.set_editor_property('collection', year if n in ('Snow', 'Evening') else wind); s.set_editor_property('parameter_name', n); return s, ''
    def custom(code, size, x=-500, y=0, **pins):
        c = new(u.MaterialExpressionCustom, x, y); c.set_editor_property('code', code); c.set_editor_property('output_type', getattr(u.CustomMaterialOutputType, f'CMOT_FLOAT{size}')); I = []
        for n in pins: i = u.CustomInput(); i.set_editor_property('input_name', n); I.append(i)
        c.set_editor_property('inputs', I)
        for n, (e, o) in pins.items(): join(e, o, c, n)
        return c, ''
    def put(what, prop): mel.connect_material_property(what[0], what[1], prop)
    def tex(n, default, normal=False):
        t = new(u.MaterialExpressionTextureSampleParameter2D, -1000, 0); t.set_editor_property('parameter_name', n); t.set_editor_property('texture', u.load_asset(default)); t.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else u.MaterialSamplerType.SAMPLERTYPE_COLOR); return t
    ink = (new(u.MaterialExpressionVertexColor, -1000, 300), ''); alpha = (ink[0], 'A'); where = (new(u.MaterialExpressionWorldPosition, -1400, 0), ''); time = (new(u.MaterialExpressionTime, -1400, 100), ''); up = (new(u.MaterialExpressionVertexNormalWS, -1400, 200), '')
    pic = tex('Tex', '/Engine/EngineResources/WhiteSquareTexture'); bump = tex('Bump', '/Engine/EngineMaterials/DefaultNormal', True); wet = world('Wetness')
    NOISE = """struct F { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
 float n(float2 p) { float2 i = floor(p), f = p - i; f = f*f*(3 - 2*f); return lerp(lerp(h(i), h(i + float2(1,0)), f.x), lerp(h(i + float2(0,1)), h(i + 1), f.x), f.y); } } q;
"""
    if kind == 'smoke':      # drawn like a cartoon's: round puffs in two tones that rise, drift off to the west and shrink away
        put(custom('float l = dot(N, normalize(float3(.35, .45, .8))) + .12*sin(dot(Pos, float3(.05, .07, .06))); return Tint.rgb * (l > .25 ? 1 : l > -.25 ? float3(.70, .74, .84) : float3(.48, .53, .68));', 3, N=up, Pos=where, Tint=vector('Tint', (.6, .62, .7, 1))), P.MP_BASE_COLOR); put(scalar('Rough', 1), P.MP_ROUGHNESS); put(scalar('Shine', 0), P.MP_SPECULAR)
        put(custom('if (A < .01) return float3(0, 0, 0); float own = 50 + 2*round(A*18 - .5); float3 N = normalize(L); float u = frac(T*.085 + A), e = smoothstep(0, .10, u)*(1 - smoothstep(.55, 1, u)), k = A*57; float3 c = float3(-880*u*u - 60*u, 70*u*sin(u*6 + k), 210*(1 - exp(-3.2*u)) + 60*u); return c + N*((30 + 105*u)*e*(.8 + .35*frac(k*.37))*(1 + .13*sin(dot(N, float3(4, 5, 4.5)) + k + T)) - own);', 3, T=time, A=alpha, L=(new(u.MaterialExpressionPreSkinnedPosition, -1400, 400), '')), P.MP_WORLD_POSITION_OFFSET)      # by the corner's place: facets have normals of their own and would come apart
        mel.recompile_material(m); lib.set_metadata_tag(m, 'Source', mark); return m
    if kind == 'water':
        base = custom(NOISE + """float2 p = Pos.xy * 0.01; float a = q.n(p*1.1 + float2(T*.16, T*.10)) + q.n(p*2.3 - float2(T*.13, -T*.17))*.5; float b = q.n(p*3.1 + float2(-T*.22, T*.15)) ; float lines = 1 - smoothstep(.0, .055, abs(a - .75 + (b - .5)*.25)); float glint = smoothstep(.80, .92, q.n(p*float2(1.3, 5) + float2(T*.3, 0)));
return lerp(lerp(Tint.rgb*.62, Tint.rgb, saturate(a*.7)), float3(.75, .92, 1), saturate(lines*.30 + glint*.35)) * Ink.rgb;""", 3, Pos=where, T=time, Tint=vector('Tint', (.05, .27, .66, 1)), Ink=ink)
        put(base, P.MP_BASE_COLOR); put(custom(NOISE + """float2 p = Pos.xy * 0.012; float2 s = float2(T*.35, T*.22); float e = .12; float c = q.n(p*2 + s) + q.n(p*4.3 - s*1.3)*.5; float x = q.n((p + float2(e,0))*2 + s) + q.n((p + float2(e,0))*4.3 - s*1.3)*.5; float y = q.n((p + float2(0,e))*2 + s) + q.n((p + float2(0,e))*4.3 - s*1.3)*.5; return normalize(float3((c - x)*.35, (c - y)*.35, 1));""", 3, Pos=where, T=time), P.MP_NORMAL)
        put(scalar('Rough', .28), P.MP_ROUGHNESS); put(scalar('Shine', .35), P.MP_SPECULAR); mel.recompile_material(m); lib.set_metadata_tag(m, 'Source', mark); return m
    code = NOISE + """float3 c = Tex.rgb * Tint.rgb * Ink.rgb; float2 p = Pos.xy * .01;
float v = q.n(p*.23 + 3)*.6 + q.n(p*.71)*.4; c *= 1 + (v - .5) * 2 * Vary; c = lerp(c, c * float3(1.05, 1.0, .82), saturate((q.n(p*.11 + 9) - .45)*2) * Vary * 2);
c *= 1 + Edge * A * .55; c = lerp(c, c*.70, Wet*.65);
float2 g = (floor(p*32) + .5)/32; float k = Snow * SnowOn * (Up.z + (q.n(g*2.7) - .5)*.42 + (q.n(g*9) - .5)*.30); float s = step(.62, k), rim = step(.54, k) - s;      // its border is drawn in pixels, with a blue line of shade under it
c = lerp(c, c*float3(.55, .66, .92), rim); return lerp(c, (k > .80 ? float3(.80, .87, .96) : float3(.62, .74, .92)) * (.6 + .4*Ink.g), s);"""
    base = custom(code, 3, Tex=(pic, 'RGB'), Tint=vector('Tint', (1, 1, 1, 1)), Ink=ink, Pos=where, Vary=scalar('Vary', .06), Wet=wet, Snow=world('Snow'), SnowOn=scalar('SnowOn', 1), Up=up, A=alpha, Edge=scalar('Edge', 0 if kind in ('leaf', 'cut', 'clear') else 1))
    if kind == 'window':       # panes: sky in them by day, warm light in the evening (Lit: MPC)
        base = custom("""float s = frac((Pos.x + Pos.y)*.006 + Pos.z*.009); float band = smoothstep(.35, .38, s) * (1 - smoothstep(.55, .58, s)) + smoothstep(.62, .64, s)*(1 - smoothstep(.68, .70, s)); return lerp(Tint.rgb, float3(.80, .90, .98), band*.45) * Ink.rgb;""", 3, Pos=where, Tint=vector('Tint', (.22, .38, .55, 1)), Ink=ink)
        put(custom('return float3(1.0, .62, .26) * Lit * Bright * Ink.rgb;', 3, Lit=world('Evening'), Bright=scalar('Bright', 1.6), Ink=ink), P.MP_EMISSIVE_COLOR)
    else: put(custom('return Base * Glow;', 3, Base=base, Glow=scalar('Glow', 0)), P.MP_EMISSIVE_COLOR)
    put(base, P.MP_BASE_COLOR); put(custom('return lerp(Rough, .30, Wet * saturate(Up.z));', 1, Rough=scalar('Rough', .85), Wet=wet, Up=up), P.MP_ROUGHNESS); put(custom('return Shine + Wet*.25;', 1, Shine=scalar('Shine', .22), Wet=wet), P.MP_SPECULAR)
    if kind != 'leaf': put((bump, 'RGB'), P.MP_NORMAL)
    if kind == 'clear': put(custom('return Alpha * A;', 1, Alpha=scalar('Alpha', .45), A=alpha), P.MP_OPACITY); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE)
    if kind == 'cut': put((pic, 'A'), P.MP_OPACITY_MASK)
    if kind in ('leaf', 'cut'):
        put(custom("""float f = dot(Pos.xy, float2(0.006, 0.004)); float2 w = float2(sin(f + T*1.5) + .35*sin(f*5 + T*3.7), cos(f*.8 + T*1.1) + .3*cos(f*4 + T*4.1)); float3 o = float3(w * Sway, 0);
float4 feet[4] = {P0, P1, P2, P3}; float dip = 0; float2 b = 0;
[unroll] for (int i = 0; i != 4; ++i) { float3 d = Pos - feet[i].xyz; float k = (1 - smoothstep(12, 85, length(float3(d.xy, d.z*.5)))) * feet[i].w * Bend; b += normalize(d.xy + .001) * k * 26; dip = max(dip, k); }
return (o + float3(b, -24*dip)) * A;""", 3, Pos=where, T=time, A=alpha, Sway=scalar('Sway', 5), Bend=scalar('Bend', 0), P0=world('Foot0'), P1=world('Foot1'), P2=world('Foot2'), P3=world('Foot3')), P.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m); lib.set_metadata_tag(m, 'Source', mark); return m

wind = u.load_asset(TO + '/MPC_FieldWind'); year = u.load_asset(TO + '/hd/MPC_Season') if lib.does_asset_exist(TO + '/hd/MPC_Season') else tools.create_asset('MPC_Season', TO + '/hd', u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew()); S = list(year.get_editor_property('scalar_parameters'))
for n in ('Snow', 'Evening'):
    if n not in [str(s.get_editor_property('parameter_name')) for s in S]: v = u.CollectionScalarParameter(); v.set_editor_property('parameter_name', n); v.set_editor_property('default_value', 0); S.append(v)
year.set_editor_property('scalar_parameters', S)
MASTERS = (('M_HD', 'plain'), ('M_HD_Leaf', 'leaf'), ('M_HD_Cut', 'cut'), ('M_HD_Window', 'window'), ('M_HD_Water', 'water'), ('M_HD_Clear', 'clear'), ('M_HD_Smoke', 'smoke'))
linear = lambda h: [c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4 for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4))]
seasons_file = HD + '/seasons.json'; seasons = json.load(open(seasons_file)) if os.path.exists(seasons_file) else {}; made = {}
def instance(asset, slot, tex):
    name, _, tint = slot[3:].partition('__'); s = SETS.get(tex) or SETS.get(name, {}); special = 'clear' if name in ('clear', 'beam') else name if name in ('window', 'water', 'smoke') else 'window' if name == 'glass' else 'leaf' if name.endswith('_ramp') or name == 'leaf_flat' else 'cut' if s.get('cutout') else 'plain'
    path = f'{TO}/materials/{asset}'; i = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(asset, TO + '/materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); mel.set_material_instance_parent(i, M[special])
    t = texture(tex); n = None if os.path.exists(f'{ROOT}/art/textures/px/{tex}.png') else texture(tex, True) if s.get('bump') else None      # pixel art has its light drawn in
    if t: mel.set_material_instance_texture_parameter_value(i, 'Tex', t)
    elif special == 'plain' and name not in ('flat', 'lamp', 'leaf_flat'): missing.add(name)
    mel.set_material_instance_texture_parameter_value(i, 'Bump', n or u.load_asset('/Engine/EngineMaterials/DefaultNormal'))
    if tint or (special == 'plain' and not t): mel.set_material_instance_vector_parameter_value(i, 'Tint', u.LinearColor(*linear(tint or 'b0b0b0'), 1))
    V = dict(Rough=s.get('rough', .8))
    if special == 'leaf': V |= dict(Sway=4 if name != 'leaf_ramp' else 6, Bend=0 if name == 'leaf_ramp' else 1, Vary=.10, SnowOn=0)
    if name in ('grass', 'dirt_path', 'sand'): V['Vary'] = .12
    if name == 'flat': V['Vary'] = .0
    if name == 'glass': V['Bright'] = 0
    if name == 'clear': V |= dict(Alpha=.45, Rough=.2, Shine=.5, SnowOn=0)
    if name == 'beam': V |= dict(Alpha=.16, Glow=1, SnowOn=0)
    if name == 'lamp': V |= dict(Glow=1)
    if name == 'smoke': V = {}
    if special in ('window', 'water'): V.pop('Rough'); V |= dict(Rough=.18 if special == 'window' else .28, Shine=.4)
    V |= s.get('values', {})
    for k, v in V.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    mel.update_material_instance(i); return i
missing = set(); looks = json.loads(os.environ.get('HD_SLOTS', '[]')); bare = not looks      # looks: this run makes the materials; else they are only used
def material(slot):
    if slot in made: return made[slot]
    if bare: made[slot] = u.load_asset(f'{TO}/materials/MI_{slot}') if lib.does_asset_exist(f'{TO}/materials/MI_{slot}') else None; return made[slot]
    if not slot.startswith('HD_'): made[slot] = u.load_asset(f'{TO}/materials/MI_{slot}') if lib.does_asset_exist(f'{TO}/materials/MI_{slot}') else None; return made[slot]
    name = slot[3:].partition('__')[0]; year = SETS.get(name, {}).get('season') or [name]*4; made[slot] = instance('MI_' + slot, slot, year[0]); names = [slot]
    for k in range(1, 4):
        if year[k] != year[0]: instance(f'MI_{slot}_s{k}', slot, year[k]); names.append(f'{slot}_s{k}')
        else: names.append(slot)
    if len(set(names)) > 1: seasons[slot] = names
    return made[slot]

# ---- the models
pipe = u.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property('import_materials', False); pipe.material_pipeline.texture_pipeline.set_editor_property('import_textures', False); pipe.mesh_pipeline.set_editor_property('collision', False); pipe.mesh_pipeline.set_editor_property('build_nanite', False)
manager = u.InterchangeManager.get_interchange_manager_scripted(); sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem) or u.EditorStaticMeshLibrary; done = 0
if looks: M = {k: master(n, k) for n, k in MASTERS}; [material(s) for s in looks]
for f in sorted(glob.glob(HD + '/meshes/*.glb')):
    n = os.path.basename(f)[:-4]; path = f'{TO}/hd/meshes/{n}'; mark = md5(f)
    if n not in only: continue
    if lib.does_asset_exist(path):
        old = u.load_asset(path)
        if lib.get_metadata_tag(old, 'Source') == mark:
            os.makedirs(HD + '/done', exist_ok=True); open(f'{HD}/done/{n}', 'w').write(mark); continue
        lib.delete_asset(path)
    p = u.ImportAssetParameters(); p.is_automated = True; p.replace_existing = True; p.override_pipelines = [u.SoftObjectPath(pipe.get_path_name())]; manager.import_asset(TO + '/hd/meshes', u.InterchangeManager.create_source_data(f), p); mesh = u.load_asset(path)
    if not mesh: u.log_error('REMASTER no mesh from ' + n); bad += 1; continue
    slots = []
    for s in mesh.static_materials:
        k = re.sub(r'\.\d+$', '', str(s.material_slot_name)); i = material(k)
        if i: s.set_editor_property('material_interface', i)
        else: u.log_error(f'REMASTER {n}: no material {k}'); bad += 1
        slots.append(s)
    mesh.set_editor_property('static_materials', slots)
    if n.startswith('hd_tree'):      # further away with fewer leaves
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False; L = []
        for part, size in ((1, 1), (.5, .22), (.22, .09)): x = u.StaticMeshReductionSettings(); x.percent_triangles = part; x.screen_size = size; L.append(x)
        o.reduction_settings = L; sub.set_lods(mesh, o)
    lib.set_metadata_tag(mesh, 'Source', mark); done += 1
    if lib.save_asset(path, only_if_is_dirty=False) and None not in [made.get(re.sub(r'\.\d+$', '', str(x.material_slot_name))) for x in slots]: os.makedirs(HD + '/done', exist_ok=True); open(f'{HD}/done/{n}', 'w').write(mark)
    else: u.log_error('REMASTER not saved: ' + n); bad += 1
if looks: json.dump(seasons, open(seasons_file, 'w')); lib.save_directory(TO, only_if_is_dirty=True, recursive=True)
u.log(f'REMASTER hd: {done} models new, {bad} problems; textures not painted yet: {" ".join(sorted(missing)) or "none"}')
